"""Arma el dataset de entrenamiento y revisa que no haya fuga contra los tests.

Idea central: entrenar y probar con frases DISTINTAS.
- Train: las 440 frases escritas + las de spanglish, cada una con una copia «sucia».
- Test: las 200 preguntas del Avance 1 (intactas) y el test de spanglish.
"""
import random
from difflib import SequenceMatcher   # mide qué tan parecidas son dos frases (0 a 1)

from orientabot.datasets.estudiantes import (ABRIDORES, CIERRES, DOS_TEMAS, PLANTILLAS,
                                             ensuciar, sin_acentos)
from orientabot.datasets.frases_intenciones import FRASES
from orientabot.texto.glosario import leer_spanglish

# Semilla distinta a la del pool (42): los dedazos del train no copian los del test.
SEMILLA = 7
# Si una frase de train se parece ≥ 0.80 a una del test, la marcamos como fuga.
UMBRAL_FUGA = 0.80


def simplificar(texto):
    """Minúsculas, sin acentos y sin signos: para comparar solo las palabras."""
    texto = sin_acentos(texto.lower())
    return ''.join(c for c in texto if c.isalnum() or c == ' ').strip()


def _parecido_maximo(frase, contra):
    """El parecido más alto de la frase contra una lista de frases ya simplificadas."""
    f = simplificar(frase)
    return max((SequenceMatcher(None, f, c).ratio(), c) for c in contra)


def revisar_fuga():
    """Frases escritas demasiado parecidas a las plantillas del test del Avance 1."""
    plantillas = [p for lista in PLANTILLAS.values() for p in lista] + [t for t, _ in DOS_TEMAS]
    plantillas = [simplificar(p) for p in plantillas]
    fugas = []
    for intencion, frases in FRASES.items():
        for frase in frases:
            parecido, cual = _parecido_maximo(frase, plantillas)
            if parecido >= UMBRAL_FUGA:
                fugas.append((parecido, intencion, frase, cual))
    return sorted(fugas, reverse=True)


def revisar_fuga_spanglish():
    """Frases del test de spanglish demasiado parecidas a alguna del train."""
    _, _, spanglish_train, spanglish_test = leer_spanglish()
    entrenamiento = [simplificar(f) for d in (FRASES, spanglish_train) for fs in d.values() for f in fs]
    fugas = []
    for intencion, frases in spanglish_test.items():
        for frase in frases:
            parecido, cual = _parecido_maximo(frase, entrenamiento)
            if parecido >= UMBRAL_FUGA:
                fugas.append((parecido, intencion, frase, cual))
    return sorted(fugas, reverse=True)


def copia_sucia(texto, intencion, rng):
    """Una versión «escrita con prisa»: muletillas + dedazos (funciones del Avance 1)."""
    # Muletillas solo a las de trámite, igual que en el pool de prueba.
    if intencion not in ('saludo', 'agradecimiento', 'despedida', 'ayuda'):
        abridor = rng.choice(ABRIDORES)
        if abridor:
            k = 1 if texto.startswith('¿') else 0          # salta el '¿' al bajar la letra
            texto = abridor + texto[:k] + texto[k].lower() + texto[k + 1:]
        texto += rng.choice(CIERRES)
    return ensuciar(texto, rng)                            # (texto_sucio, lista_de_errores)


def construir():
    """Las filas del train: frases escritas + spanglish, cada una con su copia sucia."""
    rng = random.Random(SEMILLA)
    _, _, spanglish_train, _ = leer_spanglish()
    filas = []
    grupo = 0          # id de la frase original: su copia sucia lleva el MISMO grupo
    for diccionario, origen in [(FRASES, 'escrita'), (spanglish_train, 'spanglish')]:
        for intencion, frases in diccionario.items():
            for frase in frases:
                grupo += 1
                filas.append({'texto': frase, 'intencion': intencion, 'origen': origen,
                              'errores': '', 'grupo': grupo})
                sucio, errores = copia_sucia(frase, intencion, rng)
                if sucio != frase:          # frases muy cortas («Hi») a veces no cambian
                    filas.append({'texto': sucio, 'intencion': intencion, 'origen': 'aumentada',
                                  'errores': '+'.join(errores), 'grupo': grupo})
    return filas
