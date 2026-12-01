"""Carga las imágenes de datos/imagenes/{train,val,test}/{clase}/ para PyTorch.

DocumentosEnMemoria abre cada PNG UNA vez, le aplica base() (padding + 224 × 224)
y lo guarda en memoria. Cada época solo aplica el aumento: mucho más rápido en CPU.
2,000 imágenes × 224 × 224 × 3 bytes ≈ 300 MB.
"""
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

from orientabot.config import DATOS
from orientabot.vision.clases import CLASES
from orientabot.vision.transformaciones import base, transformacion

CARPETA = DATOS / 'imagenes'


class DocumentosEnMemoria(Dataset):
    """Dataset de PyTorch: dame el índice i → (imagen como tensor, número de clase)."""

    def __init__(self, carpeta, entrenamiento=False):
        self.rutas, self.etiquetas = [], []
        for indice, clase in enumerate(CLASES):
            for ruta in sorted((Path(carpeta) / clase).glob('*.png')):
                self.rutas.append(ruta)
                self.etiquetas.append(indice)
        # La parte cara (abrir + achicar) se hace aquí, una sola vez.
        self.imagenes = [base(Image.open(r)) for r in self.rutas]
        self.transform = transformacion(entrenamiento, incluir_base=False)

    def __len__(self):
        return len(self.imagenes)

    def __getitem__(self, i):
        return self.transform(self.imagenes[i]), self.etiquetas[i]


def cargadores(tam_lote=32):
    """DataLoaders de train (revuelto, con aumento), val y test (en orden, sin aumento)."""
    partes = {'train': True, 'val': False, 'test': False}
    datasets = {p: DocumentosEnMemoria(CARPETA / p, entrenamiento=e) for p, e in partes.items()}
    # Generador con semilla: el orden revuelto es el mismo en cada corrida.
    gen = torch.Generator().manual_seed(42)
    return {p: DataLoader(d, batch_size=tam_lote, shuffle=(p == 'train'), generator=gen,
                          num_workers=0)
            for p, d in datasets.items()}
