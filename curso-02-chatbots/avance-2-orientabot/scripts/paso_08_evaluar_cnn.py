"""Instrucción 8 · Evalúa la CNN con las 5 evidencias de la rúbrica.

  1. Accuracy   2. Precision   3. Recall   4. F1-score   5. Matriz de confusión (imagen)

En 2 conjuntos que el modelo NUNCA vio al entrenar:
  - test de RVL-CDIP (500 imágenes, 100 por clase)
  - test de documentos mexicanos sintéticos (200: 40 por clase)

Evalúa los 4 experimentos (para comparar) y hace el reporte completo del ganador
(el mejor en VALIDACIÓN, elegido en la instrucción 7).

Salida:
  resultados/reporte_cnn.txt
  resultados/matriz_confusion_cnn.png · resultados/matriz_confusion_cnn_mx.png
  resultados/errores_cnn.png              (ejemplos mal clasificados)

Correr desde codigo/:  python scripts/paso_08_evaluar_cnn.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, classification_report,
                             f1_score, precision_score, recall_score)
from torch.utils.data import DataLoader

from orientabot.config import DATOS, MODELOS, RESULTADOS
from orientabot.vision.clases import CLASES
from orientabot.vision.datos import DocumentosEnMemoria
from orientabot.vision.entrenamiento import predecir
from orientabot.vision.prediccion import cargar_cnn

torch.set_num_threads(8)
salida = []


def p(texto=''):
    print(texto, flush=True)
    salida.append(texto)


def metricas(y, pred):
    """Las 4 métricas numéricas. Promedio macro: cada clase pesa igual."""
    return {'accuracy': accuracy_score(y, pred),
            'precision': precision_score(y, pred, average='macro', zero_division=0),
            'recall': recall_score(y, pred, average='macro', zero_division=0),
            'f1': f1_score(y, pred, average='macro', zero_division=0)}


def matriz(y, pred, titulo, archivo):
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ConfusionMatrixDisplay.from_predictions(y, pred, display_labels=CLASES, ax=ax, cmap='Blues',
                                            colorbar=False, xticks_rotation=30)
    ax.set_title(titulo, fontsize=11)
    ax.set_xlabel('Predicha')
    ax.set_ylabel('Real')
    fig.tight_layout()
    fig.savefig(RESULTADOS / archivo, dpi=150)
    plt.close(fig)


# --- Datos de prueba (sin aumento) ---
test = DocumentosEnMemoria(DATOS / 'imagenes' / 'test')
mx = DocumentosEnMemoria(DATOS / 'imagenes_mx')
cargador_test = DataLoader(test, batch_size=32)
cargador_mx = DataLoader(mx, batch_size=32)

# --- 1. Comparar los experimentos ---
resumen = json.loads((MODELOS / 'cnn_resumen.json').read_text())
ganador = json.loads((MODELOS / 'cnn_mejor.json').read_text())
p('=' * 88)
p('COMPARACIÓN DE EXPERIMENTOS (macro = promedio de las 5 clases)')
p('=' * 88)
p(f'  {"experimento":28} {"val":>6} {"accuracy":>9} {"precision":>10} {"recall":>7} {"F1":>6} {"MX acc":>7}')
predicciones = {}
for etiqueta, r in resumen.items():
    modelo = cargar_cnn(r['red'], r['modo'])
    probas, y = predecir(modelo, cargador_test)
    probas_mx, y_mx = predecir(modelo, cargador_mx)
    m = metricas(y, probas.argmax(1))
    predicciones[etiqueta] = (probas, y, probas_mx, y_mx)
    p(f'  {etiqueta:28} {r["exac_val"]:6.1%} {m["accuracy"]:9.1%} {m["precision"]:10.1%} '
      f'{m["recall"]:7.1%} {m["f1"]:6.1%} {np.mean(probas_mx.argmax(1) == y_mx):7.1%}')
p('  (val = validación, con la que se eligió · MX = test de documentos mexicanos)')

# --- 2. Reporte completo del modelo elegido ---
etiqueta = f'{ganador["red"]}·{ganador["modo"]}'
probas, y, probas_mx, y_mx = predicciones[etiqueta]
pred, pred_mx = probas.argmax(1), probas_mx.argmax(1)
p('\n' + '=' * 88)
p(f'ELEGIDO: {etiqueta} · test de RVL-CDIP (500 imágenes)')
p('=' * 88)
for nombre, valor in metricas(y, pred).items():
    p(f'  {nombre:10} {valor:.1%}')
p('\nPor clase:')
p(classification_report(y, pred, target_names=CLASES, digits=3, zero_division=0))

p('Confusiones más comunes (real → predicha):')
conf = [(int(((y == a) & (pred == b)).sum()), CLASES[a], CLASES[b])
        for a in range(len(CLASES)) for b in range(len(CLASES)) if a != b]
for n, a, b in sorted(conf, reverse=True)[:6]:
    p(f'  {n:3}  {a:12} → {b}')

p('\n' + '=' * 88)
p(f'ELEGIDO · test de documentos mexicanos sintéticos ({len(y_mx)} imágenes)')
p('=' * 88)
for nombre, valor in metricas(y_mx, pred_mx).items():
    p(f'  {nombre:10} {valor:.1%}')
p('\nPor clase:')
p(classification_report(y_mx, pred_mx, target_names=CLASES, digits=3, zero_division=0))

# El nombre del archivo es mx_NN_<plantilla>_<modo>.png
info = [r.stem.split('_', 2)[2].rsplit('_', 1) for r in mx.rutas]   # [plantilla, modo]
p('Por plantilla (aciertos / total):')
for plantilla in sorted({i[0] for i in info}):
    m = np.array([i[0] == plantilla for i in info])
    errores_a = {CLASES[c]: int(((pred_mx != y_mx) & m & (pred_mx == c)).sum()) for c in range(len(CLASES))}
    errores_a = ', '.join(f'{k} {v}' for k, v in errores_a.items() if v)
    p(f'  {plantilla:24} {int((pred_mx[m] == y_mx[m]).sum()):3} / {m.sum():3}  '
      f'({np.mean(pred_mx[m] == y_mx[m]):.0%}){"   errores → " + errores_a if errores_a else ""}')
p('\nPor modo:')
for modo in ['escaneo', 'foto']:
    m = np.array([i[1] == modo for i in info])
    p(f'  {modo:8} {np.mean(pred_mx[m] == y_mx[m]):.1%}  ({m.sum()} documentos)')

# --- 3. Figuras ---
RESULTADOS.mkdir(exist_ok=True)
matriz(y, pred, f'CNN {etiqueta} · test RVL-CDIP (500)', 'matriz_confusion_cnn.png')
matriz(y_mx, pred_mx, f'CNN {etiqueta} · documentos mexicanos (20)', 'matriz_confusion_cnn_mx.png')

errores = np.where(pred != y)[0]
rng = np.random.default_rng(0)
muestra = rng.choice(errores, min(8, len(errores)), replace=False)
fig, ejes = plt.subplots(2, 4, figsize=(10, 7))
for eje, i in zip(ejes.flat, muestra):
    eje.imshow(Image.open(test.rutas[i]), cmap='gray')
    eje.set_title(f'real: {CLASES[y[i]]}\npredicha: {CLASES[pred[i]]} ({probas[i].max():.0%})',
                  fontsize=9)
    eje.set_xticks([]), eje.set_yticks([])
fig.suptitle('Ejemplos mal clasificados (test RVL-CDIP)')
fig.tight_layout()
fig.savefig(RESULTADOS / 'errores_cnn.png', dpi=120)

(RESULTADOS / 'reporte_cnn.txt').write_text('\n'.join(salida), encoding='utf-8')
print('\nGuardados: resultados/reporte_cnn.txt · matriz_confusion_cnn.png · '
      'matriz_confusion_cnn_mx.png · errores_cnn.png')
