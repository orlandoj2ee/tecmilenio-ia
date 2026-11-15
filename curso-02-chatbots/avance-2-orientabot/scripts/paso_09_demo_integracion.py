"""Instrucción 9 · Demostración de la integración texto + imagen en UNA sola ejecución.

Una conversación de un estudiante con OrientaBot multimodal. En cada turno se ven
las 3 operaciones que pide la rúbrica:
  1. procesar el TEXTO      → intención (SVM) y su confianza
  2. clasificar la IMAGEN   → tipo de documento (CNN) y su confianza
  3. INTERPRETAR            → la respuesta une las dos cosas

Incluye aciertos y también errores reales del modelo (para el análisis).

Salida: resultados/demo_integracion.txt · resultados/demo_integracion.png
Correr desde codigo/:  python scripts/paso_09_demo_integracion.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import textwrap

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

from orientabot.bot.asistente import OrientaBotMultimodal
from orientabot.config import DATOS, RESULTADOS

MX = DATOS / 'imagenes_mx'
# (lo que escribe el estudiante, imagen que adjunta o None, qué muestra el caso)
CONVERSACION = [
    ('Holi, buenas tardes', None,
     'Solo texto: saludo con jerga'),
    ('Ya pagué la reinscripción, ¿me la validas?', MX / 'comprobante/mx_06_comprobante_ticket_foto.png',
     'Texto + imagen que COINCIDEN (foto de celular de un ticket)'),
    ('pagos', None,
     'Sigue el árbol de inscripción (memoria del Avance 1)'),
    ('Ocupo info de becas porfa, ya llené la solicitud', MX / 'formulario/mx_04_formulario_escaneo.png',
     'Coinciden + cambia al árbol de becas'),
    ('requisitos', None,
     'Llega a la respuesta final del árbol de becas'),
    ('Necesito entregar mi constancia de estudios', MX / 'formulario/mx_05_formulario_inscripcion_escaneo.png',
     'NO coinciden: pide constancia y sube un formulario'),
    ('¿Cómo la pido? Ya tengo esta', MX / 'carta/mx_06_carta_escaneo.png',
     'Corrige el documento y termina el árbol de constancias'),
    ('Les mando el justificante de mi falta', MX / 'manuscrito/mx_06_manuscrito_escaneo.png',
     'Documento escrito a mano (y texto fuera de alcance)'),
    ('Va mi comprobante de la reinscripción', MX / 'comprobante/mx_01_comprobante_escaneo.png',
     'La CNN DUDA (< 50 %): pide otra foto'),
    ('Ya pagué la inscripción, va el ticket', MX / 'comprobante/mx_00_comprobante_ticket_escaneo.png',
     'ERROR real: el ticket se confunde con «otro»'),
    ('Bye, nos vemos', None,
     'Solo texto: despedida en spanglish'),
]

bot = OrientaBotMultimodal()           # UNA conversación, con memoria
lineas, turnos = [], []


def out(texto=''):
    print(texto)
    lineas.append(texto)


out('=' * 92)
out('ORIENTABOT MULTIMODAL · una sola ejecución (texto + imagen)')
out('=' * 92)
for n, (texto, imagen, caso) in enumerate(CONVERSACION, 1):
    r = bot.responder(texto, imagen=imagen)
    out(f'\n── Turno {n} · {caso}')
    out(f'👤 Estudiante: {texto}' + (f'   📎 {imagen.name}' if imagen else ''))
    if r.get('intencion'):
        out(f'   1. Texto  → intención: {r["intencion"]} ({r["confianza"]:.0%})'
            + (f' · nodo del árbol: {r["nodo"]}' if r.get('nodo') else ''))
    if imagen:
        top2 = sorted(r['probas_imagen'].items(), key=lambda kv: -kv[1])[:2]
        out(f'   2. Imagen → documento: {r["documento"]} ({r["confianza_imagen"]:.0%})'
            f' · 2.º lugar: {top2[1][0]} ({top2[1][1]:.0%})')
        out(f'   3. Interpretación → {r["interpretacion"]}')
    out('🤖 OrientaBot: ' + r['respuesta'].replace('\n', '\n               '))
    turnos.append((n, texto, imagen, r))

RESULTADOS.mkdir(exist_ok=True)
(RESULTADOS / 'demo_integracion.txt').write_text('\n'.join(lineas), encoding='utf-8')

# --- Figura: los turnos con imagen, cada uno con su miniatura y la respuesta ---
con_imagen = [t for t in turnos if t[2] is not None]
fig, ejes = plt.subplots(len(con_imagen), 2, figsize=(12, 3.0 * len(con_imagen)),
                         gridspec_kw={'width_ratios': [1, 4]})
for (n, texto, imagen, r), (eje_img, eje_txt) in zip(con_imagen, ejes):
    eje_img.imshow(Image.open(imagen), cmap='gray')
    eje_img.set_xticks([]), eje_img.set_yticks([])
    eje_txt.axis('off')
    cuerpo = (f'Turno {n} · Estudiante: «{texto}»\n'
              f'1. Texto → {r["intencion"]} ({r["confianza"]:.0%})\n'
              f'2. Imagen → {r["documento"]} ({r["confianza_imagen"]:.0%})\n'
              '3. ' + textwrap.fill(r['interpretacion'].replace('**', ''), 95))
    eje_txt.text(0, 0.5, cuerpo, va='center', fontsize=10, family='DejaVu Sans')
fig.suptitle('OrientaBot multimodal · texto + imagen en una sola ejecución', fontsize=13)
fig.tight_layout()
fig.savefig(RESULTADOS / 'demo_integracion.png', dpi=110)
print('\nGuardados: resultados/demo_integracion.txt · resultados/demo_integracion.png')
