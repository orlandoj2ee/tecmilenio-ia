"""Instrucción 4 · Compara BoW, TF-IDF y TF-IDF de caracteres (evidencia para el PDF).

Imprime:
  - tamaño de la matriz con cada representación
  - pesos IDF: qué palabras salen en todos lados
  - la prueba del dedazo: ¿una frase con error se sigue pareciendo a la correcta?

Correr desde codigo/:  python scripts/paso_04_representacion.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

from sklearn.metrics.pairwise import cosine_similarity

from orientabot.datasets.cargar import leer_csv
from orientabot.texto.representacion import crear_vectorizador, preparar

TIPOS = ['bow', 'tfidf', 'tfidf_char']
frases = [f['texto'] for f in leer_csv('intenciones_train.csv')]

# 1) Tamaño de la matriz con cada representación.
print('=' * 80)
print(f'MATRIZ DOCUMENTO-TÉRMINO ({len(frases)} frases de entrenamiento)')
print('=' * 80)
vectorizadores = {}
for tipo in TIPOS:
    vec = crear_vectorizador(tipo)
    X = vec.fit_transform(preparar(frases, tipo))
    vectorizadores[tipo] = vec
    llenas = X.nnz / (X.shape[0] * X.shape[1]) * 100     # nnz = celdas distintas de cero
    print(f'  {tipo:11} {X.shape[0]:5} filas × {X.shape[1]:5} columnas · {llenas:.2f} % de celdas ≠ 0')

# 2) IDF: bajo = sale en muchas frases.
vec = vectorizadores['tfidf']
idf = sorted(zip(vec.idf_, vec.get_feature_names_out()))
print('\n' + '=' * 80)
print('PESO IDF (TF-IDF de palabras): bajo = sale en muchas frases, alto = rara')
print('=' * 80)
print('  Las 10 con menor peso:')
for peso, palabra in idf[:10]:
    print(f'    {peso:5.2f}  {palabra}')
print('  Palabras de trámite:')
for palabra in ['bec', 'constanci', 'horari', 'bibliotec', 'inscrib', 'fech limit']:
    if palabra in vec.vocabulary_:
        print(f'    {vec.idf_[vec.vocabulary_[palabra]]:5.2f}  {palabra}')

# 3) La prueba del dedazo.
print('\n' + '=' * 80)
print('PRUEBA DEL DEDAZO · similitud coseno entre la frase correcta y la escrita con error')
print('=' * 80)
pares = [
    ('¿Cuándo es la inscripción?', '¿cuando es la inscirpcion?'),
    ('Necesito una constancia', 'nesesito una constansia'),
    ('¿Dónde veo mi horario?', 'dnd veo mi horaruo'),
    ('Quiero solicitar una beca', 'kiero solicitar una bwca'),
]
print(f'  {"correcta":30} {"con error":30} {"bow":>5} {"tfidf":>6} {"char":>6}')
for bien, mal in pares:
    sims = []
    for tipo in TIPOS:
        a, b = vectorizadores[tipo].transform(preparar([bien, mal], tipo))
        sims.append(cosine_similarity(a, b)[0, 0])
    print(f'  {bien:30} {mal:30} {sims[0]:5.2f} {sims[1]:6.2f} {sims[2]:6.2f}')
print('\n  1.00 = idénticas para el modelo · 0.00 = no comparten nada')
