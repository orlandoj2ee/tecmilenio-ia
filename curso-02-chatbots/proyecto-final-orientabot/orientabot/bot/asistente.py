"""OrientaBot multimodal: texto + imagen en una sola llamada (instrucción 9).

  Capa 1 · OrientaBotML          el gestor del Avance 1, con el SVM como motor de intención
  Capa 2 · ConContexto           memoria entre mensajes (bot/contexto.py)
  Capa 3 · OrientaBotMultimodal  + la CNN: lee el documento y lo relaciona con el trámite

  bot = OrientaBotMultimodal()
  bot.responder('Ya pagué la reinscripción', imagen='recibo.png')
     1. procesa el TEXTO       → intención 'inscripcion' (SVM, 92 %)
     2. clasifica la IMAGEN    → 'comprobante' (CNN, 87 %)
     3. INTERPRETA las dos     → «✓ Es un comprobante de pago: es lo que se necesita…»
"""
import re
from functools import lru_cache

import joblib

from orientabot.bot.contexto import ConContexto
from orientabot.bot.gestor_avance1 import BASE, OrientaBot, normalizar
from orientabot.config import MODELOS
from orientabot.texto.clasificador import aplicar_umbral
from orientabot.vision.prediccion import clasificar_imagen

RESPUESTAS = {nombre: respuesta for nombre, _, respuesta in BASE}   # las del Avance 1

# Qué documento espera cada trámite (lo que tendría sentido que el estudiante suba).
DOCUMENTO_ESPERADO = {
    'inscripcion': ['comprobante', 'formulario'],     # pago o solicitud de inscripción
    'becas': ['formulario'],                          # solicitud de beca
    'constancias': ['carta'],                         # la constancia es una carta oficial
    'control_escolar': ['carta', 'formulario', 'comprobante'],
}
NOMBRE_DOC = {'carta': 'una carta o constancia', 'formulario': 'un formulario o solicitud',
              'comprobante': 'un comprobante de pago', 'manuscrito': 'un documento escrito a mano',
              'otro': 'algo que no es un documento de trámite'}
UMBRAL_IMAGEN = 0.50          # menos de esto: la CNN duda → pedimos una foto más clara
# Frases que solo acompañan al archivo («te mando esto»): la respuesta va sobre la imagen.
SOLO_ENVIO = re.compile(r'^(subiendo|te (mando|envio|paso)|les (mando|envio)|aqui (esta|va|le)|'
                        r'adjunto|va (el|la|mi)|ahi va|este es|esta es|mando|envio)\b')


@lru_cache(maxsize=None)
def cargar_clasificador_texto():
    """El SVM de la instrucción 5 (trae su preprocesamiento adentro) y su umbral."""
    return joblib.load(MODELOS / 'modelo_intenciones.joblib')


# =====================================================================
# Capa 1: el gestor del Avance 1 con el SVM como motor
# =====================================================================

class OrientaBotML(OrientaBot):
    """Mismo gestor de diálogo (árboles, memoria, cambios de tema); solo cambia _detectar()."""

    def _detectar(self, texto):
        if not texto.strip():                                  # `vacio` sigue siendo regla
            return {'intencion': 'vacio', 'respuesta': RESPUESTAS['vacio'], 'confianza': 1.0,
                    'top3': {'vacio': 1.0}}
        datos = cargar_clasificador_texto()
        modelo = datos['modelo']
        probas = modelo.predict_proba([texto])
        intencion = aplicar_umbral(probas, list(modelo.classes_), datos['umbral'])[0]
        # Las 3 más probables: sirven para ver en el log entre qué dudó el modelo.
        orden = probas[0].argsort()[::-1][:3]
        top3 = {str(modelo.classes_[i]): round(float(probas[0][i]), 3) for i in orden}
        return {'intencion': str(intencion), 'respuesta': RESPUESTAS[intencion],
                'confianza': float(probas.max()), 'top3': top3}

    def responder(self, texto):
        salida = super().responder(texto)
        salida['confianza'] = self._detectar(texto)['confianza']
        return salida


# =====================================================================
# Capa 2: + imagen
# =====================================================================

# Lo que el estudiante DICE que manda («va mi constancia», «ya llené la solicitud»).
# En los logs: con «Constancia de Estudios» + su constancia, la CNN dudó (43 %) y el bot
# ignoró lo que el estudiante había escrito. Texto ya normalizado (sin acentos).
DECLARADO = [(r'\b(constancia|carta|oficio|kardex)\b', 'carta'),
             (r'\b(solicitud|formulario|formato)\b', 'formulario'),
             (r'\b(comprobante|recibo|ticket|ficha|transferencia|deposito|pague|pago)\b', 'comprobante'),
             (r'\b(justificante|nota|a mano)\b', 'manuscrito')]

# Consejo por tipo de documento (sin «Parece…»: eso se agrega solo si NO lo dijo el estudiante).
# El de manuscrito ya no rechaza: en los logs, una solicitud llenada con letra de molde se tomó
# como manuscrito (81 %) y el bot la rechazó.
CONSEJO = {
    'carta': 'Si es una constancia de estudios, revisa que tenga firma y sello.',
    'formulario': 'Revisa que esté completo y firmado antes de entregarlo en Servicios Escolares.',
    'comprobante': 'Sirve para la inscripción o reinscripción: guárdalo hasta que se refleje en tu '
                   'estado de cuenta.',
    'manuscrito': 'Si es un formulario llenado a mano o un justificante, está bien; las constancias '
                  'y cartas oficiales deben ser impresas.',
    'otro': 'No parece un documento de trámite escolar.',
}
# Combinaciones (declarado, visto por la CNN) que NO se contradicen.
COMPATIBLES = {('formulario', 'manuscrito'): 'Parece un formulario llenado a mano: está bien.'}


def documento_declarado(texto):
    """El tipo de documento que el estudiante dice que manda, o None."""
    limpio = normalizar(texto)
    return next((tipo for patron, tipo in DECLARADO if re.search(patron, limpio)), None)


def interpretar(intencion, documento, confianza, declarado=None):
    """Une lo que dijo el estudiante (intención y documento declarado) con lo que ve la CNN."""
    esperados = DOCUMENTO_ESPERADO.get(intencion) or []
    if declarado:
        # Lo que el estudiante dice manda; la CNN solo confirma o advierte. Nunca se contradice
        # por la intención (el SVM confunde «comprobante de pago» con constancias).
        if documento == declarado and confianza >= UMBRAL_IMAGEN:
            texto = f'✓ Coincide con lo que me dices ({confianza:.0%}). {CONSEJO[declarado]}'
        elif (declarado, documento) in COMPATIBLES and confianza >= UMBRAL_IMAGEN:
            texto = f'✓ {COMPATIBLES[(declarado, documento)]} {CONSEJO[declarado]}'
        elif confianza < UMBRAL_IMAGEN:
            texto = (f'Me dices que es {NOMBRE_DOC[declarado]}. La imagen no me deja confirmarlo '
                     f'({confianza:.0%}), pero lo tomo como tal. {CONSEJO[declarado]}')
        else:                                                  # la CNN está segura de otra cosa
            return (f'⚠️ Me dices que es {NOMBRE_DOC[declarado]}, pero se parece más a '
                    f'{NOMBRE_DOC[documento]} ({confianza:.0%}). Revisa que sea el documento correcto.')
        if declarado in esperados:
            texto += f' Es lo que normalmente se pide para el trámite de **{intencion}**.'
        return texto

    if confianza < UMBRAL_IMAGEN:
        # Decir QUÉ sí conoce: el modelo no tiene clase para documentos de identidad.
        return (f'No reconozco bien este documento (confianza {confianza:.0%}). Por ahora reconozco '
                'constancias o cartas, solicitudes, comprobantes de pago y documentos escritos a mano; '
                'actas, INE y pasaportes todavía no. ¿Me dices qué documento es?')
    texto = f'Parece {NOMBRE_DOC[documento]} ({confianza:.0%}). {CONSEJO[documento]}'
    if documento == 'otro':
        return texto + ' Para trámites escolares sube una constancia, solicitud o comprobante.'
    if not esperados or documento == 'manuscrito':            # sin trámite claro: solo el consejo
        return texto
    if documento in esperados:
        return f'✓ {texto} Es lo que normalmente se pide para el trámite de **{intencion}**.'
    return (f'⚠️ {texto} Para **{intencion}** normalmente se pide '
            f'{" o ".join(NOMBRE_DOC[e] for e in esperados)}.')


# «Quiero enviar documentos» sin imagen: no es un trámite, es una acción de la app.
# (En los logs: el modelo lo mandó a constancias con 51 %.)
QUIERE_ENVIAR = re.compile(r'\b(enviar|envio|subir|subo|mandar|mando|adjuntar|cargar)\b.*'
                           r'\b(documento\w*|archivo\w*|foto\w*|imagen\w*|papeles)\b')
GUIA_ENVIO = ('Claro. Adjunta la foto o el escaneo con el clip 📎 que está junto a la caja de texto. '
              'Reconozco constancias o cartas, solicitudes, comprobantes de pago y documentos escritos '
              'a mano. Si me dices para qué trámite es, te digo si es el documento correcto.')


class OrientaBotMultimodal(ConContexto, OrientaBotML):
    """responder(texto, imagen=None): procesa el texto, clasifica la imagen y explica.

    ConContexto (bot/contexto.py) va primero: le da memoria entre mensajes.
    """

    def responder(self, texto, imagen=None):
        if imagen is None and QUIERE_ENVIAR.search(normalizar(texto)):
            deteccion = self._detectar(texto)
            return {'intencion': 'enviar_documento', 'nodo': None, 'respuesta': GUIA_ENVIO,
                    'confianza': deteccion['confianza'], 'modo': 'nuevo',
                    'intencion_modelo': deteccion['intencion'], 'top3': deteccion.get('top3')}
        # Si solo mandan imagen, no tratamos el texto vacío como «escribe algo».
        if imagen is not None and not texto.strip():
            salida = {'intencion': None, 'nodo': None, 'respuesta': '', 'confianza': None}
        else:
            salida = super().responder(texto)                  # 1. TEXTO
        if imagen is not None:
            documento, conf, probas = clasificar_imagen(imagen)   # 2. IMAGEN
            declarado = documento_declarado(texto)
            interpretacion = interpretar(salida['intencion'], documento, conf, declarado)  # 3.
            salida.update(documento=documento, confianza_imagen=conf, probas_imagen=probas,
                          interpretacion=interpretacion, documento_declarado=declarado)
            # Contestamos SOLO sobre la imagen si: el texto solo acompaña al archivo, el bot no
            # lo entendió, o el estudiante dice qué documento manda (está entregando, no
            # preguntando: no tiene sentido «¿quieres saber cómo pedirla?»).
            solo_imagen = (SOLO_ENVIO.match(normalizar(texto).lstrip('¿')) is not None
                           or salida.get('modo') == 'duda' or not texto.strip() or declarado)
            if solo_imagen:
                salida['respuesta'] = interpretacion
            else:
                salida['respuesta'] = (salida['respuesta'] + '\n\n' + interpretacion).strip()   # párrafo aparte
        return salida
