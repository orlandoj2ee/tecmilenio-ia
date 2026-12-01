"""Funciones pequeñas que usan varios módulos."""
import unicodedata


def quitar_acentos(texto):
    """'inscripción' → 'inscripcion'.

    NFD separa cada letra de su acento ('ó' → 'o' + '´').
    Luego tiramos los acentos (categoría 'Mn' = marca).
    """
    texto = unicodedata.normalize('NFD', texto)
    return ''.join(c for c in texto if unicodedata.category(c) != 'Mn')
