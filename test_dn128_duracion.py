import unittest
from generar_guion_largo import RANGOS,MIN_TOTAL,MAX_TOTAL
from generar_voz_larga import comprobar_texto_modelo,MIN_SEGUNDOS,MAX_SEGUNDOS
class DN128(unittest.TestCase):
    def test_margen_guion(self):
        self.assertGreaterEqual(RANGOS["capitulo"][2],225)
        self.assertGreaterEqual(MIN_TOTAL,1720)
        self.assertLess(MIN_TOTAL,MAX_TOTAL)
        self.assertEqual((MIN_SEGUNDOS,MAX_SEGUNDOS),(600,900))
    def test_ampliacion_breve_completa(self):
        frase="Las observaciones permiten comparar el comportamiento del sistema con las explicaciones físicas disponibles."
        self.assertEqual(comprobar_texto_modelo(frase,minimo_frases=1),frase)
        with self.assertRaises(ValueError):comprobar_texto_modelo(frase[:-1],minimo_frases=1)
        with self.assertRaises(ValueError):comprobar_texto_modelo(frase)
        with self.assertRaises(ValueError):comprobar_texto_modelo("### Texto.",minimo_frases=1)
