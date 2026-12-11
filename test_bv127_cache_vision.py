import unittest
from PIL import Image
from cache_vision_bv127 import CacheVision
class BV127(unittest.TestCase):
    def test_reutiliza_solo_pixeles_y_etiquetas_identicos(self):
        llamadas=[]
        def scorer(im,e):
            llamadas.append(1)
            return [1.0]*len(e)
        c=CacheVision(scorer,2)
        im=Image.new("RGB",(300,400),"red")
        c(im,["A","B"]);c(im.copy(),["A","B"])
        self.assertEqual(len(llamadas),1)
        c(im,["B","A"]);c(Image.new("RGB",(300,400),"blue"),["A","B"])
        self.assertEqual(len(llamadas),3)
        self.assertEqual(c.estadisticas()["entradas"],2)
        c(im,["A","B"])
        self.assertEqual(len(llamadas),4)
    def test_no_cachea_nan(self):
        c=CacheVision(lambda im,e:[float("nan")])
        with self.assertRaises(ValueError):c(Image.new("RGB",(300,400)),["A"])
        self.assertEqual(c.estadisticas()["entradas"],0)
