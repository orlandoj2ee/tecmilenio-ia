"""Capa de CONTEXTO: que el bot siga el hilo de la conversación.

Problema (visto en la app): el gestor del Avance 1 solo recuerda MIENTRAS está dentro
de un árbol. Al dar la respuesta final, o en temas sin árbol, cada mensaje se trata
como si fuera el primero:
    «quiero inscribirme» → «nuevo ingreso» → «documentos» → «¿y las fechas?» → biblioteca ✗

4 reglas:
  1. SEGUIMIENTO   mensaje corto que empieza con «y…», o el modelo duda (< 50 %)
                   → se interpreta dentro del ÚLTIMO tema y rama.
  2. RAMAS         se recuerda la última rama de cada árbol aunque cambies de tema
                   → «regresando a la beca» retoma «renovación».
  3. TEMAS SIMPLES horarios, Control Escolar… también quedan como contexto.
  4. DECIRLO       la respuesta avisa en qué contexto contestó.

No se toca el gestor del Avance 1: esta clase lo envuelve.
"""
import re

from orientabot.bot.dedazos import corregir
from orientabot.bot.gestor_avance1 import ARBOL, HOJAS, normalizar

# hoja o nodo → su nodo padre (para seguir preguntando «al lado» de la última respuesta)
PADRE = {destino: nodo for nodo, datos in ARBOL.items() for _, destino in datos['opciones']}
NOMBRE_TEMA = {'inscripcion': 'tu inscripción', 'becas': 'tu beca', 'constancias': 'tu constancia',
               'biblioteca': 'la biblioteca', 'horarios': 'tu horario',
               'control_escolar': 'Control Escolar', 'ayuda': 'los temas disponibles'}
# Mensajes que suenan a continuación: «¿y las fechas?», «entonces…», «también…»
INICIO_SEGUIMIENTO = re.compile(r'^(y|e|entonces|tambien|y si|y que|ok y|oye y|pero)\b')
CONFIANZA_MINIMA = 0.50       # menos que esto, el bot duda → mejor usar el contexto
RESPUESTA_DUDA = ('No estoy seguro de haber entendido. ¿Tu duda es sobre inscripciones, horarios, '
                  'becas, constancias, Control Escolar o biblioteca?')
NO_SON_SEGUIMIENTO = {'saludo', 'agradecimiento', 'despedida'}

# Segundo mensaje por tema: para cuando el estudiante sigue preguntando y el árbol no
# tiene una rama exacta. Remite al área responsable sin inventar datos.
SEGUIMIENTO_TEMA = {
    'horarios': 'Si tu horario no aparece, está mal o tiene empalmes, repórtalo a Control Escolar '
                'con tu matrícula: ellos corrigen grupos y horarios.',
    'inscripcion': 'Montos, fechas y requisitos exactos vienen en la convocatoria vigente. '
                   'Si tu caso es especial, Control Escolar te da seguimiento.',
    'becas': 'Para tu caso específico, el área de Becas revisa tu expediente. Lleva tu matrícula '
             'y tu historial de calificaciones.',
    'constancias': 'El costo y el tiempo de entrega te los confirma Control Escolar al hacer la solicitud.',
    'control_escolar': 'Puedes escribirles por correo o ir a ventanilla con tu matrícula e identificación.',
    'biblioteca': 'Para otros casos (multas, apartados, libros digitales) pregunta en el mostrador '
                  'de préstamo o revisa el catálogo en línea.',
    'ayuda': 'Puedo orientarte sobre inscripciones, horarios, becas, constancias, Control Escolar y '
             'biblioteca. También puedes adjuntar la foto de un documento.',
}


# Sinónimos de cada rama: formas de contestar que las reglas del Avance 1 no tenían.
# Salieron de los logs: «La que tengo» (= renovar) hizo que el bot se despidiera.
# Texto ya normalizado (minúsculas, sin acentos). El orden importa: «ya no tengo» antes que «tengo».
SINONIMOS = {
    'inscripcion': [(r'\b(voy a entrar|todavia no estudio|vengo de (la )?prepa|soy nuev[oa])\b', 'nuevo_ingreso'),
                    (r'\b(ya soy alumn\w*|ya estoy inscrit\w*|continuar|seguir estudiando)\b', 'reinscripcion')],
    'nuevo_ingreso': [(r'\b(que (necesito|piden|llevo|entrego))\b', 'ni_documentos'),
                      (r'\b(hasta cuando|que dia|abre\w*|cierra\w*)\b', 'ni_fechas')],
    'reinscripcion': [(r'\b(pague|deposit\w*|colegiatura|referencia)\b', 're_pagos'),
                      (r'\b(clases|horario|asignatura\w*)\b', 're_materias')],
    'becas': [(r'\b(ya no (la )?tengo|me la (quitaron|retiraron)|la perdi)\b', 'be_perdida'),
              (r'\b(la que tengo|ya (la )?tengo|mi beca|tengo beca|seguir con|actual)\b', 'becas_renovar'),
              (r'\b(no tengo|primera vez|una nueva|aplico)\b', 'becas_solicitar')],
    'becas_renovar': [(r'\b(que (necesito|piden|entrego))\b', 'be_ren_documentos'),
                      (r'\b(nota\w*|baje|minimo)\b', 'be_ren_promedio')],
    'becas_solicitar': [(r'\b(que (necesito|piden)|como aplico)\b', 'be_requisitos'),
                        (r'\b(hasta cuando|abre\w*|cierra\w*)\b', 'be_fechas')],
    'constancias': [(r'\b(notas|boleta|materias)\b', 'const_calificaciones'),
                    (r'\b(sencilla|que estudio|alumno regular|visa)\b', 'const_estudios')],
    'const_calificaciones': [(r'\b(cuanto|vale|sale|demora)\b', 'co_cal_costo'),
                             (r'\b(que hago|proceso|pasos|en linea|portal)\b', 'co_cal_tramite')],
    'const_estudios': [(r'\b(cuanto|vale|sale|demora)\b', 'co_est_costo'),
                       (r'\b(que hago|proceso|pasos|en linea|portal)\b', 'co_est_tramite')],
    'biblioteca': [(r'\b(se me perdio|extravi\w*|no lo encuentro)\b', 'bi_perdida'),
                   (r'\b(mas dias|alargar)\b', 'bi_renovacion'),
                   (r'\b(llevarme|apartar)\b', 'bi_prestamo')],
}


class ConContexto:
    """Mezcla (mixin) que agrega memoria de conversación a un OrientaBot.

    Se usa así: class OrientaBotX(ConContexto, OrientaBotML). La clase que va DESPUÉS
    aporta _detectar(), _bajar(), _salida() y responder() (el gestor del Avance 1).
    """

    def __init__(self):
        super().__init__()
        self.contexto = None      # {'tema': 'inscripcion', 'nodo': 'nuevo_ingreso'} o {'tema': 'horarios'}
        self.ramas = {}           # tema → último nodo visitado de su árbol

    # ----------------------------------------------------------------
    def _bajar(self, limpio):
        """Baja con el texto tal cual y, donde se atore, con los DEDAZOS corregidos."""
        hoja = self._bajar_exacto(limpio)
        while not hoja and self.nodo:
            corregido = corregir(limpio, self.nodo)
            antes = self.nodo
            hoja = self._bajar_exacto(corregido) if corregido != limpio else None
            if self.nodo == antes:                   # ya no avanzó
                break
        return hoja

    def _bajar_exacto(self, limpio):
        """Como el del Avance 1, pero si sus reglas no avanzan, prueba los SINÓNIMOS de la rama."""
        hoja = super()._bajar(limpio)
        while not hoja and self.nodo:
            destino = next((d for patron, d in SINONIMOS.get(self.nodo, []) if re.search(patron, limpio)),
                           None)
            if destino is None:
                break
            if destino in HOJAS:
                self.nodo = None
                return destino
            self.nodo = destino
            hoja = super()._bajar(limpio)            # sigue bajando con las reglas originales
        return hoja

    def _detectar(self, texto):
        """Dentro de un árbol, si el modelo DUDA, no lo dejamos sacarnos del árbol.

        Antes: «La que tengo» → despedida (32 %) → el bot salía del árbol y se despedía.
        Ahora: se trata como «desconocida» → el gestor repite la pregunta de la rama.
        """
        deteccion = super()._detectar(texto)
        if self.nodo and deteccion['confianza'] < CONFIANZA_MINIMA and deteccion['intencion'] != 'vacio':
            return {**deteccion, 'intencion': 'desconocida'}
        return deteccion

    def _es_seguimiento(self, texto, deteccion):
        """¿Este mensaje continúa lo anterior en vez de abrir un tema nuevo?"""
        if not self.contexto:
            return False
        limpio = normalizar(texto).lstrip('¿')
        palabras = len(limpio.split())
        if INICIO_SEGUIMIENTO.match(limpio) and palabras <= 8:   # «¿y las fechas?»: seguro
            return True
        # Si el modelo está SEGURO (saludo, gracias, fuera de alcance, otro tema), le creemos.
        # Si DUDA y el mensaje es muy corto («no me aparece»), el contexto decide mejor.
        return deteccion['confianza'] < CONFIANZA_MINIMA and palabras <= 5

    def _intentar_desde(self, tema, nodo, limpio):
        """Baja por el árbol desde `nodo` con el mensaje. Regresa la salida o None si no avanza."""
        self.tema, self.nodo, self.pendiente = tema, nodo, None
        antes = self.nodo
        hoja = self._bajar(limpio)
        if hoja:
            return self._salida(hoja)
        if self.nodo != antes:
            return self._salida()
        self.tema = self.nodo = None                  # no avanzó: dejamos el estado como estaba
        return None

    def _en_contexto(self, texto, limpio):
        """Regla 1: contesta el seguimiento dentro del último tema."""
        tema, nodo = self.contexto['tema'], self.contexto.get('nodo')
        if tema in ARBOL:
            # Primero «al lado» de la última respuesta (mismo padre); luego desde la raíz.
            for punto in [nodo, PADRE.get(nodo), tema]:
                if punto and punto in ARBOL:
                    salida = self._intentar_desde(tema, punto, limpio)
                    if salida:
                        return salida
        # No se pudo ubicar en el árbol (o es un tema simple): un 2.º mensaje del tema,
        # distinto del general que probablemente ya vio.
        return {'intencion': tema, 'nodo': None, 'respuesta': SEGUIMIENTO_TEMA.get(tema, '')}

    def _retomar_rama(self, deteccion, limpio):
        """Regla 2: vuelve a un árbol visitado antes, en la rama donde se quedó."""
        tema = deteccion['intencion']
        if tema not in self.ramas or tema == self.tema or deteccion['confianza'] < CONFIANZA_MINIMA:
            return None
        # Si el mensaje pide OTRA rama desde la raíz («quiero solicitar»), gana la raíz.
        desde_raiz = self._intentar_desde(tema, tema, limpio)
        if desde_raiz and desde_raiz['nodo'] != tema:
            return desde_raiz
        salida = self._intentar_desde(tema, self.ramas[tema], limpio)
        if salida:
            return salida
        self.tema, self.nodo = tema, self.ramas[tema]  # sin detalle: repetimos la pregunta de la rama
        return self._salida(prefijo='Retomamos donde nos quedamos. ')

    def _recordar(self, salida):
        """Regla 3: guarda tema y rama de la respuesta que acabamos de dar."""
        tema, nodo = salida.get('intencion'), salida.get('nodo')
        if tema in ('agradecimiento', 'despedida'):   # «gracias» cierra el tema actual
            self.contexto = None                      # (las ramas se siguen recordando)
            return
        if tema in NO_SON_SEGUIMIENTO or tema in (None, 'desconocida', 'vacio'):
            return
        if nodo in HOJAS:
            self.ramas[tema] = PADRE.get(nodo, tema)
        elif nodo:
            self.ramas[tema] = nodo
        self.contexto = {'tema': tema, 'nodo': nodo}

    # ----------------------------------------------------------------
    def responder(self, texto):
        limpio = normalizar(texto)
        deteccion = super()._detectar(texto)           # la del modelo, sin el ajuste de árbol
        salida, modo = None, 'nuevo'
        if not self.nodo:                               # dentro de un árbol manda el gestor
            if self._es_seguimiento(texto, deteccion):
                salida, modo = self._en_contexto(texto, limpio), 'seguimiento'
            else:
                salida = self._retomar_rama(deteccion, limpio)
                modo = 'retoma' if salida else 'nuevo'
        if salida is None and not self.nodo and deteccion['confianza'] < CONFIANZA_MINIMA \
                and deteccion['intencion'] not in ('vacio',):
            # Sin contexto y el modelo duda: mejor el fallback que adivinar un trámite.
            salida, modo = {'intencion': 'desconocida', 'nodo': None,
                            'respuesta': RESPUESTA_DUDA}, 'duda'
        if salida is None:
            tema = self.tema if self.nodo else None     # ¿ya estábamos dentro de un árbol?
            salida = super().responder(texto)           # el gestor del Avance 1, tal cual
            if tema and salida.get('intencion') == tema:
                modo = 'arbol'                          # sigue en él: no es un tema nuevo
        salida['confianza'] = deteccion['confianza']
        salida['modo'] = modo
        salida['intencion_modelo'] = deteccion['intencion']   # lo que dijo el SVM, antes del contexto
        salida['top3'] = deteccion.get('top3')
        # Regla 4: decir en qué contexto se contestó
        if modo == 'seguimiento':
            salida['respuesta'] = (f'Siguiendo con {NOMBRE_TEMA.get(salida["intencion"], salida["intencion"])}: '
                                   + salida['respuesta'])
        self._recordar(salida)
        return salida
