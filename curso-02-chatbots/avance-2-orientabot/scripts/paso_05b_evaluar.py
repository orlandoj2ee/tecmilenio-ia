"""Instrucción 5 (parte B) · Entrena el modelo final y lo evalúa por intención.

Lee la configuración de resultados/mejores_config.json (las 4 técnicas).
Evalúa NB y SVM en las 200 preguntas del Avance 1 y en las 33 de spanglish,
y compara intención por intención contra las reglas del Avance 1.

Salida:
  resultados/reporte_intenciones.txt
  resultados/matriz_confusion_texto.png
  modelos/modelo_intenciones.joblib     (lo usa el chatbot en la instrucción 9)

Correr desde codigo/:  python scripts/paso_05b_evaluar.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import json
from collections import Counter

import joblib
import matplotlib
matplotlib.use('Agg')                                  # sin ventana: solo guarda el PNG
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import ConfusionMatrixDisplay, accuracy_score, classification_report, f1_score

from orientabot.config import MODELOS, RESULTADOS
from orientabot.datasets.cargar import cargar_datos, leer_csv
from orientabot.texto.clasificador import aplicar_umbral, crear_modelo, elegir_umbral

datos = cargar_datos()
Xtr, ytr, grupos = datos['train']
Xte, yte, sucia = datos['test200']
Xsp, ysp, _ = datos['spanglish']
sucia, yte_a = np.array(sucia), np.array(yte)

elegidas = json.loads((RESULTADOS / 'mejores_config.json').read_text())
pred_reglas = np.array([f['detectada'] for f in leer_csv('resultados_reglas_avance1.csv')])

salida = []                     # todo lo que se imprime va también al .txt


def p(texto=''):
    print(texto)
    salida.append(texto)


# ---------------------------------------------------------------
# 1. Cada modelo: umbral por CV, entrenar, evaluar en los 2 tests
# ---------------------------------------------------------------
resumen = {}
for nombre, config in elegidas.items():
    p('=' * 90)
    p(f'{nombre.upper()} · {config}')
    p('=' * 90)
    umbral, exac_cv, _ = elegir_umbral(config, Xtr, ytr, grupos)
    modelo = crear_modelo(**config, probabilidades=True).fit(Xtr, ytr)
    clases = list(modelo.classes_)
    for etiqueta, X, y in [('Test Avance 1 (200)', Xte, yte), ('Test spanglish (33)', Xsp, ysp)]:
        probas = modelo.predict_proba(X)
        sin_u = aplicar_umbral(probas, clases, 0)
        con_u = aplicar_umbral(probas, clases, umbral)
        p(f'\n{etiqueta}')
        p(f'  Exactitud sin umbral      : {accuracy_score(y, sin_u):.1%}   '
          f'F1 macro: {f1_score(y, sin_u, average="macro"):.1%}')
        p(f'  Exactitud con umbral {umbral:.2f} : {accuracy_score(y, con_u):.1%}   '
          f'F1 macro: {f1_score(y, con_u, average="macro"):.1%}   '
          f'(fallback: {np.mean(con_u == "desconocida"):.0%})')
        if X is Xte:
            resumen[nombre] = (modelo, umbral, con_u, config)
            p(f'  Limpias: {np.mean(con_u[~sucia] == yte_a[~sucia]):.1%}   '
              f'Con errores de escritura: {np.mean(con_u[sucia] == yte_a[sucia]):.1%}')
    p(f'\n  Umbral elegido por CV: {umbral:.2f} (exactitud en CV: {exac_cv:.1%})')

# ---------------------------------------------------------------
# 2. Por intención: el mejor modelo contra las reglas
# ---------------------------------------------------------------
mejor = max(resumen, key=lambda n: f1_score(yte, resumen[n][2], average='macro'))
modelo, umbral, pred, config = resumen[mejor]
p('\n' + '=' * 90)
p(f'POR INTENCIÓN · {mejor.upper()} con umbral {umbral:.2f} vs. REGLAS del Avance 1 (200 preguntas)')
p('=' * 90)
p(classification_report(yte, pred, digits=2, zero_division=0))
p(f'  {"intención":16} {"n":>3} {"reglas":>8} {mejor:>8} {"cambio":>8}')
for c in sorted(set(yte)):
    m = yte_a == c
    r, ml = np.mean(pred_reglas[m] == c), np.mean(pred[m] == c)
    p(f'  {c:16} {m.sum():3} {r:8.0%} {ml:8.0%} {(ml - r) * 100:+7.0f} pts')
p(f'  {"TOTAL":16} {len(yte):3} {np.mean(pred_reglas == yte_a):8.0%} {np.mean(pred == yte_a):8.0%}')
p(f'  Reglas → limpias {np.mean(pred_reglas[~sucia] == yte_a[~sucia]):.0%} · '
  f'con errores {np.mean(pred_reglas[sucia] == yte_a[sucia]):.0%}')

p('\nConfusiones más comunes (esperada → detectada):')
for (e, d), n in Counter((e, d) for e, d in zip(yte, pred) if e != d).most_common(8):
    p(f'  {n:3}  {e:16} → {d}')

p('\nErrores del test de spanglish:')
pred_sp = aplicar_umbral(modelo.predict_proba(Xsp), list(modelo.classes_), umbral)
errores_sp = [(t, e, d) for t, e, d in zip(Xsp, ysp, pred_sp) if e != d]
for t, e, d in errores_sp:
    p(f'  [{e} → {d}] {t}')
if not errores_sp:
    p('  ninguno')

# ---------------------------------------------------------------
# 3. Guardar reporte, matriz de confusión y modelo
# ---------------------------------------------------------------
RESULTADOS.mkdir(exist_ok=True)
MODELOS.mkdir(exist_ok=True)
(RESULTADOS / 'reporte_intenciones.txt').write_text('\n'.join(salida), encoding='utf-8')
fig, ax = plt.subplots(figsize=(9, 8))
ConfusionMatrixDisplay.from_predictions(yte, pred, ax=ax, cmap='Blues', colorbar=False,
                                        xticks_rotation=45)
ax.set_title(f'Intenciones · {mejor.upper()} · test del Avance 1 (200 preguntas)')
fig.tight_layout()
fig.savefig(RESULTADOS / 'matriz_confusion_texto.png', dpi=150)
joblib.dump({'modelo': modelo, 'umbral': umbral, 'config': config, 'nombre': mejor},
            MODELOS / 'modelo_intenciones.joblib')
print('\nGuardados: resultados/reporte_intenciones.txt · resultados/matriz_confusion_texto.png'
      ' · modelos/modelo_intenciones.joblib')
