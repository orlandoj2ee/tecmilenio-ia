"""Texto: de una frase cruda a una intención.

Orden de lectura (el mismo orden en que se aplican):
  1. tecnica_01_tokenizacion.py    → partir en palabras
  2. tecnica_02_normalizacion.py   → minúsculas, sin acentos, glosario de jerga
  3. tecnica_03_stopwords.py       → quitar palabras vacías
  4. tecnica_04_reduccion.py       → stemming o lematización
  pipeline.py                     → une las 4: preprocesar(texto)
  representacion.py               → texto limpio → números (BoW / TF-IDF)
  clasificador.py                 → números → intención (Naive Bayes / SVM)

Apoyo: utilidades.py (quitar acentos) y glosario.py (lee datos/spanglish.txt).
"""
from orientabot.texto.pipeline import preprocesar  # atajo: from orientabot.texto import preprocesar
