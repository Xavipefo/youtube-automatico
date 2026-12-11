import unittest
from criterios_visual_bv121 import medir_cobertura
from relevancia_escenas_dn50 import medir
class BV121(unittest.TestCase):
    def test_muestra_incompleta_no_certifica(self):
        r={"canal":"dato_nebular","temas":[{"tema":"A","estado":"cobertura_aprobada","fuentes_distintas":3,"pixeles_distintos":3}]}
        self.assertFalse(medir_cobertura(r,30)["cobertura_5_de_5"])
        self.assertTrue(medir_cobertura(r,1)["cobertura_5_de_5"])
        r["temas"][0]["pixeles_distintos"]=2
        self.assertFalse(medir_cobertura(r,1)["cobertura_5_de_5"])
    def test_evidencia_y_traduccion(self):
        self.assertGreater(medir("La lengua detecta sabores","File:Micrograph.jpg","micrograph","Taste buds in tongue")["puntuacion"],0)
        self.assertGreater(medir("Comprueba el pago con tarjeta","Credit card payment","shopping")["puntuacion"],medir("Comprueba el pago con tarjeta","Laptop computer","shopping")["puntuacion"])
