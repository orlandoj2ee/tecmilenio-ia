"""Herramientas del agente: cada una recibe datos, hace UNA cosa y regresa un diccionario.

El agente no sabe cómo funcionan por dentro (SVM, CNN): solo qué entra y qué sale.
Por eso se pueden cambiar o simular en las pruebas sin tocar al agente.

  Herramienta   Recibe                                  Entrega
  chatbot       texto                                   intención, confianza, respuesta
  vision        imagen                                  documento, confianza, probabilidades
  interpretar   intención + documento + lo declarado    mensaje que une las dos cosas
"""
from orientabot.bot.asistente import OrientaBotMultimodal, interpretar
from orientabot.vision.prediccion import clasificar_imagen


class Herramientas:
    """Caja de herramientas de UNA conversación (el chatbot tiene memoria propia)."""

    def __init__(self):
        self.bot = OrientaBotMultimodal()          # SVM + árboles + contexto

    def chatbot(self, texto):
        return self.bot.responder(texto)           # sin imagen: la visión la decide el agente

    def vision(self, imagen):
        documento, confianza, probas = clasificar_imagen(imagen)   # desempaca la tupla en 3 variables
        return {'documento': documento, 'confianza_imagen': confianza, 'probas_imagen': probas}

    def interpretar(self, intencion, documento, confianza, declarado):
        return {'interpretacion': interpretar(intencion, documento, confianza, declarado)}
