"""Revisar lo que llega ANTES de dárselo a los modelos. Nunca confíes en la entrada."""
import re
import warnings
from io import BytesIO

from PIL import Image, ImageOps

MAX_MB = 10                        # tamaño máximo de la petición completa
MAX_PIXELES = 40_000_000           # «bomba»: archivo chico que se expande a gigas en memoria
MAX_TEXTO = 5000                   # tope duro; el agente pide resumir desde 1000
FORMATOS = ['PNG', 'JPEG', 'WEBP']
SESION_VALIDA = re.compile(r'[A-Za-z0-9-]{8,64}')


class ErrorCliente(Exception):
    """La petición está mal: se contesta con un mensaje claro y su código HTTP (4xx)."""

    def __init__(self, codigo, mensaje, http=400):
        super().__init__(mensaje)
        self.codigo, self.mensaje, self.http = codigo, mensaje, http


def validar_texto(valor, obligatorio=False):
    if valor is None:
        valor = ''
    if not isinstance(valor, str):                       # p. ej. {"texto": 123}
        raise ErrorCliente('texto_invalido', 'El campo «texto» debe ser una cadena.')
    if obligatorio and not valor.strip():
        raise ErrorCliente('texto_vacio', 'Escribe una consulta en el campo «texto».')
    if len(valor) > MAX_TEXTO:
        raise ErrorCliente('texto_largo', f'El texto pasa de {MAX_TEXTO} caracteres.', 413)
    return valor


def validar_sesion(valor):
    if not isinstance(valor, str) or not SESION_VALIDA.fullmatch(valor):   # fullmatch: TODO el texto
        raise ErrorCliente('sesion_invalida', 'La sesión debe tener de 8 a 64 letras, números o guiones.')
    return valor


def validar_imagen(archivo):
    """Archivo subido → imagen de PIL. No importa la extensión: se revisa el CONTENIDO."""
    if archivo is None or not archivo.filename:
        raise ErrorCliente('falta_imagen', 'Adjunta un archivo en el campo «imagen».')
    datos = archivo.read()
    if not datos:
        raise ErrorCliente('imagen_vacia', 'El archivo está vacío.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')               # el límite de píxeles lo ponemos nosotros
            imagen = Image.open(BytesIO(datos), formats=FORMATOS)   # solo lee el encabezado
        ancho, alto = imagen.size
        if ancho * alto > MAX_PIXELES:
            raise ErrorCliente('imagen_grande', 'La imagen tiene demasiados píxeles.', 413)
        if max(ancho, alto) > 20 * min(ancho, alto):      # a_cuadrado() la haría enorme
            raise ErrorCliente('imagen_alargada', 'La imagen es demasiado alargada para ser un documento.')
        imagen.load()                                     # aquí sí se descomprime
        imagen = ImageOps.exif_transpose(imagen)          # foto de celular: enderezarla
        imagen.thumbnail((2000, 2000))                    # la CNN usa 224: no hace falta más
        return imagen
    except ErrorCliente:
        raise                                             # el nuestro pasa tal cual
    except Exception as error:
        raise ErrorCliente('imagen_invalida', 'No pude abrir la imagen. Sube un PNG, JPG o WEBP válido.',
                           415) from error
