"""Monitoreo básico y ANÓNIMO: solo cuenta, nunca guarda textos, imágenes ni sesiones.

  ¿Qué vigila?   servicio → peticiones, errores, latencia (p50, p95)
                 modelos  → intenciones, confianza media, dudas, documentos
                 usuarios → 👍 / 👎 por intención
  memoria  → RAM de la API y del contenedor (ver memoria.py)
Vive en la RAM: si el servidor se reinicia, los contadores vuelven a cero.
"""
import threading
import time
from collections import Counter, OrderedDict, deque

from api import memoria

VENTANA = 500            # latencias que se recuerdan por ruta (memoria acotada)
VOTABLES = 500           # respuestas recientes que todavía se pueden calificar


def percentil(valores, p):
    """p50 = la mitad tardó esto o menos. p95 = 95 de cada 100 tardaron esto o menos."""
    orden = sorted(valores)
    return round(orden[max(0, -(-len(orden) * p // 100) - 1)], 1)     # -(-a // b): división hacia arriba


class Monitoreo:
    def __init__(self):
        self._candado = threading.Lock()
        self.inicio = time.time()
        self.rutas, self.errores = {}, Counter()
        self.intenciones, self.documentos, self.capas = Counter(), Counter(), Counter()
        self.dudas = 0
        # Suma y cuántas: con eso sale la media sin guardar cada valor.
        self.conf_texto, self.conf_imagen = [0.0, 0], [0.0, 0]
        self.votos = {}                        # intención → Counter(bien, mal)
        self._votables = OrderedDict()         # id de petición → intención (un voto por respuesta)

    def peticion(self, ruta, http, ms, error=None):
        with self._candado:
            r = self.rutas.setdefault(ruta, {'total': 0, 'fallidas': 0, 'ms': deque(maxlen=VENTANA)})
            r['total'] += 1
            if http < 400:
                r['ms'].append(ms)             # un rechazo rápido no debe «mejorar» la latencia
            else:
                r['fallidas'] += 1
            if error:
                self.errores[error] += 1

    def inferencia(self, r, id_=None):
        """r: lo que contestó el agente (o una herramienta). id_: si se puede calificar."""
        with self._candado:
            if r.get('capa'):
                self.capas[r['capa']] += 1
            if r.get('intencion'):
                self.intenciones[r['intencion']] += 1
            if r.get('documento'):
                self.documentos[r['documento']] += 1
            self.dudas += r.get('modo') == 'duda'          # True cuenta como 1
            for suma, campo in [(self.conf_texto, 'confianza'), (self.conf_imagen, 'confianza_imagen')]:
                if r.get(campo) is not None:
                    suma[0] += float(r[campo])
                    suma[1] += 1
            if id_:
                clave = r.get('intencion') or ('imagen' if r.get('documento') else 'regla')
                self._votables[id_] = clave
                while len(self._votables) > VOTABLES:
                    self._votables.popitem(last=False)

    def votar(self, id_, valor):
        """True si contó. False si no existe o ya se calificó (pop la saca: solo un voto)."""
        with self._candado:
            clave = self._votables.pop(id_, None)
            if clave is None:
                return False
            self.votos.setdefault(clave, Counter())[valor] += 1
            return True

    def resumen(self):
        def media(s):
            return round(s[0] / s[1], 3) if s[1] else None
        with self._candado:
            return {
                'segundos_activo': round(time.time() - self.inicio),
                'peticiones': sum(r['total'] for r in self.rutas.values()),
                'fallidas': sum(r['fallidas'] for r in self.rutas.values()),
                'rutas': {k: {'total': r['total'], 'fallidas': r['fallidas'],
                              'p50_ms': percentil(r['ms'], 50) if r['ms'] else None,
                              'p95_ms': percentil(r['ms'], 95) if r['ms'] else None}
                          for k, r in self.rutas.items()},
                'errores': dict(self.errores),
                'capas': dict(self.capas),
                'intenciones': dict(self.intenciones), 'documentos': dict(self.documentos),
                'dudas': self.dudas,
                'confianza_texto': media(self.conf_texto), 'confianza_imagen': media(self.conf_imagen),
                'bien': sum(v['bien'] for v in self.votos.values()),
                'mal': sum(v['mal'] for v in self.votos.values()),
                'votos': {k: dict(v) for k, v in self.votos.items()},
                'memoria_api': memoria.proceso(),             # Flask + modelos
                'memoria_contenedor': memoria.contenedor(),   # todo junto, con su límite
            }
