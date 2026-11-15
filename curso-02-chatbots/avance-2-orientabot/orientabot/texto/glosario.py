"""Lee datos/spanglish.txt: el glosario de jerga y las frases de spanglish.

El archivo tiene secciones:
  [jerga]              checar -> revisar****     (los * = qué tan común, según el usuario)
  [train:becas]        frases que se agregan al entrenamiento
  [test:becas]         frases del test de spanglish (nunca se entrenan)
"""
from functools import lru_cache

from orientabot.config import DATOS
from orientabot.texto.utilidades import quitar_acentos

ARCHIVO = DATOS / 'spanglish.txt'


@lru_cache(maxsize=None)          # se lee una sola vez aunque lo llamen mil veces
def leer_spanglish(ruta=ARCHIVO):
    """Regresa (jerga, frecuencia, train, test).

    jerga      {'checar': 'revisar', ...}   claves y valores ya sin acentos
    frecuencia {'checar': 4, ...}           número de * que les puso el usuario
    train/test {'becas': [frases], ...}
    """
    jerga, frecuencia, train, test = {}, {}, {}, {}
    seccion = None
    for linea in ruta.read_text(encoding='utf-8').splitlines():
        linea = linea.strip()
        if not linea or linea.startswith('#'):
            continue                                   # vacía o comentario
        if linea.startswith('['):
            seccion = linea.strip('[]')                # 'jerga', 'train:becas', 'test:becas'
            continue
        if seccion == 'jerga':
            estrellas = len(linea) - len(linea.rstrip('*'))       # cuántos * al final
            origen, destino = (p.strip() for p in linea.rstrip('*').split('->'))
            clave = quitar_acentos(origen.lower())
            jerga[clave] = quitar_acentos(destino.lower())
            frecuencia[clave] = estrellas
        else:
            tipo, intencion = seccion.split(':')
            (train if tipo == 'train' else test).setdefault(intencion, []).append(linea)
    return jerga, frecuencia, train, test
