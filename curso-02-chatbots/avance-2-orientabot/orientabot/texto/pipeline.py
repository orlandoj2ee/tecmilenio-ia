"""Une las 4 técnicas en orden: preprocesar(texto) → texto limpio.

  '¿Dónde checo mi horario? Ocupo verlo porfa!!'
     1 tokenizar    → ['¿Dónde', 'checo', 'mi', 'horario', '?', 'Ocupo', ...]
     2 normalizar   → ['donde', 'revisar', 'mi', 'horario', 'necesito', 'verlo', 'por', 'favor']
     3 quitar_stop  → ['revisar', 'horario', 'necesito', 'verlo', 'favor']
     4 reducir      → ['revis', 'horari', 'necesit', 'verl', 'favor']
  →  'revis horari necesit verl favor'
"""
from orientabot.texto.tecnica_01_tokenizacion import tokenizar
from orientabot.texto.tecnica_02_normalizacion import normalizar
from orientabot.texto.tecnica_03_stopwords import quitar_stop
from orientabot.texto.tecnica_04_reduccion import reducir


def preprocesar(texto, normalizar_=True, jerga=True, stop=True, reduccion='stem'):
    """Regresa el texto limpio como cadena (lo que pide TfidfVectorizer).

    Cada técnica se puede apagar para medir cuánto aporta (ver scripts/paso_05a_ablacion.py).
    Sin normalizar, solo se baja a minúsculas: si no, «Beca» y «beca» serían palabras
    distintas y mediríamos las mayúsculas, no la normalización.
    """
    tokens = tokenizar(texto)                                      # 1
    if normalizar_:
        tokens = normalizar(tokens, jerga=jerga)                   # 2
    else:
        tokens = [t.lower() for t in tokens if any(c.isalnum() for c in t)]
    if stop:
        tokens = quitar_stop(tokens)                               # 3
    tokens = reducir(tokens, reduccion)                            # 4
    return ' '.join(tokens)
