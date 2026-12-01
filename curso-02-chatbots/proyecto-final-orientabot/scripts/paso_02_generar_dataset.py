"""Instrucción 2 · Genera el dataset de entrenamiento y el test de spanglish.

Salida:
  datos/intenciones_train.csv   (frases escritas + spanglish + copias sucias)
  datos/test_spanglish.csv      (nunca se entrena con él)
Imprime: frases por intención, fuga contra los tests y ejemplos de copias sucias.

Correr desde codigo/:  python scripts/paso_02_generar_dataset.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import csv
from collections import Counter

from orientabot.config import DATOS
from orientabot.datasets.frases_intenciones import FRASES
from orientabot.datasets.intenciones import (UMBRAL_FUGA, construir, revisar_fuga,
                                             revisar_fuga_spanglish, simplificar)
from orientabot.texto.glosario import leer_spanglish


def imprimir_fugas(titulo, fugas):
    print(f'\n{titulo} (parecido ≥ {UMBRAL_FUGA}): {len(fugas)}')
    for parecido, intencion, frase, cual in fugas:
        print(f'  {parecido:.2f}  [{intencion}] «{frase}»  ~  «{cual}»')


# 1) Cuántas frases hay por intención (deben ser 40 cada una).
print('Frases escritas por intención:')
for intencion, frases in FRASES.items():
    repetidas = len(frases) - len(set(map(simplificar, frases)))
    aviso = f'  ← {repetidas} repetidas' if repetidas else ''
    print(f'  {intencion:16} {len(frases):3}{aviso}')

# 2) Fuga de las frases escritas contra el test del Avance 1.
imprimir_fugas('Fuga train vs. test del Avance 1', revisar_fuga())

# 3) Guardar el train.
filas = construir()
with open(DATOS / 'intenciones_train.csv', 'w', newline='', encoding='utf-8') as f:
    escritor = csv.DictWriter(f, fieldnames=['texto', 'intencion', 'origen', 'errores', 'grupo'])
    escritor.writeheader()
    escritor.writerows(filas)
print(f'\nintenciones_train.csv: {len(filas)} filas {dict(Counter(f["origen"] for f in filas))}')

# 4) Guardar el test de spanglish y revisar su fuga contra el train.
_, _, _, spanglish_test = leer_spanglish()
with open(DATOS / 'test_spanglish.csv', 'w', newline='', encoding='utf-8') as f:
    escritor = csv.writer(f)
    escritor.writerow(['texto', 'intencion'])
    escritor.writerows((fr, i) for i, frs in spanglish_test.items() for fr in frs)
print(f'test_spanglish.csv: {sum(map(len, spanglish_test.values()))} frases')
imprimir_fugas('Fuga test spanglish vs. train', revisar_fuga_spanglish())

# 5) Ejemplos de copias sucias.
print('\nEjemplos de copias sucias:')
for f in [f for f in filas if f['origen'] == 'aumentada'][::80]:
    print(f'  [{f["intencion"]}] {f["texto"]}')
