"""Pruebas del corrector de dedazos (la primera salió de la app desplegada)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orientabot.bot.asistente import OrientaBotMultimodal
from orientabot.bot.dedazos import corregir, distancia


class PruebasDedazos(unittest.TestCase):
    def nodo(self, *mensajes):
        bot = OrientaBotMultimodal()
        return [bot.responder(m) for m in mensajes][-1]['nodo']

    def test_distancia(self):
        for a, b, n in [('pago', 'pago', 0), ('apgo', 'pago', 1), ('reinicribirme', 'reinscribirme', 1),
                        ('', 'ab', 2)]:
            self.assertEqual(distancia(a, b), n)

    def test_caso_real(self):
        self.assertEqual(self.nodo('quiero incribirme en verano', 'reinicribirme'), 'reinscripcion')

    def test_otras_ramas(self):
        self.assertEqual(self.nodo('quiero inscribirme', 'reinscribirme', 'materas'), 're_materias')
        self.assertEqual(self.nodo('Ocupo info de becas', 'renobar'), 'becas_renovar')

    def test_no_corrige_de_mas(self):
        # «incribirme» NO es «reinscribirme»: se pregunta, no se adivina.
        self.assertEqual(self.nodo('quiero incribirme en verano'), 'inscripcion')
        self.assertEqual(corregir('pedir', 'biblioteca'), 'pedir')
        self.assertEqual(corregir('quiero inscribirme', 'inscripcion'), 'quiero inscribirme')


if __name__ == '__main__':
    unittest.main()
