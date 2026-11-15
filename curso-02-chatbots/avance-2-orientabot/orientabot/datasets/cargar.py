"""Lee los CSV de datos/ y los entrega listos para entrenar y evaluar."""
import csv

from orientabot.config import DATOS


def leer_csv(nombre):
    """Una lista de diccionarios: cada diccionario es una fila del CSV."""
    with open(DATOS / nombre, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def cargar_datos():
    """Los 3 conjuntos, cada uno como (textos, etiquetas, extra).

    train      extra = grupo (la frase y su copia sucia comparten grupo)
    test200    extra = ¿la pregunta tiene errores de escritura? (True/False)
    spanglish  extra = None
    """
    train = leer_csv('intenciones_train.csv')
    pool = leer_csv('pool_preguntas.csv')              # las 200 del Avance 1
    spang = leer_csv('test_spanglish.csv')
    return {
        'train': ([f['texto'] for f in train], [f['intencion'] for f in train],
                  [int(f['grupo']) for f in train]),
        'test200': ([f['pregunta'] for f in pool], [f['esperada'] for f in pool],
                    [f['sucia'] == 'True' for f in pool]),
        'spanglish': ([f['texto'] for f in spang], [f['intencion'] for f in spang], None),
    }
