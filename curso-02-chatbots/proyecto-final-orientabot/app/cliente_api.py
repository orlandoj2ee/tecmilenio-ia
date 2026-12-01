"""Cliente de la API: lo ÚNICO que la app sabe de los modelos.

Streamlit no importa torch ni sklearn: manda una petición HTTP y recibe JSON.
Cualquier problema se convierte en ErrorAPI, con un mensaje que el usuario entiende.
"""
import os

import requests

URL = os.environ.get('API_URL', '').rstrip('/') or f"http://127.0.0.1:{os.environ.get('PUERTO_API', 5000)}"
TIEMPO = (3, 30)                     # segundos: (para conectar, para contestar)


class ErrorAPI(Exception):
    """str(error) ya es el mensaje para el usuario."""


def _pedir(metodo, ruta, **datos):
    try:
        r = requests.request(metodo, URL + ruta, timeout=TIEMPO, **datos)
        cuerpo = r.json()
    except requests.ConnectTimeout as e:
        raise ErrorAPI('El servicio no responde. Intenta de nuevo en un momento.') from e
    except requests.Timeout as e:
        raise ErrorAPI('El servicio tardó demasiado. Intenta de nuevo.') from e
    except requests.ConnectionError as e:
        raise ErrorAPI('No hay conexión con el servicio. Intenta de nuevo en un momento.') from e
    except ValueError as e:                              # contestó algo que no es JSON
        raise ErrorAPI('El servicio contestó algo inesperado.') from e
    if not isinstance(cuerpo, dict) or not cuerpo.get('ok'):
        error = cuerpo.get('error', {}) if isinstance(cuerpo, dict) else {}
        raise ErrorAPI(error.get('mensaje', 'El servicio no pudo completar la petición.'))
    return cuerpo


def salud():
    return _pedir('GET', '/health')


def preguntar(sesion, texto, archivo=None):
    """archivo: (nombre, bytes) o None."""
    return _pedir('POST', '/agente', data={'sesion': sesion, 'texto': texto},
                  files={'imagen': archivo} if archivo else None)


def calificar(peticion, valor):
    """valor: 'bien' o 'mal'. Anónimo: no se manda el texto ni la sesión."""
    return _pedir('POST', '/feedback', json={'peticion': peticion, 'valor': valor})


def metricas():
    return _pedir('GET', '/metricas')


def olvidar(sesion):
    return _pedir('DELETE', f'/agente/{sesion}')
