"""Instrucción 6 · Prepara el dataset de imágenes de documentos.

1. Lee el subconjunto de RVL-CDIP (datos/rvl_cdip_parquet/, 400/100/100 por tipo).
2. Se queda con 6 tipos y los convierte en nuestras 5 clases (orientabot/vision/clases.py).
3. «otro» junta 2 tipos: tomamos la MITAD de cada uno para que quede balanceado.
4. Guarda PNG en datos/imagenes/{train,val,test}/{clase}/  (formato ImageFolder).
5. Imprime cuántas hay, sus tamaños, y guarda resultados/muestras_imagenes.png
   y resultados/padding_vs_estirar.png.

Correr desde codigo/:  python scripts/paso_06_preparar_imagenes.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import io
from collections import Counter

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from orientabot.config import DATOS, RESULTADOS, SEMILLA
from orientabot.vision.clases import CLASES, MAPEO_RVL
from orientabot.vision.transformaciones import TAMANO, a_cuadrado

ORIGEN = DATOS / 'rvl_cdip_parquet'
DESTINO = DATOS / 'imagenes'
NOMBRES_RVL = ['letter', 'form', 'email', 'handwritten', 'advertisement', 'scientific report',
               'scientific publication', 'specification', 'file folder', 'news article',
               'budget', 'invoice', 'presentation', 'questionnaire', 'resume', 'memo']
PARTES = {'train': ['train_0', 'train_1'], 'val': ['validation_0'], 'test': ['test_0']}

rng = np.random.default_rng(SEMILLA)
tamanos = []
resumen = Counter()

for parte, archivos in PARTES.items():
    # Solo leemos las columnas que usamos: la imagen (bytes) y la etiqueta (número).
    df = pd.concat([pd.read_parquet(ORIGEN / f'{a}.parquet', columns=['image', 'label'])
                    for a in archivos], ignore_index=True)
    df['rvl'] = df['label'].map(lambda i: NOMBRES_RVL[i])
    df = df[df['rvl'].isin(MAPEO_RVL)]

    # «otro» = news article + advertisement: la mitad de cada uno → mismo tamaño que las demás.
    por_tipo = df.groupby('rvl').size()
    n_clase = por_tipo['letter']                       # 400 en train, 100 en val/test
    partes_df = []
    for rvl, grupo in df.groupby('rvl'):
        if MAPEO_RVL[rvl] == 'otro':
            grupo = grupo.sample(n=n_clase // 2, random_state=SEMILLA)
        partes_df.append(grupo)
    df = pd.concat(partes_df)

    for i, fila in enumerate(df.itertuples()):
        clase = MAPEO_RVL[fila.rvl]
        carpeta = DESTINO / parte / clase
        carpeta.mkdir(parents=True, exist_ok=True)
        imagen = Image.open(io.BytesIO(fila.image['bytes']))
        tamanos.append(imagen.size)
        imagen.convert('L').save(carpeta / f'{fila.rvl.replace(" ", "_")}_{i:04d}.png')
        resumen[(parte, clase)] += 1

# --- Resumen ---
print(f'{"clase":12} {"train":>6} {"val":>5} {"test":>5}')
for c in CLASES:
    print(f'{c:12} {resumen[("train", c)]:6} {resumen[("val", c)]:5} {resumen[("test", c)]:5}')
print(f'{"TOTAL":12} {sum(v for (p, _), v in resumen.items() if p == "train"):6} '
      f'{sum(v for (p, _), v in resumen.items() if p == "val"):5} '
      f'{sum(v for (p, _), v in resumen.items() if p == "test"):5}')
anchos, altos = zip(*tamanos)
print(f'\nTamaño original: ancho {min(anchos)}–{max(anchos)} px, alto {min(altos)}–{max(altos)} px')
print(f'Proporción alto/ancho típica: {np.median(np.array(altos) / np.array(anchos)):.2f} '
      f'(un documento es más alto que ancho)')

# --- Figura 1: 4 ejemplos por clase ---
RESULTADOS.mkdir(exist_ok=True)
fig, ejes = plt.subplots(len(CLASES), 4, figsize=(8, 11))
for fila_ejes, clase in zip(ejes, CLASES):
    rutas = sorted((DESTINO / 'train' / clase).glob('*.png'))
    for eje, ruta in zip(fila_ejes, rng.choice(rutas, 4, replace=False)):
        eje.imshow(Image.open(ruta), cmap='gray')
        eje.set_xticks([]), eje.set_yticks([])
    fila_ejes[0].set_ylabel(clase, fontsize=12)
fig.suptitle('Ejemplos de entrenamiento por clase (RVL-CDIP)')
fig.tight_layout()
fig.savefig(RESULTADOS / 'muestras_imagenes.png', dpi=120)

# --- Figura 2: estirar vs. padding ---
ejemplo = Image.open(sorted((DESTINO / 'train' / 'formulario').glob('*.png'))[0])
fig, ejes = plt.subplots(1, 3, figsize=(10, 4.5))
for eje, (titulo, img) in zip(ejes, [('Original', ejemplo),
                                     ('Estirar a 224×224', ejemplo.resize((TAMANO, TAMANO))),
                                     ('Padding + 224×224 (elegido)\n(relleno en gris para que se vea)',
                                      ImageOps.pad(ejemplo.convert('RGB'), (TAMANO, TAMANO),
                                                   color=(170, 170, 170)))]):
    eje.imshow(img, cmap='gray')
    eje.set_title(titulo)
    eje.set_xticks([]), eje.set_yticks([])
fig.tight_layout()
fig.savefig(RESULTADOS / 'padding_vs_estirar.png', dpi=120)
print('\nGuardados: datos/imagenes/ · resultados/muestras_imagenes.png · resultados/padding_vs_estirar.png')
