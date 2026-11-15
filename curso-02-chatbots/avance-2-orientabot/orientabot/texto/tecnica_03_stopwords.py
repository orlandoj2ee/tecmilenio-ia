"""Técnica 3 · STOPWORDS: quitar palabras que no distinguen intenciones (el, de, mi, para).

['donde', 'revisar', 'mi', 'horario']  →  ['revisar', 'horario']
"""
import nltk
from nltk.corpus import stopwords

from orientabot.texto.utilidades import quitar_acentos

try:
    stopwords.words('spanish')
except LookupError:
    nltk.download('stopwords', quiet=True)

# Palabras funcionales del inglés que ahora aparecen por el spanglish.
STOP_INGLES = {'the', 'a', 'an', 'my', 'me', 'i', 'you', 'to', 'of', 'in', 'on', 'for',
               'is', 'are', 'it', 'and', 'or', 'can', 'do', 'so', 'there', 'what'}

# PROTEGIDAS: están en la lista de NLTK, pero aquí cargan el significado.
#   no    → «no puedo entrar», «no me carga el horario»
#   hasta → «hasta luego», «hasta otra»   (despedidas)
#   todo  → «eso es todo»
#   hubo  → «qué hubo»                    (saludo)
PROTEGIDAS = {'no', 'hasta', 'todo', 'hubo'}

# Lista final = NLTK español (sin acentos) + inglés − protegidas
STOP = ({quitar_acentos(w) for w in stopwords.words('spanish')} | STOP_INGLES) - PROTEGIDAS


def quitar_stop(tokens):
    """Quita las stopwords. Si la frase se queda vacía, regresa la original.

    Un vector en ceros no le dice nada al modelo; mejor conservar algo.
    """
    filtrados = [t for t in tokens if t not in STOP]
    return filtrados or tokens
