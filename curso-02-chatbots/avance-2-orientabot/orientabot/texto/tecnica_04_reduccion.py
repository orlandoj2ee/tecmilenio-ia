"""Técnica 4 · STEMMING o LEMATIZACIÓN: juntar las variantes de una palabra.

  stemming (principal)  recorta la terminación     becas → bec · inscribirme → inscrib
  lematización          forma de diccionario       becas → beca · fui → ir

Elegimos stemming: ~100× más rápido, aguanta dedazos, y spaCy se equivoca con
nuestro texto (Hola → «holar», verlo → «ver él», Canvas → «canva»).
"""
from functools import lru_cache

from nltk.stem import SnowballStemmer

STEMMER = SnowballStemmer('spanish')


@lru_cache(maxsize=None)
def _spacy():
    """Carga spaCy solo si se pide lematizar (tarda unos segundos)."""
    import spacy
    return spacy.load('es_core_news_sm', disable=['ner', 'parser'])


def reducir(tokens, metodo='stem'):
    """metodo: 'stem' · 'lema' · None (sin reducir)."""
    if metodo == 'stem':
        return [STEMMER.stem(t) for t in tokens]
    if metodo == 'lema':
        return [t.lemma_ for t in _spacy()(' '.join(tokens))]
    return tokens
