"""Agente HÍBRIDO de OrientaBot: el coordinador del chatbot y del clasificador visual.

  PERCIBIR → ¿regla reactiva? ── sí ──────────────────────────────→ RESPONDER
                   └─ no → PLANEAR → EJECUTAR → REFLEXIONAR ──────→ RESPONDER

En términos del Tema 11:  acción = π(observación, memoria, meta)
  observación → el texto y la imagen de este mensaje
  memoria     → el último trámite y el último documento de la conversación
  meta        → que el estudiante sepa qué sigue en su trámite

Ejemplo de memoria: manda solo la foto («¿para qué trámite es?») y DESPUÉS escribe
«es para la beca». El agente recuerda el documento y los relaciona.
"""
import time

from orientabot.agente.herramientas import Herramientas
from orientabot.agente.reactiva import reaccionar
from orientabot.bot.asistente import (DOCUMENTO_ESPERADO, SOLO_ENVIO, UMBRAL_IMAGEN,
                                      documento_declarado)
from orientabot.bot.gestor_avance1 import normalizar

TURNOS_VIGENTE = 3       # un documento sin relacionar se «olvida» después de 3 mensajes
AVISO_FALLA = {
    'chatbot': 'Por ahora no puedo leer tu mensaje. Intenta de nuevo en un momento.',
    'vision': 'No pude analizar la imagen. Intenta con otra foto (PNG o JPG).',
    'interpretar': 'No pude relacionar el documento con tu trámite.',
}


class AgenteOrientaBot:
    """Un agente por conversación: agente.atender(texto, imagen) → diccionario."""

    def __init__(self, herramientas=None):
        # «herramientas or …»: en las pruebas se pasan herramientas falsas.
        self.h = herramientas or Herramientas()
        self.turno = 0
        self.tramite = None          # memoria: último trámite con documento esperado
        self.pendiente = None        # memoria: documento visto que aún no se relaciona

    # ================================================================
    # El ciclo completo
    # ================================================================
    def atender(self, texto='', imagen=None):
        self.turno += 1
        self.traza, self.fallas = [], []             # se llenan en este turno
        inicio = time.perf_counter()
        texto = texto or ''                          # None → ''

        regla = reaccionar(texto, imagen)            # capa 1
        if regla:
            self._anotar('reactiva', 'usuario', 'agente', {'regla': regla['regla']})
            r, plan, capa = {'respuesta': regla['respuesta']}, [], 'reactiva'
        else:                                        # capa 2
            capa, plan = 'deliberativa', self._planear(texto, imagen)
            self._anotar('planear', 'agente', 'agente', {'plan': plan})
            r = self._ejecutar(plan, texto, imagen)
            self._reflexionar(r, texto, imagen)
        return {**r, 'capa': capa, 'plan': plan, 'traza': self.traza, 'fallas': self.fallas,
                'ms': round((time.perf_counter() - inicio) * 1000, 1)}

    # ================================================================
    # Planear: qué herramientas hacen falta, y en qué orden
    # ================================================================
    def _planear(self, texto, imagen):
        plan = []
        if texto.strip():
            plan.append('chatbot')
        if imagen is not None:
            plan += ['vision', 'interpretar']
        return plan

    # ================================================================
    # Ejecutar: llamar las herramientas y juntar sus resultados
    # ================================================================
    def _ejecutar(self, plan, texto, imagen):
        r = {'respuesta': '', 'intencion': None, 'confianza': None}
        if 'chatbot' in plan:
            r.update(self._usar('chatbot', {'texto': texto}, texto) or {})
        if 'vision' in plan:
            r.update(self._usar('vision', {'imagen': True}, imagen) or {})
        r['documento_declarado'] = documento_declarado(texto) if texto.strip() else None
        if 'interpretar' in plan and r.get('documento'):      # sin documento no hay qué interpretar
            # Si este mensaje no trae un trámite, se usa el de la memoria.
            tramite = r['intencion'] if r['intencion'] in DOCUMENTO_ESPERADO else self.tramite
            r['tramite_usado'] = tramite
            r.update(self._interpretar(tramite, r['documento'], r['confianza_imagen'],
                                       r['documento_declarado']))
        return r

    def _interpretar(self, tramite, documento, confianza, declarado):
        entrada = {'tramite': tramite, 'documento': documento, 'declarado': declarado}
        return self._usar('interpretar', entrada, tramite, documento, confianza, declarado) or {}

    def _usar(self, nombre, entrada, *args):
        """Llama una herramienta y lo anota. Si falla, el agente sigue con lo demás."""
        self._anotar('ejecutar', 'agente', nombre, entrada)
        inicio = time.perf_counter()
        try:
            salida = getattr(self.h, nombre)(*args)      # getattr: self.h.chatbot, self.h.vision…
        except Exception as error:
            self.fallas.append(nombre)
            self._anotar('ejecutar', nombre, 'agente', {'error': type(error).__name__}, inicio)
            return None
        # A la traza van los datos cortos; el texto completo ya viene en la respuesta.
        corto = {k: v for k, v in salida.items()
                 if k in ('intencion', 'intencion_modelo', 'confianza', 'modo', 'nodo', 'documento', 'confianza_imagen')}
        self._anotar('ejecutar', nombre, 'agente', corto or {'ok': True}, inicio)
        return salida

    # ================================================================
    # Reflexionar: revisar el resultado, arreglarlo y actualizar la memoria
    # ================================================================
    def _reflexionar(self, r, texto, imagen):
        notas = []
        interpretacion = r.get('interpretacion')
        limpio = normalizar(texto).lstrip('¿')

        # 1. Unir. Si el texto solo acompaña a la foto, se contesta solo sobre la foto.
        if interpretacion:
            solo_imagen = (not texto.strip() or SOLO_ENVIO.match(limpio)
                           or r.get('modo') == 'duda' or r['documento_declarado'])
            r['respuesta'] = (interpretacion if solo_imagen or not r['respuesta']
                              else r['respuesta'] + '\n\n' + interpretacion)
            notas.append('solo_imagen' if solo_imagen else 'texto_e_imagen')

        # 2. ¿Hay un documento anterior esperando trámite? Relacionarlo ahora.
        p = self.pendiente
        if p and self.turno - p['turno'] > TURNOS_VIGENTE:
            p = self.pendiente = None
            notas.append('documento_olvidado')
        if p and imagen is None and r['intencion'] in DOCUMENTO_ESPERADO:
            extra = self._interpretar(r['intencion'], p['documento'], p['confianza'], None)
            if extra:
                r['respuesta'] = (r['respuesta'] + '\n\nSobre el documento que me enviaste: '
                                  + extra['interpretacion']).strip()
                notas.append('documento_de_memoria')
            self.pendiente = None

        # 3. Foto clara pero sin trámite conocido: preguntar y recordarla.
        if interpretacion and not r.get('tramite_usado'):
            if r['confianza_imagen'] >= UMBRAL_IMAGEN and r['documento'] not in ('otro', 'manuscrito'):
                self.pendiente = {'documento': r['documento'], 'confianza': r['confianza_imagen'],
                                  'turno': self.turno}
                r['respuesta'] += '\n\n¿Para qué trámite es: inscripción, becas, constancias o Control Escolar?'
                notas.append('pregunta_tramite')
        elif interpretacion:
            self.pendiente = None                    # ya se relacionó

        # 4. Avisar con claridad si algo falló, sin perder lo que sí salió bien.
        for nombre in self.fallas:
            r['respuesta'] = (r['respuesta'] + '\n\n⚠️ ' + AVISO_FALLA[nombre]).strip()
            notas.append(f'falla_{nombre}')

        # 5. Memoria para el siguiente mensaje.
        if r['intencion'] in DOCUMENTO_ESPERADO:
            self.tramite = r['intencion']
        elif r['intencion'] in ('agradecimiento', 'despedida'):
            self.tramite = self.pendiente = None
        self._anotar('reflexionar', 'agente', 'usuario',
                     {'notas': notas, 'memoria_tramite': self.tramite,
                      'memoria_documento': (self.pendiente or {}).get('documento')})

    # ================================================================
    def _anotar(self, fase, de, para, datos, inicio=None):
        """La traza: quién le mandó qué a quién. Sirve para explicar, depurar y documentar."""
        paso = {'fase': fase, 'de': de, 'para': para, 'datos': datos}
        if inicio is not None:
            paso['ms'] = round((time.perf_counter() - inicio) * 1000, 1)
        self.traza.append(paso)
