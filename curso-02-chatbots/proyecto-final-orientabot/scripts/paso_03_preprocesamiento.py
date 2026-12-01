"""Instrucción 3 · Muestra las 4 técnicas etapa por etapa (evidencia para el PDF).

Imprime:
  - 6 frases pasando por tokenización → normalización → stopwords → stemming / lematización
  - cuántas palabras distintas quedan en el train después de cada técnica

Correr desde codigo/:  python scripts/paso_03_preprocesamiento.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

from orientabot.datasets.cargar import leer_csv
from orientabot.texto.glosario import leer_spanglish
from orientabot.texto.pipeline import preprocesar
from orientabot.texto.tecnica_01_tokenizacion import tokenizar
from orientabot.texto.tecnica_02_normalizacion import normalizar
from orientabot.texto.tecnica_03_stopwords import quitar_stop
from orientabot.texto.tecnica_04_reduccion import reducir

EJEMPLOS = [
    '¿Dónde checo mi horario? Ocupo verlo porfa!!',
    'Hola, necesito una constancia de estudios',
    'kiero inscribirme al siguiente semestre xfa',
    '¿Cuál es el deadline para pedir beca?',
    'No puedo loguearme a Canvas',
    'Eso es todo, bye',
]

print('=' * 100)
print('LAS 4 TÉCNICAS, ETAPA POR ETAPA')
print('=' * 100)
for texto in EJEMPLOS:
    t1 = tokenizar(texto)
    t2 = normalizar(t1)
    t3 = quitar_stop(t2)
    print(f'\nOriginal       : {texto}')
    print(f'1 Tokenización : {t1}')
    print(f'2 Normalización: {t2}')
    print(f'3 Stopwords    : {t3}')
    print(f'4a Stemming    : {reducir(t3, "stem")}')
    print(f'4b Lematización: {reducir(t3, "lema")}')

# Cuánto encoge el vocabulario en cada etapa.
frases = [f['texto'] for f in leer_csv('intenciones_train.csv')]
print('\n' + '=' * 100)
print(f'TAMAÑO DEL VOCABULARIO ({len(frases)} frases de intenciones_train.csv)')
print('=' * 100)
etapas = [
    ('Solo tokenizar (minúsculas)', dict(normalizar_=False, stop=False, reduccion=None)),
    ('+ normalizar sin glosario', dict(jerga=False, stop=False, reduccion=None)),
    ('+ glosario de jerga', dict(stop=False, reduccion=None)),
    ('+ quitar stopwords', dict(reduccion=None)),
    ('+ stemming', dict()),
]
for nombre, opciones in etapas:
    vocab = {w for f in frases for w in preprocesar(f, **opciones).split()}
    print(f'  {nombre:30} {len(vocab):5} palabras distintas')

jerga, _, train, test = leer_spanglish()
print(f'\nGlosario: {len(jerga)} entradas · spanglish train: {sum(map(len, train.values()))} '
      f'· spanglish test: {sum(map(len, test.values()))}')
