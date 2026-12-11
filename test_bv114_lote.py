import tempfile,unittest
from pathlib import Path
from PIL import Image
from validar_lote_visual_bv114 import validar
class BV114(unittest.TestCase):
    def test_informe_no_oculta_fallos(self):
        def preparar(c,t):
            if t=="sin":raise RuntimeError("No hay cobertura")
            return [{"imagen":Image.new("RGB",(300,400),"navy"),"titulo":"Prueba","fuente":str(i),"licencia":"CC0"} for i in range(3)]
        with tempfile.TemporaryDirectory() as d:
            r=validar("dato_nebular",["con","sin"],d,preparar,lambda _:None)
            self.assertEqual(r["aptos"],1)
            self.assertEqual(r["evaluados"],2)
            self.assertFalse(r["publicacion_automatica"])
            self.assertTrue((Path(d)/"tema_01.jpg").is_file())
            self.assertEqual(r["temas"][1]["estado"],"sin_cobertura")
