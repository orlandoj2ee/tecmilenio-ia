"""Instrucción 6 (parte B) · Genera el test de documentos mexicanos sintéticos.

40 documentos por clase = 200. NUNCA se entrena con ellos: miden si el modelo
generaliza a documentos distintos a los de RVL-CDIP (como el test de spanglish).

Versión 2 (más variedad):
  - 2 o 3 plantillas por clase (oficio, ticket, ficha de depósito, aviso, menú…)
  - mitad «escaneados» y mitad «fotos de celular» (perspectiva, sombra, JPEG)

Salida: datos/imagenes_mx/{clase}/*.png  ·  resultados/muestras_mx.png
Correr desde codigo/:  python scripts/paso_06b_documentos_mexicanos.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from orientabot.config import DATOS, RESULTADOS
from orientabot.datasets.documentos_mx import generar
from orientabot.vision.clases import CLASES

POR_CLASE = 40
MUESTRA = 6                        # cuántos por clase se ven en la figura
DESTINO = DATOS / 'imagenes_mx'

shutil.rmtree(DESTINO, ignore_errors=True)          # empezar limpio
fig, ejes = plt.subplots(len(CLASES), MUESTRA, figsize=(12, 11))
for i, clase in enumerate(CLASES):
    (DESTINO / clase).mkdir(parents=True)
    for j in range(POR_CLASE):
        img, plantilla, modo = generar(clase, semilla=1000 * i + j)
        # El nombre dice de qué plantilla y modo es: así la evaluación ve dónde falla.
        img.save(DESTINO / clase / f'mx_{j:02d}_{plantilla}_{modo}.png')
        if j < MUESTRA:
            ejes[i, j].imshow(img, cmap='gray')
            ejes[i, j].set_xticks([]), ejes[i, j].set_yticks([])
    ejes[i, 0].set_ylabel(clase, fontsize=12)
fig.suptitle(f'Test de documentos mexicanos sintéticos · {POR_CLASE} por clase (no se entrenan)')
fig.tight_layout()
RESULTADOS.mkdir(exist_ok=True)
fig.savefig(RESULTADOS / 'muestras_mx.png', dpi=110)
print(f'{len(CLASES) * POR_CLASE} documentos en datos/imagenes_mx/ · resultados/muestras_mx.png')
