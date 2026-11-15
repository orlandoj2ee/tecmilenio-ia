"""OrientaBot multimodal: texto + imagen en una sola llamada (instrucción 9).

  Capa 1 · OrientaBotML          el gestor del Avance 1, con el SVM como motor de intención
  Capa 2 · OrientaBotMultimodal  + la CNN: lee el documento y lo relaciona con el trámite

  bot = OrientaBotMultimodal()
  bot.responder('Ya pagué la reinscripción', imagen='recibo.png')
     1. procesa el TEXTO       → intención 'inscripcion' (SVM, 92 %)
     2. clasifica la IMAGEN    → 'comprobante' (CNN, 87 %)
     3. INTERPRETA las dos     → «✓ Es un comprobante de pago: es lo que se necesita…»
"""
from functools import lru_cache

import joblib

from orientabot.bot.gestor_avance1 import BASE, OrientaBot
from orientabot.config import MODELOS
from orientabot.texto.clasificador import aplicar_umbral
from orientabot.vision.clases import MENSAJES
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
            return {'intencion': 'vacio', 'respuesta': RESPUESTAS['vacio'], 'confianza': 1.0}
        datos = cargar_clasificador_texto()
        modelo = datos['modelo']
        probas = modelo.predict_proba([texto])
        intencion = aplicar_umbral(probas, list(modelo.classes_), datos['umbral'])[0]
        return {'intencion': str(intencion), 'respuesta': RESPUESTAS[intencion],
                'confianza': float(probas.max())}

    def responder(self, texto):
        salida = super().responder(texto)
        salida['confianza'] = self._detectar(texto)['confianza']
        return salida


# =====================================================================
# Capa 2: + imagen
# =====================================================================

def interpretar(intencion, documento, confianza):
    """Une lo que dijo el estudiante con lo que se ve en la imagen."""
    if confianza < UMBRAL_IMAGEN:
        return (f'No estoy seguro de qué documento es (confianza {confianza:.0%}). '
                'Sube una foto más clara, de frente y con buena luz.')
    base = MENSAJES[documento]
    esperados = DOCUMENTO_ESPERADO.get(intencion)
    if documento == 'manuscrito':
        return base
    if documento == 'otro':
        return base + ' Para trámites escolares sube una constancia, solicitud o comprobante.'
    if esperados is None:                                     # el texto no era de un trámite
        return base
    if documento in esperados:
        return f'✓ {base} Es lo que normalmente se pide para el trámite de **{intencion}**.'
    return (f'⚠️ {base} Para **{intencion}** normalmente se pide '
            f'{" o ".join(NOMBRE_DOC[e] for e in esperados)}; esto parece {NOMBRE_DOC[documento]}.')


class OrientaBotMultimodal(OrientaBotML):
    """responder(texto, imagen=None): procesa el texto, clasifica la imagen y explica."""

    def responder(self, texto, imagen=None):
        # Si solo mandan imagen, no tratamos el texto vacío como «escribe algo».
        if imagen is not None and not texto.strip():
            salida = {'intencion': None, 'nodo': None, 'respuesta': '', 'confianza': None}
        else:
            salida = super().responder(texto)                  # 1. TEXTO
        if imagen is not None:
            documento, conf, probas = clasificar_imagen(imagen)   # 2. IMAGEN
            interpretacion = interpretar(salida['intencion'], documento, conf)  # 3. INTERPRETAR
            salida.update(documento=documento, confianza_imagen=conf, probas_imagen=probas,
                          interpretacion=interpretacion)
            salida['respuesta'] = (salida['respuesta'] + '\n' + interpretacion).strip()
        return salida
