"""Herramientas del agente: cada una recibe datos, hace UNA cosa y regresa un diccionario.

El agente no sabe cómo funcionan por dentro (SVM, CNN): solo qué entra y qué sale.
Por eso se pueden cambiar o simular en las pruebas sin tocar al agente.

  Herramienta   Recibe                                  Entrega
  chatbot       texto                                   intención, confianza, respuesta
  vision        imagen                                  documento, confianza, probabilidades
  interpretar   intención + documento + lo declarado    mensaje que une las dos cosas
"""
from concurrent.futures import ThreadPoolExecutor

from orientabot.bot.asistente import OrientaBotMultimodal, interpretar
from orientabot.vision.prediccion import clasificar_imagen


# UN solo hilo para la CNN. Si infieren los 4 hilos del servidor, cada uno se queda con su
# propia reserva de memoria: medido, 546 MB contra 346 MB. A cambio, las fotos hacen fila.
HILO_CNN = ThreadPoolExecutor(max_workers=1)


class Herramientas:
    """Caja de herramientas de UNA conversación (el chatbot tiene memoria propia)."""

    def __init__(self):
        self.bot = OrientaBotMultimodal()          # SVM + árboles + contexto

    def chatbot(self, texto):
        return self.bot.responder(texto)           # sin imagen: la visión la decide el agente

    def vision(self, imagen):
        documento, confianza, probas = HILO_CNN.submit(clasificar_imagen, imagen).result()   # 3 variables
        return {'documento': documento, 'confianza_imagen': confianza, 'probas_imagen': probas}

    def interpretar(self, intencion, documento, confianza, declarado):
        return {'interpretacion': interpretar(intencion, documento, confianza, declarado)}
