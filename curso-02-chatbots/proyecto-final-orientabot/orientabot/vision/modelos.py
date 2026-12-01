"""Las 2 CNN preentrenadas y cómo se adaptan a nuestras 5 clases (transfer learning).

Idea del transfer learning:
- La red ya aprendió en ImageNet (1.2 millones de fotos) a ver bordes, texturas y formas.
- Le quitamos la ÚLTIMA capa (que decía «perro», «avión»… 1,000 clases)
  y le ponemos una nueva con NUESTRAS 5 clases.
- Congelado:    solo se entrena esa capa nueva.
- Fine-tuning:  además se ajustan los últimos bloques de la red.

  Red              Parámetros   Última capa     Últimos bloques que se descongelan
  EfficientNet-B0     5.3 M     classifier[1]   features[6], features[7], features[8]
  ResNet50           25.6 M     fc              layer4
"""
import torch.nn as nn
from torchvision import models

from orientabot.vision.clases import CLASES


def crear_cnn(nombre, num_clases=len(CLASES), preentrenada=True):
    """Red con su última capa cambiada a num_clases salidas.

    preentrenada=False: no descarga los pesos de ImageNet. Para usar la red ya
    entrenada no hacen falta: se reemplazan por los nuestros (arranca más rápido).
    """
    if nombre == 'efficientnet_b0':
        red = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1 if preentrenada else None)
        entradas = red.classifier[1].in_features              # 1280
        red.classifier[1] = nn.Linear(entradas, num_clases)
    elif nombre == 'resnet50':
        red = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2 if preentrenada else None)
        entradas = red.fc.in_features                         # 2048
        red.fc = nn.Linear(entradas, num_clases)
    else:
        raise ValueError(nombre)
    return red


def cabeza(red):
    """La capa nueva (la que siempre se entrena)."""
    return red.classifier[1] if hasattr(red, 'classifier') else red.fc


def ultimos_bloques(red):
    """Los bloques que se descongelan en el fine-tuning."""
    if hasattr(red, 'classifier'):                            # EfficientNet
        return [red.features[6], red.features[7], red.features[8]]
    return [red.layer4]                                       # ResNet50


def congelar(red, modo):
    """modo 'congelado': solo la cabeza aprende · 'fine_tuning': cabeza + últimos bloques.

    requires_grad=False → PyTorch no calcula gradientes para ese peso: no cambia.
    """
    for p in red.parameters():
        p.requires_grad = False
    entrenables = [cabeza(red)] + (ultimos_bloques(red) if modo == 'fine_tuning' else [])
    for modulo in entrenables:
        for p in modulo.parameters():
            p.requires_grad = True
    return entrenables


def contar(red):
    """(parámetros totales, parámetros que se entrenan)."""
    total = sum(p.numel() for p in red.parameters())
    entrenan = sum(p.numel() for p in red.parameters() if p.requires_grad)
    return total, entrenan
