import unittest
from PIL import Image
from auditoria_semantica_bv115 import revisar,revisar_fotos
class BV115(unittest.TestCase):
    def test_margen_negativo_no_certifica(self):
        im=Image.new("RGB",(300,400),"red")
        r=revisar(im,["red square"],lambda im,labels:[1,4],["blue circle"])
        self.assertEqual(r["aviso"],"revisar")
        self.assertFalse(r["certifica_contenido"])
        self.assertFalse(r["certifica_licencia"])
    def test_margen_positivo_orientativo(self):
        im=Image.new("RGB",(300,400),"red")
        r=revisar(im,["red square"],lambda im,labels:[4,1],["blue circle"])
        self.assertEqual(r["margen"],3)
        self.assertTrue(r["revision_humana_pendiente"])
    def test_ilustraciones_excluidas(self):
        r=revisar_fotos([{"origen":"generado_localmente","titulo":"Diagrama"}],lambda *a:None)
        self.assertEqual(r[0]["estado"],"ilustracion_excluida_de_calibracion")
    def test_no_nan(self):
        with self.assertRaises(ValueError):
            revisar(None,["A"],lambda *a:[float("nan"),1],["B"])
