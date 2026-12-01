"""Ciclo de entrenamiento y de predicción de la CNN.

Una época = ver todas las imágenes de train una vez.
En cada lote:  predecir → medir el error (pérdida) → calcular gradientes → ajustar pesos.
"""
import time

import numpy as np
import torch
import torch.nn as nn

from orientabot.vision.modelos import congelar


def _modo_entrenamiento(red, entrenables):
    """train() solo en lo que aprende; lo congelado queda en eval().

    Importa por BatchNorm: en train() actualiza sus promedios internos, y en las
    capas congeladas queremos los de ImageNet tal cual.
    """
    red.eval()
    for modulo in entrenables:
        modulo.train()


def predecir(red, cargador):
    """Regresa (probabilidades [n × 5], etiquetas reales [n])."""
    red.eval()
    probas, reales = [], []
    with torch.no_grad():                                 # sin gradientes: más rápido
        for x, y in cargador:
            probas.append(torch.softmax(red(x), dim=1).numpy())
            reales.append(y.numpy())
    return np.concatenate(probas), np.concatenate(reales)


def entrenar(red, cargadores, modo, epocas, lr, nombre=''):
    """Entrena y regresa el historial por época (pérdida y exactitud en train y val).

    Se queda con los pesos de la MEJOR época en validación (no necesariamente la última).
    """
    entrenables = congelar(red, modo)
    # AdamW: ajusta el paso de cada peso por separado. Los bloques preentrenados
    # se mueven 10 veces más despacio que la cabeza nueva, para no «olvidar» ImageNet.
    grupos = [{'params': entrenables[0].parameters(), 'lr': lr}]
    if len(entrenables) > 1:
        grupos.append({'params': [p for m in entrenables[1:] for p in m.parameters()],
                       'lr': lr / 10})
    optimizador = torch.optim.AdamW(grupos, weight_decay=1e-4)
    perdida_fn = nn.CrossEntropyLoss()

    historial, mejor_val, mejores_pesos = [], -1, None
    for epoca in range(1, epocas + 1):
        inicio = time.time()
        _modo_entrenamiento(red, entrenables)
        perdida_total, aciertos, n = 0.0, 0, 0
        for x, y in cargadores['train']:
            optimizador.zero_grad()                       # borra los gradientes del lote anterior
            salida = red(x)                               # 1. predecir
            perdida = perdida_fn(salida, y)               # 2. medir el error
            perdida.backward()                            # 3. gradientes (retropropagación)
            optimizador.step()                            # 4. ajustar pesos
            perdida_total += perdida.item() * len(y)
            aciertos += (salida.argmax(1) == y).sum().item()
            n += len(y)

        probas_val, y_val = predecir(red, cargadores['val'])
        exac_val = (probas_val.argmax(1) == y_val).mean()
        historial.append({'modelo': nombre, 'epoca': epoca, 'perdida_train': perdida_total / n,
                          'exac_train': aciertos / n, 'exac_val': exac_val,
                          'segundos': time.time() - inicio})
        print(f'  [{nombre}] época {epoca}/{epocas} · pérdida {perdida_total / n:.3f} · '
              f'train {aciertos / n:.1%} · val {exac_val:.1%} · {time.time() - inicio:.0f} s',
              flush=True)
        if exac_val > mejor_val:
            mejor_val = exac_val
            mejores_pesos = {k: v.clone() for k, v in red.state_dict().items()}

    red.load_state_dict(mejores_pesos)
    return historial, mejor_val
