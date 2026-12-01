"""Pruebas de la API con herramientas falsas (no abre ningún puerto).

Correr desde codigo/:  ../../../.venv/bin/python -m unittest discover pruebas
"""
import sys
import unittest
from io import BytesIO
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]

from PIL import Image

from api.servidor import crear_app
from api.limite import Limite
from api.sesiones import Sesiones
from test_agente import Falsas

S = 'sesion-prueba-1'


def png(tam=(60, 80), formato='PNG'):
    b = BytesIO()
    Image.new('L', tam, 255).save(b, formato)
    return b.getvalue()


class PruebasAPI(unittest.TestCase):
    def setUp(self):
        self.usar(Falsas)

    def usar(self, fabrica, **limites):
        self.c = crear_app(fabrica, **limites).test_client()      # cliente de mentira: llama sin red

    def subir(self, ruta, datos=None, **campos):
        if datos is not None:
            campos['imagen'] = (BytesIO(datos), 'foto.png')
        return self.c.post(ruta, data=campos, content_type='multipart/form-data')

    def error(self, r, http, codigo):
        self.assertEqual(r.status_code, http)
        self.assertFalse(r.json['ok'])
        self.assertEqual(r.json['error']['codigo'], codigo)

    def test_health(self):
        self.assertEqual(self.c.get('/health').json['estado'], 'cargando')
        app = crear_app(Falsas)
        app.precargar()
        self.assertEqual(app.test_client().get('/health').json['estado'], 'listo')

    def test_chatbot(self):
        self.assertEqual(self.c.post('/chatbot', json={'texto': 'becas'}).json['intencion'], 'becas')

    def test_chatbot_errores(self):
        for cuerpo, codigo in [({}, 'texto_vacio'), ({'texto': ' '}, 'texto_vacio'),
                               ({'texto': 5}, 'texto_invalido'), ([1], 'json_invalido')]:
            self.error(self.c.post('/chatbot', json=cuerpo), 400, codigo)
        self.error(self.c.post('/chatbot', data='{mal', content_type='application/json'), 400, 'json_invalido')
        self.error(self.c.post('/chatbot', json={'texto': 'x' * 5001}), 413, 'texto_largo')

    def test_imagen(self):
        for f in ['PNG', 'JPEG', 'WEBP']:
            self.assertEqual(self.subir('/predict-image', png(formato=f)).json['documento'], 'formulario')

    def test_imagen_errores(self):
        for datos, http, codigo in [
                (None, 400, 'falta_imagen'), (b'', 400, 'imagen_vacia'),
                (b'no soy imagen', 415, 'imagen_invalida'),
                (png()[:60], 415, 'imagen_invalida'),                 # truncada
                (png(formato='GIF'), 415, 'imagen_invalida'),
                (png((7000, 7000)), 413, 'imagen_grande'),
                (png((3000, 10)), 400, 'imagen_alargada'),
                (b'x' * (11 * 1024 * 1024), 413, 'http_413')]:
            with self.subTest(codigo=codigo):
                self.error(self.subir('/predict-image', datos), http, codigo)

    def test_agente_texto_e_imagen(self):
        r = self.subir('/agente', png(), sesion=S, texto='info de becas').json
        self.assertEqual(r['plan'], ['chatbot', 'vision', 'interpretar'])
        self.assertTrue(r['traza'])

    def test_agente_recuerda_y_borra(self):
        self.subir('/agente', png(), sesion=S)
        r = self.c.post('/agente', json={'sesion': S, 'texto': 'es para la beca'}).json
        self.assertIn('documento que me enviaste', r['respuesta'])
        self.assertTrue(self.c.delete(f'/agente/{S}').json['borrada'])
        self.assertFalse(self.c.delete(f'/agente/{S}').json['borrada'])

    def test_sesiones_no_se_mezclan(self):
        self.subir('/agente', png(), sesion=S)
        r = self.c.post('/agente', json={'sesion': 'otra-sesion-2', 'texto': 'beca'}).json
        self.assertNotIn('documento que me enviaste', r['respuesta'])

    def test_sesion_invalida(self):
        for s in [None, 'corta', '../../etc/passwd', 7, 'a' * 65, 'abcdefgh\n']:
            self.error(self.c.post('/agente', json={'sesion': s, 'texto': 'a'}), 400, 'sesion_invalida')

    def test_falla_de_vision_avisa(self):
        self.usar(lambda: Falsas(fallar=('vision',)))
        r = self.subir('/agente', png(), sesion=S, texto='becas')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json['fallas'], ['vision'])

    def test_error_interno_no_filtra(self):
        self.usar(lambda: Falsas(fallar=('chatbot',)))
        with self.assertLogs('orientabot.api') as logs:
            r = self.c.post('/chatbot', json={'texto': 'mi dato privado'})
        self.error(r, 500, 'error_interno')
        for filtrado in ['secreta', 'privado', 'Traceback']:
            self.assertNotIn(filtrado, r.text + str(logs.output))

    def test_404_y_405_en_json(self):
        self.error(self.c.get('/nada'), 404, 'http_404')
        self.error(self.c.get('/chatbot'), 405, 'http_405')

    def test_sesiones_tope_y_vencimiento(self):
        s = Sesiones(object, maximo=2)
        a, _ = s.obtener('a')
        s.obtener('b')
        self.assertIs(s.obtener('a')[0], a)        # misma sesión → mismo agente
        s.obtener('c')                             # sale 'b', la menos usada
        self.assertEqual(list(s._datos), ['a', 'c'])
        s.segundos = -1                            # todo vencido
        s.obtener('d')
        self.assertEqual(list(s._datos), ['d'])

    # ---------------- Paso 5: límites, monitoreo y feedback ----------------
    def test_limite_ventana(self):
        hora = [0]
        l = Limite(2, 60, claves=2, reloj=lambda: hora[0])     # reloj falso: no hay que esperar
        self.assertEqual([l.espera('a'), l.espera('a')], [0, 0])
        hora[0] = 10
        self.assertEqual(l.espera('a'), 50)
        self.assertEqual(l.espera('b'), 0)                     # otra clave no se afecta
        hora[0] = 60
        self.assertEqual(l.espera('a'), 0)                     # la ventana avanzó
        l.espera('c')
        self.assertEqual(len(l._horas), 2)                     # memoria acotada

    def test_limite_por_sesion(self):
        self.usar(Falsas, por_sesion=2)
        pedir = lambda s: self.c.post('/agente', json={'sesion': s, 'texto': 'becas'})
        pedir(S), pedir(S)
        r = pedir(S)
        self.error(r, 429, 'demasiadas_peticiones')
        self.assertGreaterEqual(int(r.headers['Retry-After']), 1)
        self.assertEqual(pedir('otra-sesion-2').status_code, 200)

    def test_limite_global(self):
        self.usar(Falsas, total=1)
        self.c.post('/chatbot', json={'texto': 'a'})
        self.error(self.c.post('/chatbot', json={'texto': 'a'}), 429, 'demasiadas_peticiones')
        self.assertEqual(self.c.get('/health').status_code, 200)    # salud no se limita

    def test_metricas_anonimas(self):
        self.subir('/agente', png(), sesion=S, texto='mi dato privado de becas')
        self.c.post('/chatbot', json={})
        self.c.get('/nada')
        r = self.c.get('/metricas')
        m = r.json
        self.assertEqual((m['peticiones'], m['fallidas']), (3, 2))
        self.assertEqual(m['documentos'], {'formulario': 1})
        self.assertEqual(m['errores'], {'texto_vacio': 1, 'http_404': 1})
        self.assertGreaterEqual(m['rutas']['/agente']['p95_ms'], m['rutas']['/agente']['p50_ms'])
        for filtrado in ['privado', S]:
            self.assertNotIn(filtrado, r.text)

    def test_feedback_un_voto(self):
        id_ = self.c.post('/agente', json={'sesion': S, 'texto': 'becas'}).json['peticion']
        voto = {'peticion': id_, 'valor': 'bien'}
        self.assertTrue(self.c.post('/feedback', json=voto).json['guardado'])
        self.error(self.c.post('/feedback', json=voto), 409, 'feedback_vencido')
        m = self.c.get('/metricas').json
        self.assertEqual((m['bien'], m['mal'], m['votos']), (1, 0, {'becas': {'bien': 1}}))

    def test_feedback_invalido(self):
        for d in [{}, {'peticion': 'x', 'valor': 'regular'}, {'peticion': 5, 'valor': 'bien'},
                  {'peticion': 'x', 'valor': []}]:
            self.error(self.c.post('/feedback', json=d), 400, 'feedback_invalido')

    def test_memoria(self):
        import tempfile
        from pathlib import Path
        from api import memoria
        m = self.c.get('/metricas').json['memoria_api']
        self.assertGreater(m['mb'], 0)
        self.assertGreaterEqual(m['pico_mb'], m['mb'])
        with tempfile.TemporaryDirectory() as d:                 # cgroup falso
            self.assertIsNone(memoria.contenedor(d))              # no hay archivos
            Path(d, 'memory.max').write_text('max\n')
            self.assertIsNone(memoria.contenedor(d))              # sin límite (tu PC)
            Path(d, 'memory.max').write_text(str(2700 * memoria.MB))
            Path(d, 'memory.current').write_text(str(400 * memoria.MB))
            self.assertEqual(memoria.contenedor(d), {'mb': 400, 'pico_mb': None, 'limite_mb': 2700})


if __name__ == '__main__':
    unittest.main()
