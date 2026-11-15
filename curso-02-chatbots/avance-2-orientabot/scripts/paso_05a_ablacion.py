"""Instrucción 5 (parte A) · Ablación: cuánto aporta cada técnica y cada representación.

108 combinaciones:
  normalización (no · básica · con glosario) × stopwords (sí · no)
  × reducción (ninguna · stemming · lematización) × representación (BoW · TF-IDF · caracteres)
  × modelo (Naive Bayes · SVM)

Se califica con validación cruzada sobre el train (GroupKFold, 5 pliegues).
Las columnas de test se guardan solo para el análisis: NO se usan para elegir.

Salida: resultados/resultados_ablacion.csv
Correr desde codigo/:  python scripts/paso_05a_ablacion.py      (~30 s)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import csv
import itertools
import time

import numpy as np
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupKFold, cross_val_score

from orientabot.config import RESULTADOS
from orientabot.datasets.cargar import cargar_datos
from orientabot.texto.clasificador import crear_modelo

OPCIONES = {
    'normalizacion': ['no', 'basica', 'jerga'],
    'stop': [False, True],
    'reduccion': [None, 'stem', 'lema'],
    'representacion': ['bow', 'tfidf', 'tfidf_char'],
    'modelo': ['nb', 'svm'],
}

datos = cargar_datos()
Xtr, ytr, grupos = datos['train']
Xte, yte, sucia = datos['test200']
Xsp, ysp, _ = datos['spanglish']
sucia, yte_a = np.array(sucia), np.array(yte)
cv = GroupKFold(n_splits=5)

filas = []
combinaciones = list(itertools.product(*OPCIONES.values()))
inicio = time.time()
for n, valores in enumerate(combinaciones, 1):
    config = dict(zip(OPCIONES, valores))
    modelo = crear_modelo(**config)
    f1_cv = cross_val_score(modelo, Xtr, ytr, cv=cv, groups=grupos, scoring='f1_macro')
    modelo.fit(Xtr, ytr)
    pred, pred_sp = modelo.predict(Xte), modelo.predict(Xsp)
    filas.append({**config, 'reduccion': config['reduccion'] or 'ninguna',
                  'f1_cv': round(f1_cv.mean(), 4), 'f1_cv_std': round(f1_cv.std(), 4),
                  'exac_test200': round(accuracy_score(yte, pred), 4),
                  'exac_limpias': round(np.mean(pred[~sucia] == yte_a[~sucia]), 4),
                  'exac_errores': round(np.mean(pred[sucia] == yte_a[sucia]), 4),
                  'f1_test200': round(f1_score(yte, pred, average='macro'), 4),
                  'exac_spanglish': round(accuracy_score(ysp, pred_sp), 4)})
    if n % 12 == 0:
        print(f'  {n}/{len(combinaciones)} combinaciones · {time.time() - inicio:.0f} s')

RESULTADOS.mkdir(exist_ok=True)
with open(RESULTADOS / 'resultados_ablacion.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0]))
    w.writeheader()
    w.writerows(filas)

# Mejor de cada modelo SOLO por F1 en CV (referencia; la elección final está en
# resultados/mejores_config.json: las 4 técnicas, decisión del curso).
for m in ['nb', 'svm']:
    mejor = max((f for f in filas if f['modelo'] == m), key=lambda f: f['f1_cv'])
    print(f'\nMejor {m.upper()} por CV: {mejor["representacion"]}, norm={mejor["normalizacion"]}, '
          f'stop={mejor["stop"]}, reduccion={mejor["reduccion"]}')
    print(f'  F1 CV {mejor["f1_cv"]:.1%} ± {mejor["f1_cv_std"]:.1%} · test200 {mejor["exac_test200"]:.1%}'
          f' (limpias {mejor["exac_limpias"]:.1%}, errores {mejor["exac_errores"]:.1%})'
          f' · spanglish {mejor["exac_spanglish"]:.1%}')

# Efecto de cada decisión: promedio de las combinaciones que tienen esa opción.
print('\nEFECTO PROMEDIO DE CADA DECISIÓN (sobre las 108 combinaciones)')
print(f'  {"decisión":28} {"F1 CV":>7} {"test200":>8} {"errores":>8} {"spanglish":>10}')
for clave, valores in OPCIONES.items():
    for v in valores:
        v = (v or 'ninguna') if clave == 'reduccion' else v
        sub = [f for f in filas if f[clave] == v]
        print(f'  {clave + " = " + str(v):28} {np.mean([f["f1_cv"] for f in sub]):7.1%} '
              f'{np.mean([f["exac_test200"] for f in sub]):8.1%} '
              f'{np.mean([f["exac_errores"] for f in sub]):8.1%} '
              f'{np.mean([f["exac_spanglish"] for f in sub]):10.1%}')
    print()
