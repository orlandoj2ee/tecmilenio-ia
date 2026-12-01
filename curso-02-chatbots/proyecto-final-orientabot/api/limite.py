"""Límite de peticiones: que nadie (ni un error en un ciclo) acapare el servidor.

Ventana deslizante: se guardan las HORAS de las últimas peticiones de cada clave.
  Ejemplo con máximo 3 por minuto:  10:00:01, 10:00:20, 10:00:40 → la 4.ª a las 10:00:50 espera 11 s.

¿Por qué no por IP? Detrás de Streamlit y del túnel todos llegan como 127.0.0.1.
Por eso hay dos topes: uno por sesión y uno global (para quien invente muchas sesiones).
"""
import math
import threading
import time
from collections import OrderedDict, deque


class Limite:
    def __init__(self, maximo, segundos=60, claves=1000, reloj=time.monotonic):
        self.maximo, self.segundos, self.claves = maximo, segundos, claves
        self.reloj = reloj                         # en las pruebas se pasa un reloj falso
        self._horas = OrderedDict()                # clave → deque de horas
        self._candado = threading.Lock()           # varios hilos a la vez

    def espera(self, clave=''):
        """0 si puede pasar (y la cuenta); si no, los segundos que debe esperar."""
        with self._candado:
            ahora = self.reloj()
            horas = self._horas.pop(clave, None)
            if horas is None:
                horas = deque()                    # deque: quitar por la izquierda es barato
            self._horas[clave] = horas             # queda al final: la más reciente
            while len(self._horas) > self.claves:
                self._horas.popitem(last=False)    # memoria acotada
            while horas and ahora - horas[0] >= self.segundos:
                horas.popleft()                    # ya salió de la ventana
            if len(horas) >= self.maximo:
                # max(1, …): nunca decir «espera 0 segundos»
                return max(1, math.ceil(horas[0] + self.segundos - ahora))
            horas.append(ahora)
            return 0
