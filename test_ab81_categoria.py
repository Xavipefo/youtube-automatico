import unittest
from imagenes_tematicas_alerta_ab42 import tema_categoria
from categorias_commons_alerta_ab43 import titulo_pertinente
class AB81(unittest.TestCase):
    def test_sorteo_redes(self):
        tema="Cómo reconocer un sorteo por redes que pide datos bancarios"
        self.assertEqual(tema_categoria(tema),"redes")
        self.assertTrue(titulo_pertinente("redes","File:Person using a smartphone.jpg"))
        self.assertFalse(titulo_pertinente("redes","File:Movie poster.jpg"))
    def test_sms_banco_conservado(self):
        self.assertEqual(tema_categoria("Cómo detectar un SMS falso del banco"),"sms_banco")
