import unittest
from imagenes_tematicas_alerta_ab42 import consultas
class AB85(unittest.TestCase):
    def test_vacaciones(self):
        cat,plan=consultas("Cómo reconocer un anuncio de vacaciones con imágenes robadas")
        self.assertEqual(cat,"enlaces")
        self.assertGreaterEqual(len(plan),3)
