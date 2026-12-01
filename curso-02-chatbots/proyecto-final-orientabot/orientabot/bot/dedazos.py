"""Corrector de dedazos para las RAMAS del árbol.

Problema (visto en la app desplegada): «reinicribirme». El SVM sí lo entiende (81 % inscripción,
porque usa pedazos de letras), pero la rama se elige con palabras exactas y el bot repetía la pregunta.

Idea: si una palabra es DESCONOCIDA, se cambia por la más parecida de la rama actual.
  reinicribirme → reinscribirme (1 letra distinta)

Tres frenos para no corregir de más:
  1. Una palabra real no se toca: «pedir» no se vuelve «perdi».
  2. Debe empezar con la misma letra: «incribirme» no se vuelve «reinscribirme».
  3. Si hay empate entre dos palabras, no se adivina.
"""
import re
from functools import lru_cache

from orientabot.datasets.frases_intenciones import FRASES
from orientabot.bot.gestor_avance1 import ARBOL, normalizar

# Las reglas usan raíces («renov\w*»). Para comparar letras hacen falta palabras completas.
FORMAS = {
    'reinscri': 'reinscribir reinscribirme reinscripcion reinscribo', 'documento': 'documento documentos',
    'requisito': 'requisito requisitos', 'fecha': 'fecha fechas', 'pago': 'pagos', 'costo': 'costo costos',
    'materia': 'materia materias', 'grupo': 'grupo grupos', 'perdi': 'perdi perdida perdido perdieron',
    'cancel': 'cancelaron cancelar cancelada', 'suspend': 'suspendieron suspendida',
    'renov': 'renovar renovacion renovarla', 'solicit': 'solicitar solicitud solicito',
    'calificacion': 'calificacion calificaciones', 'pedir': 'pedir pedirla', 'tramit': 'tramite tramitar',
    'sacar': 'sacar sacarla', 'dan': 'danado danada', 'maltrat': 'maltratado', 'rompi': 'rompio',
    'llevar': 'llevar llevarme',
}


def _palabras(patron):
    """r'\\b(renov\\w*|mantener|ya estudio)\\b' → renovar, renovacion, …, mantener."""
    for opcion in re.sub(r'^\\b\(|\)\\b$', '', patron).split('|'):
        raiz = opcion.replace(r'\w*', '')
        if raiz != opcion:
            yield from FORMAS.get(raiz, '').split()
        elif opcion.isalpha():                       # las de varias palabras no se corrigen
            yield opcion


@lru_cache(maxsize=None)
def vocabulario(nodo):
    return frozenset(p for patron, _ in ARBOL[nodo]['opciones'] for p in _palabras(patron) if len(p) >= 5)


@lru_cache(maxsize=None)
def conocidas():
    """Palabras bien escritas: las de las frases de entrenamiento y las de todos los árboles."""
    textos = FRASES.values() if isinstance(FRASES, dict) else [FRASES]
    frases = re.findall(r'[a-z]+', normalizar(str(list(textos))))
    return frozenset(frases).union(*(vocabulario(n) for n in ARBOL))


def distancia(a, b):
    """Cuántos dedazos separan a y b: letra de más, de menos, cambiada o dos volteadas (OSA)."""
    d = [[i + j if i * j == 0 else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


def corregir(limpio, nodo):
    """Regresa el texto (ya normalizado) con los dedazos de esta rama corregidos."""
    def una(m):
        p = m.group()
        if len(p) < 4 or len(p) > 25 or p in conocidas():
            return p
        cerca = sorted((distancia(p, v), v) for v in vocabulario(nodo)
                       if v[0] == p[0] and abs(len(v) - len(p)) <= 2)
        # Palabra corta: 1 dedazo. Larga (9 o más): hasta 2.
        cerca = [(k, v) for k, v in cerca if k <= (2 if len(v) >= 9 else 1)]
        if not cerca:
            return p
        mejores = [v for k, v in cerca if k == cerca[0][0]]
        ramas = {next(d for pat, d in ARBOL[nodo]['opciones'] if re.search(pat, v)) for v in mejores}
        return mejores[0] if len(ramas) == 1 else p          # empate entre ramas: no adivinar
    return re.sub(r'[a-z]+', una, limpio)
