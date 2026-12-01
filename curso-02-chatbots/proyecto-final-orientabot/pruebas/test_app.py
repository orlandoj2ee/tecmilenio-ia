"""Prueba la APP completa con la API y los modelos reales (tarda unos segundos)."""
import os
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
os.environ['PUERTO_API'] = '5058'                # puerto propio: no choca con tu api.sh
os.environ.pop('API_URL', None)
os.environ.pop('GUARDAR_LOGS', None)
sys.path[:0] = [str(RAIZ), str(RAIZ / 'app')]
from unittest import mock

import cliente_api
from streamlit.testing.v1 import AppTest


class PruebasApp(unittest.TestCase):
    def app(self):
        at = AppTest.from_file(str(RAIZ / 'app/orientabot_app.py'), default_timeout=150).run()
        self.assertFalse(at.exception, at.exception)
        return at

    def textos(self, at):
        self.assertFalse(at.exception, at.exception)
        return [m['texto'] for m in at.session_state.historial]

    def test_1_conversacion(self):
        at = self.app()
        at.chat_input[0].set_value('Ocupo info de becas porfa').run()
        self.assertIn('beca', self.textos(at)[-1])

    def test_2_demo_completa(self):
        at = self.app()
        [b for b in at.button if 'demostración' in b.label][0].click().run()
        t = self.textos(at)
        self.assertEqual(len(t), 14)                      # 7 preguntas + 7 respuestas
        self.assertFalse([x for x in t if 'conexión' in x])

    def test_3_reset(self):
        at = self.app()
        at.chat_input[0].set_value('hola').run()
        antes = at.session_state.sesion
        at.button(key='reset_arriba').click().run()
        self.assertEqual(self.textos(at), [])
        self.assertNotEqual(antes, at.session_state.sesion)

    def test_4_api_caida_a_mitad(self):
        at = self.app()
        with mock.patch.object(cliente_api, 'URL', 'http://127.0.0.1:9'):   # puerto sin nadie
            at.chat_input[0].set_value('hola').run()
        self.assertIn('No hay conexión', self.textos(at)[-1])

    def test_5_imagen_mala(self):
        with self.assertRaisesRegex(cliente_api.ErrorAPI, 'No pude abrir la imagen'):
            cliente_api.preguntar('sesion-prueba-9', '', ('x.png', b'no soy imagen'))

    def test_6_no_guarda_nada(self):
        self.assertFalse((RAIZ / 'logs/conversaciones').exists())


    def test_7_api_no_disponible_al_abrir(self):
        import streamlit as st
        st.cache_resource.clear()
        with mock.patch('arranque.asegurar_api', return_value=False):
            at = self.app()
        self.assertTrue(at.error)
        self.assertFalse(at.chat_input)
        st.cache_resource.clear()

    def test_8_monitoreo_y_feedback(self):
        at = self.app()
        at.chat_input[0].set_value('Ocupo info de becas porfa').run()
        antes = cliente_api.metricas()['bien']
        peticion = at.session_state.historial[-1]['detalle']['peticion']
        at.session_state[f'fb_{peticion}'] = 1                 # como si diera clic en 👍
        at.run()
        self.assertFalse(at.exception, at.exception)
        at.run()                                               # volver a dibujar NO vota otra vez
        self.assertEqual(cliente_api.metricas()['bien'], antes + 1)
        [t for t in at.toggle if 'Monitoreo' in t.label][0].set_value(True).run()
        self.assertFalse(at.exception, at.exception)
        self.assertIn('Peticiones', [m.label for m in at.metric])
        self.assertIn('RAM Streamlit', [m.label for m in at.metric])

    def test_9_explicacion_correcta(self):
        """Salió de las capturas: el 48 % era de horarios, no de «desconocida»."""
        at = self.app()

        def turno(frase):
            at.chat_input[0].set_value(frase).run()
            self.textos(at)
            return at.session_state.historial[-1]['detalle'], [m.value for m in at.markdown]
        d, md = turno('quiero aprender matematicas')
        self.assertEqual((d['intencion'], d['intencion_modelo']), ('desconocida', 'horarios'))
        self.assertTrue([m for m in md if 'el SVM dijo **horarios**' in m and 'final **desconocida**' in m])
        self.assertEqual(turno('me interesa saber de becas')[0]['modo'], 'nuevo')
        d, md = turno('solicitar')
        self.assertEqual((d['modo'], d['nodo']), ('arbol', 'becas_solicitar'))
        self.assertTrue([m for m in md if 'sigo en el mismo trámite' in m])
        self.assertTrue([m for m in turno('requisitos y fechas')[1] if 'el SVM dijo **inscripcion**' in m])


if __name__ == '__main__':
    unittest.main()
