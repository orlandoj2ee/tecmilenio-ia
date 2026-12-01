"""Capa REACTIVA: reglas condición → acción. Sin modelos y sin plan.

Atiende lo que no necesita pensar. Si ninguna regla aplica, regresa None
y el mensaje pasa a la capa deliberativa.
"""
import re

from orientabot.bot.gestor_avance1 import normalizar

MAX_CARACTERES = 1000        # un mensaje más largo no es una consulta: protege al servidor

# Pedir una persona: un bot NUNCA debe impedirlo (supervisión humana).
# Se exige un verbo de contacto + persona: «necesito un asesor de tesis» no es lo mismo.
QUIERE_HUMANO = re.compile(r'\b(hablar|comunicarme|contactar|atienda|pasame|pasas)\b.*'
                           r'\b(persona|humano|asesor\w*|alguien|agente)\b')


def reaccionar(texto, imagen):
    """Regresa {'regla': …, 'respuesta': …} o None si hay que deliberar."""
    limpio = normalizar(texto)
    if not limpio and imagen is None:                       # 1. no llegó nada
        return {'regla': 'vacio', 'respuesta': 'Escribe tu consulta o adjunta la foto de un documento.'}
    if len(texto) > MAX_CARACTERES:                         # 2. demasiado largo
        return {'regla': 'muy_largo',
                'respuesta': f'Tu mensaje es muy largo (máximo {MAX_CARACTERES} caracteres). '
                             '¿Me lo resumes en una o dos frases?'}
    if QUIERE_HUMANO.search(limpio):                        # 3. quiere una persona
        return {'regla': 'humano',
                'respuesta': 'Claro. Para atención personal acude a Control Escolar o escríbeles, '
                             'con tu matrícula e identificación.'}
    return None
