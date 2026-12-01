"""Registro (log) de conversaciones: cada turno con las DECISIONES del bot, y el feedback.

Formato: JSON Lines (un objeto JSON por línea), un archivo por conversación:
    logs/conversaciones/2026-11-15_2213_a1b2c3.jsonl

Por qué JSON Lines:
- Se puede leer línea por línea (también a medio escribir, si la app se cierra).
- Claude (o pandas) lo lee directo; cada línea dice qué pasó y por qué.
- El significado de cada campo está en logs/README.md.

Tipos de evento (campo "evento"):
  inicio    → empieza una conversación (versiones de los modelos)
  turno     → el estudiante escribe/adjunta y el bot responde (con todas las decisiones)
  feedback  → 👍/👎 y comentario del usuario sobre un turno
  reset     → el usuario reinicia la conversación
  error     → algo falló (con el mensaje)
"""
import hashlib
import json
import uuid
from datetime import datetime
from io import BytesIO

from orientabot.config import MODELOS, RAIZ

CARPETA = RAIZ / 'logs' / 'conversaciones'
IMAGENES = RAIZ / 'logs' / 'imagenes'
MINIATURA = 128                   # lado mayor de la copia guardada, en píxeles


def _ahora():
    return datetime.now().isoformat(timespec='seconds')


def _versiones():
    """Qué modelos respondieron: si se reentrenan, el log dice con cuál fue cada respuesta."""
    archivos = ['modelo_intenciones.joblib', 'cnn_mejor.json']
    return {a: datetime.fromtimestamp((MODELOS / a).stat().st_mtime).isoformat(timespec='seconds')
            for a in archivos if (MODELOS / a).exists()}


class Registro:
    """Un archivo .jsonl por conversación. Se crea al primer evento."""

    def __init__(self, origen='app'):
        self.id = uuid.uuid4().hex[:6]
        self.archivo = CARPETA / f'{datetime.now():%Y-%m-%d_%H%M}_{self.id}.jsonl'
        self.turno = 0
        self._escribir({'evento': 'inicio', 'origen': origen, 'modelos': _versiones()})

    def _escribir(self, datos):
        CARPETA.mkdir(parents=True, exist_ok=True)
        datos = {'hora': _ahora(), 'conversacion': self.id, **datos}
        with open(self.archivo, 'a', encoding='utf-8') as f:
            # ensure_ascii=False: los acentos se guardan legibles («inscripción», no «\\u00f3»)
            f.write(json.dumps(datos, ensure_ascii=False, default=str) + '\n')

    @staticmethod
    def guardar_imagen(imagen, nombre=None):
        """Guarda una MINIATURA de la imagen (128 px, ilegible) para revisar qué tipo de documento era.

        Privacidad: los estudiantes suben documentos con datos personales (actas, pasaportes).
        No guardamos la imagen completa: solo lo necesario para ver el formato del documento.
        """
        IMAGENES.mkdir(parents=True, exist_ok=True)
        miniatura = imagen.convert('L')
        miniatura.thumbnail((MINIATURA, MINIATURA))
        buffer = BytesIO()
        miniatura.save(buffer, 'PNG')
        huella = hashlib.sha1(buffer.getvalue()).hexdigest()[:10]   # mismo archivo → mismo nombre
        ruta = IMAGENES / f'{huella}.png'
        if not ruta.exists():
            ruta.write_bytes(buffer.getvalue())
        return str(ruta.relative_to(RAIZ))

    def registrar_turno(self, texto, respuesta, estado_antes, estado_despues,
                        imagen=None, imagen_origen=None, segundos=None):
        """Un turno completo: lo que entró, cada decisión y lo que salió."""
        self.turno += 1
        r = respuesta
        datos = {
            'evento': 'turno',
            'turno': self.turno,
            'usuario': {'texto': texto,
                        'imagen': self.guardar_imagen(imagen) if imagen is not None else None,
                        'imagen_origen': imagen_origen},
            'decision_texto': {
                'intencion_modelo': r.get('intencion_modelo'),   # lo que dijo el SVM
                'confianza': round(r['confianza'], 3) if r.get('confianza') is not None else None,
                'top3': r.get('top3'),
                'modo_contexto': r.get('modo'),                  # nuevo · seguimiento · retoma · duda
                'intencion_final': r.get('intencion'),           # la que usó el bot
                'nodo_arbol': r.get('nodo'),
            },
            'decision_imagen': None if imagen is None else {
                'documento': r.get('documento'),
                'confianza': round(r['confianza_imagen'], 3) if r.get('confianza_imagen') else None,
                'probabilidades': r.get('probas_imagen'),
                'interpretacion': r.get('interpretacion'),
            },
            'contexto_antes': estado_antes,
            'contexto_despues': estado_despues,
            'respuesta': r.get('respuesta'),
            'segundos': round(segundos, 2) if segundos is not None else None,
        }
        self._escribir(datos)
        return self.turno

    def registrar_feedback(self, turno, calificacion, comentario=''):
        """calificacion: 'bien' o 'mal' (👍/👎)."""
        self._escribir({'evento': 'feedback', 'turno': turno, 'calificacion': calificacion,
                        'comentario': comentario})

    def registrar(self, evento, **datos):
        self._escribir({'evento': evento, **datos})


def estado_del_bot(bot):
    """Foto de la memoria del bot: qué árbol, qué rama, qué contexto y qué ramas recuerda."""
    return {'tema': getattr(bot, 'tema', None), 'nodo': getattr(bot, 'nodo', None),
            'pendiente': getattr(bot, 'pendiente', None),
            'contexto': getattr(bot, 'contexto', None), 'ramas': dict(getattr(bot, 'ramas', {}))}
