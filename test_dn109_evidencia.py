import unittest
from visuales_evidencia_dn109 import evidencia_commons, validar

class EvidenciaDN109(unittest.TestCase):
    def test_descripcion_pertinente(self):
        meta={"titulo":"File:Micrograph 23.jpg",
              "evidencia_semantica":evidencia_commons({"ImageDescription":{"value":"<p>Taste buds microscopy</p>"}})}
        self.assertTrue(validar("Cómo detecta la lengua diferentes sabores",meta,["taste buds"]))
        self.assertEqual(meta["titulo"],"File:Micrograph 23.jpg")
    def test_no_inventar_evidencia(self):
        self.assertFalse(validar("Sabores",{"titulo":"File:Other.jpg","consulta":"taste buds"},["taste buds"]))
    def test_no_eludir_exclusiones(self):
        self.assertFalse(validar("Sabores",{"titulo":"File:Movie poster.jpg","evidencia_semantica":"taste buds"},["taste buds"]))
        self.assertFalse(validar("Orcas",{"titulo":"File:Unrelated.jpg","evidencia_semantica":"orca"},["orca"]))
    def test_campos_no_relevantes(self):
        self.assertEqual(evidencia_commons({"Artist":{"value":"taste buds"},"LicenseShortName":{"value":"CC BY"}}),"")
