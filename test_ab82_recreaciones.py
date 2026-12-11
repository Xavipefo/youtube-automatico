import unittest
from recreaciones_ab82 import panel
class AB82(unittest.TestCase):
    def test_frase_pertinente(self):
        p=panel("Cómo reconocer un sorteo por redes que pide datos bancarios","Nunca compartas datos bancarios")
        self.assertIn("FICTICIO",p[0])
        self.assertIsNone(panel("Cómo reconocer un sorteo por redes que pide datos bancarios","Suscríbete para más consejos"))
    def test_no_dominios_reales(self):
        for t,f in [("Paquete falso","pago por entrega"),("Pago en una compraventa","enlace de pago"),("Voz clonada","verifica la llamada")]:
            p=panel(t,f)
            self.assertTrue(p)
            self.assertNotIn("https"," ".join(p))
