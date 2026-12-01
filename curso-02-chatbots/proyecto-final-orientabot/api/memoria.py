"""Cuánta RAM usamos, leída de lo que Linux ya calcula (no hace falta instalar nada).

  proceso()     → la de ESTE programa: ahora y su pico (lo más alto que llegó)
  contenedor()  → la de TODO el contenedor y su límite, si hay uno (en la nube sí)

En otro sistema (Windows, Mac) regresa None: el monitoreo sigue funcionando sin esto.
"""
from pathlib import Path

MB = 1024 * 1024


def proceso():
    """VmRSS = memoria que ocupa ahora · VmHWM = su pico. Linux las da en kB."""
    try:
        campos = dict(linea.split(':', 1) for linea in Path('/proc/self/status').read_text().splitlines())
        return {'mb': int(campos['VmRSS'].split()[0]) // 1024,
                'pico_mb': int(campos['VmHWM'].split()[0]) // 1024}
    except (OSError, KeyError, ValueError):
        return None


def _leer(*rutas):
    """El primer archivo que exista, como número. None si ninguno."""
    for ruta in rutas:
        try:
            return int(Path(ruta).read_text().split()[0])
        except (OSError, ValueError, IndexError):     # no existe, o dice «max» (sin límite)
            continue
    return None


def contenedor(base='/sys/fs/cgroup'):
    """cgroup: la «caja» que el sistema le pone al contenedor. v2 y v1 usan nombres distintos.

    Solo se reporta si hay un límite real: en tu PC no lo hay y el número sería de toda tu sesión.
    """
    limite = _leer(f'{base}/memory.max', f'{base}/memory/memory.limit_in_bytes')
    if not limite or limite > 2 ** 40:                # sin límite, o «infinito» (v1 usa un número enorme)
        return None
    actual = _leer(f'{base}/memory.current', f'{base}/memory/memory.usage_in_bytes')
    pico = _leer(f'{base}/memory.peak', f'{base}/memory/memory.max_usage_in_bytes')
    return {'mb': actual and actual // MB, 'pico_mb': pico and pico // MB, 'limite_mb': limite // MB}
