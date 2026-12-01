"""Memoria de las conversaciones: sesión → su agente.

HTTP no recuerda nada: cada petición llega sola. Quien llama manda un id de sesión
y aquí se busca su agente. Vive en la RAM: si el servidor se reinicia, se pierde.
(Límite de escalabilidad: obliga a usar UN solo proceso.)
"""
import threading
import time
from collections import OrderedDict


class Sesiones:
    def __init__(self, crear, maximo=200, minutos=30):
        self.crear, self.maximo, self.segundos = crear, maximo, minutos * 60
        self._datos = OrderedDict()            # la más vieja queda al principio
        self._candado = threading.Lock()       # Waitress atiende con varios hilos a la vez

    def obtener(self, id_):
        """Regresa (agente, candado). El candado evita que dos mensajes de la MISMA sesión se mezclen."""
        with self._candado:
            ahora = time.monotonic()
            # Borra las vencidas. list(...) hace copia: no se borra mientras se recorre.
            for k in [k for k, v in self._datos.items() if ahora - v[2] > self.segundos]:
                del self._datos[k]
            agente, candado, _ = self._datos.pop(id_, None) or (self.crear(), threading.Lock(), 0)
            self._datos[id_] = (agente, candado, ahora)     # se vuelve a meter: queda al final
            while len(self._datos) > self.maximo:
                self._datos.popitem(last=False)             # saca la menos usada
            return agente, candado

    def borrar(self, id_):
        with self._candado:
            return self._datos.pop(id_, None) is not None

    def __len__(self):
        return len(self._datos)
