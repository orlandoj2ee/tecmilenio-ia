"""Representación: de texto limpio a vectores (números).

  bow        → CountVectorizer  · cuenta palabras y pares de palabras (1–2 gramas)
  tfidf      → TfidfVectorizer  · igual, pero baja el peso de lo que sale en todos lados
  tfidf_char → TfidfVectorizer  · pedazos de 3 a 5 letras: aguanta dedazos  ← ELEGIDA
"""
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

from orientabot.texto.pipeline import preprocesar


def crear_vectorizador(tipo='tfidf'):
    """Fábrica de vectorizadores.

    Se dejan las palabras que salen en 1 sola frase (min_df=1, el valor por defecto):
    con 40 frases por intención, una palabra rara puede ser la clave («kardex»).
    """
    if tipo == 'bow':
        # ngram_range=(1, 2): palabras sueltas + pares («control escolar», «fecha limite»).
        return CountVectorizer(ngram_range=(1, 2))
    if tipo == 'tfidf':
        # sublinear_tf: 1 + log(tf). Una palabra repetida 3 veces no pesa el triple.
        return TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    if tipo == 'tfidf_char':
        # char_wb: pedazos de 3 a 5 letras DENTRO de cada palabra.
        # «inscripcion» → « in», «ins», «nsc», «scr»… Un dedazo rompe solo unos cuantos.
        return TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True)
    raise ValueError(f'tipo desconocido: {tipo}')


def preparar(frases, tipo):
    """Preprocesa para la demostración del paso 4.

    Con n-gramas de caracteres no hace stemming: los pedazos de letras ya juntan variantes.
    """
    reduccion = None if tipo == 'tfidf_char' else 'stem'
    return [preprocesar(f, reduccion=reduccion) for f in frases]
