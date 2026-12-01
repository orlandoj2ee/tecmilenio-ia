"""Instrucción 7 · Entrena las CNN con transfer learning (EfficientNet-B0 y ResNet50).

Experimentos (cada uno parte de la red preentrenada en ImageNet):
  1. efficientnet_b0 · congelado     solo la última capa
  2. efficientnet_b0 · fine_tuning   + últimos bloques, empezando del experimento 1
  3. resnet50        · congelado
  4. resnet50        · fine_tuning   + layer4, empezando del experimento 3

Se elige el mejor por exactitud en VALIDACIÓN. El test se usa en la instrucción 8.

Salida:
  modelos/cnn_<modelo>_<modo>.pt          pesos de cada experimento
  modelos/cnn_mejor.json                  cuál ganó
  resultados/historial_cnn.csv · resultados/curvas_cnn.png

Correr desde codigo/:  python scripts/paso_07_entrenar_cnn.py  [efficientnet_b0|resnet50]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import csv
import json
import time

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import torch

from orientabot.config import MODELOS, RESULTADOS, SEMILLA
from orientabot.vision.datos import cargadores
from orientabot.vision.entrenamiento import entrenar
from orientabot.vision.modelos import congelar, contar, crear_cnn

torch.manual_seed(SEMILLA)
torch.set_num_threads(8)                  # 8 núcleos físicos del Xeon

# Cuántas épocas y qué tan rápido aprende cada modo.
PLAN = {'congelado': dict(epocas=6, lr=1e-3), 'fine_tuning': dict(epocas=4, lr=1e-3)}
REDES = sys.argv[1:] or ['efficientnet_b0', 'resnet50']

print('Cargando imágenes en memoria…', flush=True)
t0 = time.time()
datos = cargadores()
print(f'  listo en {time.time() - t0:.0f} s: '
      + ', '.join(f'{p} {len(c.dataset)}' for p, c in datos.items()))

MODELOS.mkdir(exist_ok=True)
RESULTADOS.mkdir(exist_ok=True)
archivo_hist = RESULTADOS / 'historial_cnn.csv'
historial = list(csv.DictReader(open(archivo_hist))) if archivo_hist.exists() else []
resumen_archivo = MODELOS / 'cnn_resumen.json'
resumen = json.loads(resumen_archivo.read_text()) if resumen_archivo.exists() else {}

for nombre in REDES:
    red = crear_cnn(nombre)
    for modo in ['congelado', 'fine_tuning']:            # el 2.º parte de lo que dejó el 1.º
        etiqueta = f'{nombre}·{modo}'
        congelar(red, modo)
        total, entrenan = contar(red)
        print(f'\n{etiqueta}: {total / 1e6:.1f} M parámetros, se entrenan {entrenan / 1e6:.2f} M '
              f'({entrenan / total:.1%})', flush=True)
        t0 = time.time()
        hist, mejor_val = entrenar(red, datos, modo, nombre=etiqueta, **PLAN[modo])
        minutos = (time.time() - t0) / 60
        torch.save(red.state_dict(), MODELOS / f'cnn_{nombre}_{modo}.pt')
        historial = [h for h in historial if h['modelo'] != etiqueta] + hist
        resumen[etiqueta] = {'red': nombre, 'modo': modo, 'exac_val': float(mejor_val),
                             'minutos': round(minutos, 1), 'param_entrenados': entrenan,
                             'param_totales': total}
        print(f'  → mejor validación {mejor_val:.1%} · {minutos:.1f} min', flush=True)

        # Guardar después de CADA experimento: si algo se corta, no se pierde lo hecho.
        with open(archivo_hist, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(historial[0]))
            w.writeheader()
            w.writerows(historial)
        resumen_archivo.write_text(json.dumps(resumen, indent=2))

# --- Resumen y ganador por validación ---
print('\nRESUMEN (exactitud en validación)')
for etiqueta, r in sorted(resumen.items(), key=lambda kv: -kv[1]['exac_val']):
    print(f'  {etiqueta:30} {r["exac_val"]:.1%} · {r["minutos"]} min · '
          f'{r["param_entrenados"] / 1e6:.2f} M de {r["param_totales"] / 1e6:.1f} M entrenados')
ganador = max(resumen, key=lambda k: resumen[k]['exac_val'])
print(f'\nMejor en validación: {ganador}')
# OJO: la elección final NO es automática. resnet50 y efficientnet empataron en validación
# (1 punto = 5 imágenes) y se eligió efficientnet_b0·fine_tuning por eficiencia.
# Esa decisión está escrita a mano en modelos/cnn_mejor.json; este script no la sobrescribe.

# --- Curvas: exactitud de train y val por época ---
fig, ejes = plt.subplots(1, len(resumen), figsize=(4 * len(resumen), 3.5), sharey=True)
ejes = ejes if len(resumen) > 1 else [ejes]
for eje, etiqueta in zip(ejes, resumen):
    filas = [h for h in historial if h['modelo'] == etiqueta]
    epocas = [int(h['epoca']) for h in filas]
    eje.plot(epocas, [float(h['exac_train']) for h in filas], 'o-', label='train')
    eje.plot(epocas, [float(h['exac_val']) for h in filas], 's-', label='validación')
    eje.set_title(etiqueta, fontsize=10)
    eje.set_xlabel('época')
    eje.grid(alpha=0.3)
ejes[0].set_ylabel('exactitud')
ejes[0].legend()
fig.tight_layout()
fig.savefig(RESULTADOS / 'curvas_cnn.png', dpi=120)
print('Guardado: resultados/curvas_cnn.png')
