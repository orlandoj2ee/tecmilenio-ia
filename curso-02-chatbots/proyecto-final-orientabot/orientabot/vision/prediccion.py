"""Usar la CNN ya entrenada: cargarla y clasificar UNA imagen.

Lo usan la evaluación (instrucción 8) y el chatbot (instrucción 9).
"""
import json
from functools import lru_cache

import torch

from orientabot.config import MODELOS
from orientabot.vision.clases import CLASES
from orientabot.vision.modelos import crear_cnn
from orientabot.vision.transformaciones import abrir, transformacion


@lru_cache(maxsize=None)          # se carga una vez, aunque se pidan muchas predicciones
def cargar_cnn(red=None, modo=None):
    """Carga la red. Sin argumentos: la ganadora (modelos/cnn_mejor.json)."""
    if red is None:
        mejor = json.loads((MODELOS / 'cnn_mejor.json').read_text())
        red, modo = mejor['red'], mejor['modo']
    modelo = crear_cnn(red, preentrenada=False)      # los pesos vienen del .pt
    modelo.load_state_dict(torch.load(MODELOS / f'cnn_{red}_{modo}.pt', map_location='cpu'))
    modelo.eval()
    return modelo


def clasificar_imagen(ruta, modelo=None):
    """Regresa (clase, confianza, {clase: probabilidad}) para una imagen del disco."""
    modelo = modelo or cargar_cnn()
    x = transformacion(entrenamiento=False)(abrir(ruta)).unsqueeze(0)   # lote de 1
    with torch.no_grad():
        probas = torch.softmax(modelo(x), dim=1)[0].numpy()
    i = int(probas.argmax())
    return CLASES[i], float(probas[i]), dict(zip(CLASES, probas.round(3).tolist()))
