"""Preparación de las imágenes para la CNN (la parte «prepáralo» de la instrucción 6).

Pasos, en orden:
  1. Gris → 3 canales     los documentos son en blanco y negro; la red espera RGB
  2. Padding a cuadrado    sin estirar: un documento es alto y angosto (taller 8:
                           estirar bajó de 98.8 % a 84 %)
  3. Resize a 224 × 224    el tamaño con que se entrenaron ResNet50 y EfficientNet
  4. Aumento (solo train)  giros pequeños y leve zoom, como una foto chueca.
                           SIN voltear: un documento al revés no existe (taller 8: 6 ↔ 9)
  5. Tensor + normalizar   con la media y desviación de ImageNet, porque así
                           se entrenó la red que vamos a reutilizar
"""
import numpy as np
from PIL import Image, ImageOps

TAMANO = 224
# Media y desviación estándar de ImageNet, por canal (R, G, B).
MEDIA_IMAGENET = [0.485, 0.456, 0.406]
DESV_IMAGENET = [0.229, 0.224, 0.225]


def a_cuadrado(imagen):
    """Rellena con blanco (el color del papel) hasta que el ancho = alto. No deforma.

    Primero a GRIS y luego a RGB: la CNN se entrenó con documentos en escala de grises.
    Antes, una foto a color entraba a color y el modelo veía algo distinto a lo que aprendió
    (lo encontramos con una foto real subida a la app).
    """
    imagen = imagen.convert('L').convert('RGB')
    lado = max(imagen.size)
    return ImageOps.pad(imagen, (lado, lado), color=(255, 255, 255))


def base(imagen):
    """Pasos 1–3 (fijos, sin azar): gris → RGB, padding y 224 × 224.

    Se pueden calcular UNA vez y guardar en memoria: así cada época no vuelve a
    abrir y achicar imágenes de 1000 px (ver vision/datos.py).
    """
    return a_cuadrado(imagen).resize((TAMANO, TAMANO), Image.BILINEAR)


def transformacion(entrenamiento=False, incluir_base=True):
    """Las transformaciones de train (con aumento) o de validación/test (sin aumento).

    incluir_base=False: la imagen ya viene con base() aplicada (cache en memoria).
    """
    from torchvision import transforms      # aquí y no arriba: la nube no lo tiene
    pasos = [transforms.Lambda(base)] if incluir_base else []
    if entrenamiento:
        pasos += [
            # ±3°, ±3 % de desplazamiento y 95–105 % de escala; fondo blanco.
            transforms.RandomAffine(degrees=3, translate=(0.03, 0.03), scale=(0.95, 1.05),
                                    fill=255),
            transforms.ColorJitter(brightness=0.2, contrast=0.2),   # escaneo más claro u oscuro
        ]
    pasos += [transforms.ToTensor(), transforms.Normalize(MEDIA_IMAGENET, DESV_IMAGENET)]
    return transforms.Compose(pasos)


def a_arreglo(imagen):
    """Lo mismo que transformacion(entrenamiento=False), pero solo con NumPy (para ONNX)."""
    x = np.asarray(base(imagen), dtype=np.float32) / 255                    # 0–255 → 0–1
    x = (x - np.float32(MEDIA_IMAGENET)) / np.float32(DESV_IMAGENET)        # normalizar por canal
    return x.transpose(2, 0, 1)[None]       # (alto, ancho, canal) → (lote de 1, canal, alto, ancho)


def abrir(ruta):
    """Abre una imagen: acepta una ruta, un archivo en memoria o una imagen PIL ya abierta.

    exif_transpose: el celular guarda la foto «acostada» y anota aparte (EXIF) cómo girarla.
    Sin esto, el modelo veía el documento de lado (pasó con una foto real en los logs).
    """
    imagen = ruta if isinstance(ruta, Image.Image) else Image.open(ruta)
    return ImageOps.exif_transpose(imagen)
