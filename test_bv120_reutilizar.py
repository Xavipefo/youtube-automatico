import json,tempfile,unittest
from pathlib import Path
from PIL import Image
from reutilizar_visual_bv120 import distintas,candidatos,exigir_distintas
class BV120(unittest.TestCase):
    def test_píxeles_exactos(self):
        a=Image.new("RGB",(300,400),"red")
        b=Image.new("RGB",(300,400),"blue")
        fotos=[{"imagen":a},{"imagen":a.copy()},{"imagen":b}]
        self.assertEqual(len(distintas(fotos)),2)
        with self.assertRaises(RuntimeError):exigir_distintas(fotos,3)
    def test_fichas_no_saltan_validacion(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"cat.json"
            f={"canal":"dato_nebular","temas":["Hielo"],"verificado_utc":"2026-12-10","fuente":"https://commons.wikimedia.org/wiki/File:Ice_core.jpg"}
            p.write_text(json.dumps({"version":"BV-116","recursos":[f,{**f,"fuente":"https://evil.test/wiki/File:Ice.jpg"},{**f,"canal":"alerta_binaria"}]}))
            self.assertEqual(candidatos("dato_nebular","Hielo",[("ice core",("ice core",))],lambda t,p:"Ice core" in t,p),[("File:Ice core.jpg",("ice core",))])
            self.assertEqual(candidatos("dato_nebular","Hielo",[("whale",("whale",))],lambda t,p:False,p),[])
