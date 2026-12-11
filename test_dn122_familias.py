import unittest
from unittest.mock import patch
from montar_imagenes_dn45 import plan_busquedas,validar_titulo
TEMAS=["Cómo se estudian los glóbulos rojos","Cómo resiste un cactus largos periodos sin lluvia","Por qué algunos materiales brillan en la oscuridad","Por qué bostezamos al ver bostezar","Qué son las ondas gravitacionales en términos sencillos","Cómo se ilumina un animal en las profundidades","Qué tienen de sorprendente los laboratorios submarinos","Por qué el cielo cambia de color al atardecer"]
class DN122(unittest.TestCase):
    def test_ocho_temas_sin_wikipedia(self):
        with patch("consultas_generales_dn45.consultas_genericas",side_effect=AssertionError("Dependencia de red")):
            for tema in TEMAS:
                with self.subTest(tema=tema):
                    plan=plan_busquedas(tema)
                    self.assertGreaterEqual(len(plan),6)
                    self.assertFalse(any("metox" in q.lower() for q,p in plan))
                    for titulo in ("File:Movie poster.jpg","File:Metox radar detector.jpg","File:Football advertisement.jpg"):
                        self.assertFalse(any(validar_titulo(tema,titulo,p) for q,p in plan))
