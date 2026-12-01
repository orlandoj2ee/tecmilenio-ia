"""Pruebas del agente con herramientas FALSAS: rápidas y sin modelos que se equivoquen.

Correr desde codigo/:  ../../../.venv/bin/python -m unittest discover pruebas -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orientabot.agente.agente import AgenteOrientaBot
from orientabot.bot.asistente import interpretar


class Falsas:
    """Contesta lo que le digamos, y cuenta qué herramientas se usaron."""

    def __init__(self, intencion='becas', documento='formulario', conf=0.9, fallar=()):
        self.intencion, self.documento, self.conf, self.fallar = intencion, documento, conf, fallar
        self.usadas = []

    def _usar(self, nombre):
        self.usadas.append(nombre)
        if nombre in self.fallar:
            raise RuntimeError('falla simulada /ruta/secreta')

    def chatbot(self, texto):
        self._usar('chatbot')
        return {'intencion': self.intencion, 'respuesta': 'RESP', 'confianza': 0.9, 'modo': 'nuevo'}

    def vision(self, imagen):
        self._usar('vision')
        return {'documento': self.documento, 'confianza_imagen': self.conf, 'probas_imagen': {}}

    def interpretar(self, *args):
        self._usar('interpretar')
        return {'interpretacion': interpretar(*args)}


IMG = object()


class PruebasAgente(unittest.TestCase):
    def nuevo(self, **k):
        h = Falsas(**k)
        return AgenteOrientaBot(h), h

    def test_reactiva_no_usa_modelos(self):
        for texto in ['', '   ', 'x' * 1001, 'Quiero hablar con una persona']:
            a, h = self.nuevo()
            self.assertEqual(a.atender(texto)['capa'], 'reactiva')
            self.assertEqual(h.usadas, [])

    def test_texto_none(self):
        a, _ = self.nuevo()
        self.assertEqual(a.atender(None)['capa'], 'reactiva')

    def test_asesor_de_tesis_no_es_pedir_humano(self):
        a, _ = self.nuevo()
        self.assertEqual(a.atender('necesito un asesor de tesis')['capa'], 'deliberativa')

    def test_plan_segun_entrada(self):
        for texto, img, plan in [('becas', None, ['chatbot']),
                                 ('', IMG, ['vision', 'interpretar']),
                                 ('becas', IMG, ['chatbot', 'vision', 'interpretar'])]:
            a, h = self.nuevo()
            self.assertEqual(a.atender(texto, img)['plan'], plan)
            self.assertEqual(h.usadas, plan)

    def test_texto_e_imagen_se_unen(self):
        a, _ = self.nuevo()
        r = a.atender('info de becas', IMG)['respuesta']
        self.assertIn('RESP', r)
        self.assertIn('formulario', r)

    def test_imagen_usa_tramite_de_memoria(self):
        a, _ = self.nuevo(intencion='constancias')
        a.atender('una constancia')
        r = a.atender('', IMG)
        self.assertEqual(r['tramite_usado'], 'constancias')
        self.assertIn('⚠️', r['respuesta'])             # formulario ≠ carta

    def test_documento_de_memoria(self):
        a, _ = self.nuevo()
        self.assertIn('¿Para qué trámite', a.atender('', IMG)['respuesta'])
        self.assertIn('documento que me enviaste', a.atender('es para la beca')['respuesta'])
        self.assertIsNone(a.pendiente)

    def test_documento_se_olvida(self):
        a, h = self.nuevo(intencion='ayuda')
        a.atender('', IMG)
        for _ in range(3):
            a.atender('hola')
        h.intencion = 'becas'
        self.assertNotIn('documento que me enviaste', a.atender('beca')['respuesta'])

    def test_imagen_dudosa_no_se_recuerda(self):
        a, _ = self.nuevo(conf=0.3)
        a.atender('', IMG)
        self.assertIsNone(a.pendiente)

    def test_gracias_borra_memoria(self):
        a, h = self.nuevo()
        a.atender('becas')
        h.intencion = 'agradecimiento'
        a.atender('gracias')
        self.assertIsNone(a.tramite)

    def test_falla_vision_conserva_texto(self):
        a, _ = self.nuevo(fallar=('vision',))
        r = a.atender('becas', IMG)
        self.assertEqual(r['fallas'], ['vision'])
        self.assertIn('RESP', r['respuesta'])
        self.assertIn('No pude analizar la imagen', r['respuesta'])
        self.assertNotIn('secreta', str(r))             # no se filtran detalles internos

    def test_falla_chatbot_conserva_imagen(self):
        a, _ = self.nuevo(fallar=('chatbot',))
        r = a.atender('becas', IMG)
        self.assertIn('formulario', r['respuesta'])
        self.assertIn('no puedo leer', r['respuesta'])

    def test_conversaciones_separadas(self):
        a, _ = self.nuevo()
        b, _ = self.nuevo()
        a.atender('becas')
        self.assertIsNone(b.tramite)


if __name__ == '__main__':
    unittest.main()
