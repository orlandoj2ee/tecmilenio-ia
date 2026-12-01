"""Conversación con los modelos REALES, mostrando la traza del agente."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from orientabot.agente import AgenteOrientaBot

MX = RAIZ / 'datos' / 'imagenes_mx'
foto = lambda clase: sorted((MX / clase).glob('*.png'))[0]      # la primera de esa carpeta
CASOS = [('', None), ('Ocupo info de becas porfa', None), ('', foto('formulario')),
         ('Muchas gracias', None), ('', foto('carta')), ('es para una constancia de estudios', None),
         ('Ya pagué la reinscripción', foto('comprobante')), ('Muchas gracias', None),
         ('Necesito una constancia', foto('otro')), ('quiero hablar con una persona', None),
         ('va mi foto', RAIZ / 'no_existe.png')]
agente = AgenteOrientaBot()
for texto, imagen in CASOS:
    r = agente.atender(texto, imagen)
    print(f'\n👤 {texto!r} {"📎 " + imagen.name if imagen else ""}\n🤖 {r["respuesta"]}')
    print(f'   [{r["capa"]}] plan={r["plan"]} {r["ms"]} ms')
    for p in r['traza']:
        print(f'     {p["fase"]:<11} {p["de"]} → {p["para"]}: {p["datos"]}')
