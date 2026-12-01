"""Prende la API junto a la app si nadie la prendió.

¿Para qué? En Streamlit Cloud solo corre UN comando (streamlit run …), así que la app
levanta a Flask como proceso hijo. Siguen siendo dos programas separados que hablan por HTTP.
Si API_URL apunta a otro servidor (p. ej. el túnel), aquí no se prende nada.
"""
import atexit
import os
import subprocess
import sys
import time
from pathlib import Path

import cliente_api

RAIZ = Path(__file__).resolve().parents[1]


def _viva():
    try:
        return cliente_api.salud()['modelos']
    except cliente_api.ErrorAPI:
        return False


def asegurar_api(espera=120):
    """Regresa True si la API está lista."""
    if _viva():
        return True
    if os.environ.get('API_URL'):                        # API remota: no es nuestra
        return False
    # Popen no espera a que termine: el hijo sigue corriendo aparte.
    # MALLOC_…: los bloques de más de 128 KB se devuelven al sistema al liberarse (menos RAM).
    entorno = {'MALLOC_MMAP_THRESHOLD_': '131072', **os.environ}
    proceso = subprocess.Popen([sys.executable, '-m', 'api.servidor'], cwd=RAIZ, env=entorno)
    atexit.register(proceso.terminate)                   # si la app se cierra, la API también
    limite = time.monotonic() + espera
    while time.monotonic() < limite and proceso.poll() is None:   # poll() None = sigue vivo
        if _viva():
            return True
        time.sleep(0.5)
    if proceso.poll() is None:
        proceso.terminate()
    return _viva()
