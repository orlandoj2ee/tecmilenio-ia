"""Resume los logs de conversaciones en un reporte Markdown para revisar (con Claude).

Lee logs/conversaciones/*.jsonl y escribe logs/revision.md con:
  1. Números generales (conversaciones, turnos, 👍/👎, dudas, errores)
  2. Turnos que conviene revisar: 👎, el modelo dudó, el contexto cambió la intención,
     fallback por duda, imagen dudosa o que no coincide, errores
  3. Cada conversación completa, compacta (una línea por turno)

Correr desde codigo/:  python scripts/revisar_logs.py  [--desde AAAA-MM-DD]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # para encontrar orientabot/

import json
from collections import Counter

from orientabot.bot.registro import CARPETA
from orientabot.config import RAIZ

DUDA = 0.50
desde = sys.argv[sys.argv.index('--desde') + 1] if '--desde' in sys.argv else ''

archivos = sorted(a for a in CARPETA.glob('*.jsonl') if a.name >= desde)
conversaciones = {}
for archivo in archivos:
    eventos = [json.loads(l) for l in archivo.read_text(encoding='utf-8').splitlines() if l.strip()]
    conversaciones[archivo.name] = eventos

turnos = [(n, e) for n, ev in conversaciones.items() for e in ev if e['evento'] == 'turno']
feedback = {(n, e['turno']): e for n, ev in conversaciones.items() for e in ev if e['evento'] == 'feedback'}
errores = [(n, e) for n, ev in conversaciones.items() for e in ev if e['evento'] == 'error']


def fila(n, t):
    """Una línea compacta por turno: entrada → decisiones → respuesta."""
    dt, di = t['decision_texto'], t.get('decision_imagen')
    fb = feedback.get((n, t['turno']))
    partes = [f"T{t['turno']}", f"«{t['usuario']['texto']}»"]
    if t['usuario'].get('imagen'):
        partes.append(f"📎 {t['usuario'].get('imagen_origen') or t['usuario']['imagen']}")
    conf = f"{dt['confianza']:.0%}" if dt.get('confianza') is not None else '—'
    texto = f"SVM={dt['intencion_modelo']} {conf}"
    if dt['intencion_final'] != dt['intencion_modelo']:
        texto += f" → final={dt['intencion_final']}"
    texto += f" · {dt['modo_contexto']}" + (f" · nodo={dt['nodo_arbol']}" if dt.get('nodo_arbol') else '')
    partes.append(texto)
    if di:
        partes.append(f"CNN={di['documento']} {di['confianza']:.0%}")
    partes.append(f"🤖 «{t['respuesta'].replace(chr(10), ' / ')[:160]}»")
    if fb:
        partes.append(('👍' if fb['calificacion'] == 'bien' else '👎')
                      + (f" «{fb['comentario']}»" if fb.get('comentario') else ''))
    return ' | '.join(partes)


def motivos(n, t):
    """Por qué este turno merece revisión (lista vacía = todo normal)."""
    dt, di = t['decision_texto'], t.get('decision_imagen')
    m = []
    fb = feedback.get((n, t['turno']))
    if fb and fb['calificacion'] == 'mal':
        m.append('👎 del usuario')
    if dt.get('confianza') is not None and dt['confianza'] < DUDA and dt['modo_contexto'] != 'seguimiento':
        m.append(f"modelo dudó ({dt['confianza']:.0%}; top3 {dt.get('top3')})")
    if dt['modo_contexto'] == 'duda':
        m.append('fallback por duda')
    if dt['intencion_final'] != dt['intencion_modelo'] and dt['modo_contexto'] in ('seguimiento', 'retoma'):
        m.append(f"contexto cambió {dt['intencion_modelo']} → {dt['intencion_final']}")
    if di and di.get('confianza') is not None and di['confianza'] < DUDA:
        m.append(f"CNN dudó ({di['confianza']:.0%})")
    if di and di.get('interpretacion', '').startswith('⚠️'):
        m.append('documento no coincide con el trámite')
    return m


lineas = ['# Revisión de conversaciones de OrientaBot', '',
          f'Archivos: {len(archivos)} · generado por `scripts/revisar_logs.py`', '']

# --- 1. Números generales ---
calif = Counter(f['calificacion'] for f in feedback.values())
modos = Counter(t['decision_texto']['modo_contexto'] for _, t in turnos)
con_imagen = sum(1 for _, t in turnos if t.get('decision_imagen'))
lineas += ['## 1. Resumen', '',
           '| Métrica | Valor |', '|---|---|',
           f'| Conversaciones | {len(conversaciones)} |',
           f'| Turnos | {len(turnos)} (con imagen: {con_imagen}) |',
           f'| Feedback | 👍 {calif["bien"]} · 👎 {calif["mal"]} · sin calificar {len(turnos) - len(feedback)} |',
           f'| Modo de contexto | ' + ' · '.join(f'{k} {v}' for k, v in modos.most_common()) + ' |',
           f'| Intenciones finales | ' + ' · '.join(
               f'{k} {v}' for k, v in Counter(t['decision_texto']['intencion_final'] for _, t in turnos).most_common()) + ' |',
           f'| Errores | {len(errores)} |', '']

# --- 2. Turnos a revisar ---
lineas += ['## 2. Turnos a revisar', '']
revisar = [(n, t, motivos(n, t)) for n, t in turnos if motivos(n, t)]
if not revisar:
    lineas.append('Ninguno.')
for n, t, m in revisar:
    lineas += [f'- **{n} · T{t["turno"]}** — {"; ".join(m)}', f'  - {fila(n, t)}']
for n, e in errores:
    lineas.append(f'- **{n} · ERROR** en `{e.get("donde")}`: {e.get("mensaje")} (texto: «{e.get("texto", "")}»)')
lineas.append('')

# --- 3. Conversaciones completas ---
lineas += ['## 3. Conversaciones completas', '']
for n, ev in conversaciones.items():
    ts = [e for e in ev if e['evento'] == 'turno']
    if not ts:
        continue
    lineas += [f'### {n}', '']
    lineas += [f'{i}. {fila(n, t)}' for i, t in enumerate(ts, 1)]
    lineas.append('')

salida = RAIZ / 'logs' / 'revision.md'
salida.write_text('\n'.join(lineas), encoding='utf-8')
print(f'{len(conversaciones)} conversaciones · {len(turnos)} turnos · {len(revisar)} a revisar → logs/revision.md')
