"""Usar la CNN ya entrenada: cargarla y clasificar UNA imagen.

Lo usan la evaluación (instrucción 8) y el chatbot (instrucción 9).
"""
import json
from functools import lru_cache

import numpy as np

from orientabot.config import MODELOS
from orientabot.vision.clases import CLASES
from orientabot.vision.transformaciones import a_arreglo, abrir


@lru_cache(maxsize=None)          # se carga una vez, aunque se pidan muchas predicciones
def cargar_cnn(red=None, modo=None):
    """Carga la red en PyTorch (para evaluar y exportar). Sin argumentos: la ganadora."""
    import torch                                # solo aquí: la API no necesita PyTorch
    from orientabot.vision.modelos import crear_cnn
    if red is None:
        mejor = json.loads((MODELOS / 'cnn_mejor.json').read_text())
        red, modo = mejor['red'], mejor['modo']
    modelo = crear_cnn(red, preentrenada=False)      # los pesos vienen del .pt
    modelo.load_state_dict(torch.load(MODELOS / f'cnn_{red}_{modo}.pt', map_location='cpu'))
    modelo.eval()
    return modelo


@lru_cache(maxsize=None)
def cargar_onnx():
    """La misma CNN, en ONNX: es la que usan la API y la nube."""
    import onnxruntime as ort
    opciones = ort.SessionOptions()
    opciones.intra_op_num_threads = 2           # la nube tiene pocos núcleos
    opciones.enable_cpu_mem_arena = False       # no apartar memoria de más
    return ort.InferenceSession(str(MODELOS / 'cnn.onnx'), opciones, providers=['CPUExecutionProvider'])


def clasificar_imagen(ruta, modelo=None):
    """Regresa (clase, confianza, {clase: probabilidad}) para una imagen."""
    modelo = modelo or cargar_onnx()
    z = modelo.run(None, {'imagen': a_arreglo(abrir(ruta))})[0][0]
    e = np.exp(z - z.max())                     # softmax: puntajes → probabilidades
    probas = e / e.sum()
    i = int(probas.argmax())
    return CLASES[i], float(probas[i]), dict(zip(CLASES, probas.round(3).tolist()))
