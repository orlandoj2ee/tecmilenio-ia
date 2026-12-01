"""API REST de OrientaBot con Flask.

  Método  Ruta             Recibe                                Entrega
  GET     /health          —                                     estado y modelos cargados
  POST    /chatbot         JSON {texto}                          intención y confianza (sin memoria)
  POST    /predict-image   form: imagen                          documento y probabilidades
  POST    /agente          form: sesion, texto, imagen           respuesta completa + traza
                           (o JSON {sesion, texto})
  DELETE  /agente/<sesion> —                                     olvida la conversación
  POST    /feedback        JSON {peticion, valor: bien|mal}      cuenta un 👍/👎 anónimo
  GET     /metricas        —                                     contadores anónimos (monitoreo)

Límites (por minuto): LIMITE_SESION=30 y LIMITE_GLOBAL=300. Si se pasan: 429 y Retry-After.

Correr desde codigo/:  ../../../.venv/bin/python -m api.servidor
Los errores SIEMPRE son JSON: {"ok": false, "error": {"codigo": …, "mensaje": …}}
"""
import logging
import os
import time
import uuid

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException

from api.limite import Limite
from api.monitoreo import Monitoreo
from api.sesiones import Sesiones
from api.validacion import MAX_MB, ErrorCliente, validar_imagen, validar_sesion, validar_texto
from orientabot.agente import AgenteOrientaBot
from orientabot.agente.herramientas import Herramientas

log = logging.getLogger('orientabot.api')


def crear_app(herramientas=Herramientas, por_sesion=None, total=None):
    """Fábrica: arma la app. En las pruebas se le pasan herramientas falsas."""
    app = Flask(__name__)
    app.json.ensure_ascii = False                          # acentos legibles
    app.config['MAX_CONTENT_LENGTH'] = MAX_MB * 1024 * 1024    # Flask corta lo que pase de aquí (413)
    sesiones = Sesiones(lambda: AgenteOrientaBot(herramientas()))
    estado = {'modelos': False}
    monitoreo = Monitoreo()
    # Lo que se pase a mano manda; si no, la variable de entorno; si no, el valor por defecto.
    limite_sesion = Limite(por_sesion or int(os.environ.get('LIMITE_SESION', 30)))
    limite_global = Limite(total or int(os.environ.get('LIMITE_GLOBAL', 300)))

    def frenar(limite, clave=''):
        g.espera = limite.espera(clave)
        if g.espera:
            raise ErrorCliente('demasiadas_peticiones',
                               f'Vas muy rápido. Intenta de nuevo en {g.espera} segundos.', 429)

    def precargar():
        """Primera predicción aquí, no con el primer usuario (es la lenta)."""
        from PIL import Image
        h = herramientas()
        h.chatbot('hola')
        h.vision(Image.new('RGB', (224, 224), 'white'))
        estado['modelos'] = True
    app.precargar = precargar

    def bien(**datos):
        return jsonify(ok=True, peticion=g.id, **datos)

    def mal(codigo, mensaje, http):
        g.error = codigo
        return jsonify(ok=False, peticion=g.get('id'), error={'codigo': codigo, 'mensaje': mensaje}), http

    def leer_json():
        datos = request.get_json(silent=True)              # silent: None en vez de excepción
        if not isinstance(datos, dict):
            raise ErrorCliente('json_invalido', 'Envía un objeto JSON válido.')
        return datos

    # ---------------- Antes y después de CADA petición ----------------
    @app.before_request
    def empezar():
        g.id, g.inicio = uuid.uuid4().hex[:8], time.perf_counter()     # g: datos de ESTA petición
        if request.method == 'POST':                       # /health y /metricas no se limitan
            frenar(limite_global)

    @app.after_request
    def terminar(respuesta):
        ms = (time.perf_counter() - g.inicio) * 1000
        # Privacidad: se anota la ruta PATRÓN, nunca el texto, la imagen ni la sesión.
        ruta = request.url_rule.rule if request.url_rule else '(desconocida)'
        if ruta != '/metricas':                            # mirar el tablero no cuenta como uso
            monitoreo.peticion(ruta, respuesta.status_code, ms, g.get('error'))
        if respuesta.status_code == 429:
            respuesta.headers['Retry-After'] = str(g.espera)
        log.info('%s %s %s %s %.0fms %s', g.id, request.method, ruta, respuesta.status_code, ms,
                 g.get('error', '-'))
        return respuesta

    # ---------------- Rutas ----------------
    @app.get('/health')
    def health():
        return bien(estado='listo' if estado['modelos'] else 'cargando',
                    modelos=estado['modelos'], sesiones=len(sesiones))

    @app.post('/chatbot')
    def chatbot():
        texto = validar_texto(leer_json().get('texto'), obligatorio=True)
        r = herramientas().chatbot(texto)                  # herramientas nuevas = sin memoria
        monitoreo.inferencia(r)
        return bien(**r)

    @app.post('/predict-image')
    def predict_image():
        r = herramientas().vision(validar_imagen(request.files.get('imagen')))
        monitoreo.inferencia(r)
        return bien(**r)

    @app.post('/agente')
    def agente():
        if request.is_json:
            datos, archivo = leer_json(), None
        else:
            datos, archivo = request.form, request.files.get('imagen')
        # Se valida TODO antes de tocar la sesión: un error no altera la conversación.
        sesion = validar_sesion(datos.get('sesion'))
        frenar(limite_sesion, sesion)                      # antes de abrir la imagen: es lo caro
        texto = validar_texto(datos.get('texto'))
        imagen = validar_imagen(archivo) if archivo else None
        el_agente, candado = sesiones.obtener(sesion)
        with candado:                                      # un mensaje a la vez por sesión
            r = el_agente.atender(texto, imagen)
        if r['fallas']:
            g.error = 'falla_' + '+'.join(r['fallas'])     # queda en el log aunque sea 200
        monitoreo.inferencia(r, g.id)                      # con id: se puede calificar
        return bien(**r)

    @app.post('/feedback')
    def feedback():
        datos = leer_json()
        id_, valor = datos.get('peticion'), datos.get('valor')
        if valor not in ('bien', 'mal') or not isinstance(id_, str):
            raise ErrorCliente('feedback_invalido', 'Envía «peticion» y «valor» (bien o mal).')
        if not monitoreo.votar(id_, valor):
            raise ErrorCliente('feedback_vencido', 'Esa respuesta ya se calificó o ya es muy vieja.', 409)
        return bien(guardado=True)

    @app.get('/metricas')
    def metricas():
        return bien(**monitoreo.resumen())

    @app.delete('/agente/<sesion>')
    def borrar(sesion):
        return bien(borrada=sesiones.borrar(validar_sesion(sesion)))

    # ---------------- Errores: siempre JSON, nunca un traceback ----------------
    @app.errorhandler(ErrorCliente)
    def error_cliente(e):
        return mal(e.codigo, e.mensaje, e.http)

    @app.errorhandler(HTTPException)
    def error_http(e):
        mensajes = {404: 'Esa ruta no existe.', 405: 'Ese método no se permite en esta ruta.',
                    413: f'El archivo pasa de {MAX_MB} MB.'}
        return mal(f'http_{e.code}', mensajes.get(e.code, 'No pude procesar la petición.'), e.code)

    @app.errorhandler(Exception)
    def error_interno(e):
        # Solo el TIPO del error: el mensaje podría traer rutas o texto del usuario.
        log.error('%s error interno: %s', g.get('id'), type(e).__name__)
        return mal('error_interno', 'Ocurrió un error en el servidor. Intenta de nuevo.', 500)

    return app


if __name__ == '__main__':
    from waitress import serve                 # servidor de producción (el de Flask es solo para desarrollo)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
    app = crear_app()
    app.precargar()
    # 127.0.0.1: solo esta máquina. Hacia afuera se sale por el túnel.
    puerto = int(os.environ.get('PUERTO_API', 5000))
    log.info('API lista en http://127.0.0.1:%s', puerto)
    serve(app, host='127.0.0.1', port=puerto, threads=4)
