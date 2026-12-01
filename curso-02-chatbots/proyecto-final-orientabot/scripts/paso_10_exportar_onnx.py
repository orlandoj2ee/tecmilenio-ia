"""Pasa la CNN entrenada de PyTorch a ONNX (para la nube, sin PyTorch).

¿Por qué? PyTorch sirve para ENTRENAR y ocupa cientos de MB. Para PREDECIR basta
ONNX Runtime. La red y sus pesos son los mismos: solo cambia quién hace las cuentas.

Necesita (solo aquí, no en la nube):  pip install torch torchvision onnx
Correr desde codigo/:  python scripts/paso_10_exportar_onnx.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import torch

from orientabot.config import MODELOS
from orientabot.vision.prediccion import cargar_cnn

ejemplo = torch.zeros(1, 3, 224, 224)             # una entrada de muestra: fija las formas
torch.onnx.export(cargar_cnn(), (ejemplo,), str(MODELOS / 'cnn.onnx'), dynamo=False,
                  input_names=['imagen'], output_names=['puntajes'], opset_version=17)
print('Listo: modelos/cnn.onnx')
