import json,tempfile,unittest
from pathlib import Path
from PIL import Image
from evaluar_vision_bv123 import metricas,elegir_umbral,cargar_muestra
class BV123(unittest.TestCase):
    def test_umbral_y_negativos(self):
        pares=[(4,True),(2,True),(-1,False),(-3,False)]
        u=elegir_umbral(pares)
        self.assertEqual(metricas(pares,u)["exactitud_equilibrada"],1)
        self.assertEqual(metricas([(5,False),(-5,True)],u)["exactitud"],0)
        with self.assertRaises(ValueError):elegir_umbral([(1,True)])
    def test_impedir_fuga(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            Image.new("RGB",(300,400),"red").save(p/"a.png")
            Image.new("RGB",(300,400),"blue").save(p/"b.png")
            c={"grupo":"calibracion","canal":"dato_nebular","tema":"prueba","fuente":"propia",
                "revisor":"editor","positivas":["red"],"negativas":["blue"],"pertinente":True,"archivo":"a.png"}
            (p/"m.json").write_text(json.dumps({"casos":[c,{**c,"archivo":"b.png","pertinente":False},{**c,"grupo":"evaluacion"}]}))
            with self.assertRaisesRegex(ValueError,"duplicada"):cargar_muestra(p/"m.json")
