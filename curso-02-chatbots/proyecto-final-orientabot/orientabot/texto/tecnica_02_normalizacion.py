"""Técnica 2 · NORMALIZACIÓN: minúsculas, sin acentos, sin signos + glosario de jerga.

['¿Dónde', 'checo', 'Ocupo', 'porfa', '!']  →  ['donde', 'revisar', 'necesito', 'por', 'favor']
"""
import re

from orientabot.texto.glosario import leer_spanglish
from orientabot.texto.tecnica_04_reduccion import STEMMER
from orientabot.texto.utilidades import quitar_acentos

JERGA = leer_spanglish()[0]          # {'checar': 'revisar', 'ocupo': 'necesito', ...}

# Glosario por RAÍZ: así 'checo', 'checan' y 'checarlo' también caen en 'checar'.
# Solo raíces de 4+ letras: las cortas ('q', 'ty') se buscan exactas.
JERGA_RAIZ = {}
for origen, destino in JERGA.items():
    raiz = STEMMER.stem(origen)
    if len(raiz) >= 4:
        JERGA_RAIZ.setdefault(raiz, destino)   # gana la 1.ª: 'ocupo' → 'necesito' (no 'ocupamos')


def normalizar(tokens, jerga=True):
    """Limpia cada token y aplica el glosario.

    El glosario puede devolver 2 palabras ('porfa' → 'por favor'): por eso se vuelve a partir.
    """
    salida = []
    for t in tokens:
        t = quitar_acentos(t.lower())
        t = re.sub(r'[^a-zñ-]', '', t).strip('-')     # deja letras (y el guion de 'e-mail')
        if not t:
            continue                                   # era un signo o un número: fuera
        if jerga:
            # 1.º la palabra exacta; si no está, su raíz.
            destino = JERGA.get(t) or JERGA_RAIZ.get(STEMMER.stem(t))
            if destino:
                salida.extend(destino.split())         # 'por favor' → ['por', 'favor']
                continue
        salida.append(t)
    return salida
