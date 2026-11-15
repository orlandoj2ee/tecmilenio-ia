"""Técnica 1 · TOKENIZACIÓN: partir la frase en palabras y signos.

'¿Dónde checo?'  →  ['¿Dónde', 'checo', '?']
"""
import nltk

# NLTK necesita su modelo de oraciones (punkt). En Colab no viene: se baja la 1.ª vez.
try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt_tab', quiet=True)


def tokenizar(texto):
    """word_tokenize separa los signos pegados (',', '!!') mejor que un simple split()."""
    return nltk.word_tokenize(texto, language='spanish')
