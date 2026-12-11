import json
import unittest
from pathlib import Path
from PIL import Image,ImageChops
from visuales_navidad_2026 import plan, perfil, es_navidad, decorar
from producir_navidad_2026 import slots, clave
from montar_imagenes_dn45 import plan_busquedas
from imagenes_tematicas_alerta_ab42 import consultas
from generar_documental_alerta import validar_tema

def leer(canal,nombre):
    return json.loads((Path("canales")/canal/nombre).read_text(encoding="utf-8"))

class Navidad(unittest.TestCase):
    def test_calendario_y_catalogos(self):
        esperado=json.loads(Path("calendario_editorial_3meses.json").read_text())["slots"]
        campos=("canal","formato","fecha","hora")
        claves=lambda xs:{tuple(x[k] for k in campos) for x in xs}
        self.assertEqual(claves(slots()),claves([s for s in esperado if "2026-12-21"<=s["fecha"]<="2026-12-27"]))
        self.assertEqual(len(slots()),45)
        self.assertFalse(plan()["publicacion_automatica"])
        for c in ("alerta_binaria","dato_nebular"):
            sc=slots(c,"short")
            self.assertEqual(len(sc),21)
            self.assertEqual(len({clave(s) for s in sc}),21)
            cat=leer(c,"temas_revisados.json" if c=="alerta_binaria" else "temas.json")
            hist=set(leer(c,"historial_temas.json"))
            cola=leer(c,"cola_shorts.json")
            for s in sc:
                self.assertIn(s["tema"],cat)
                self.assertTrue(s["tema"] in hist or s["tema"] in cola)
                self.assertEqual(s["navidad"],"2026-12-22"<=s["fecha"]<="2026-12-26")
            self.assertEqual(sum(s["navidad"] for s in sc),15)
            docs={d["id"]:d for d in leer(c,"temas_largos.json")}
            for s in slots(c,"largo"):
                self.assertIn(s["tema_id"],docs)
                if c=="alerta_binaria": validar_tema(docs[s["tema_id"]])
                else: self.assertEqual(len(docs[s["tema_id"]]["capitulos"]),7)
    def test_visuales_especificos(self):
        for s in slots():
            if not s["navidad"]: continue
            t=s["tema"]
            self.assertTrue(es_navidad(t))
            if s["canal"]=="alerta_binaria":
                if s["formato"]=="largo":
                    t=next(d["visual_tema"] for d in leer(s["canal"],"temas_largos.json") if d["id"]==s["tema_id"])
                p=perfil("alerta_binaria",t)
                categoria,busquedas=consultas(t)
                self.assertEqual(categoria,p["categoria"])
                self.assertEqual(busquedas[0][0],p["consultas"][0])
            else:
                p=perfil("dato_nebular",t)
                self.assertEqual(plan_busquedas(t)[0][0],p["consultas"][0])
    def test_decoracion_no_altera_fuente_ni_tamano(self):
        im=Image.new("RGB",(540,960),"black")
        t=next(s["tema"] for s in slots() if s["navidad"])
        resultado=decorar(im,t)
        self.assertEqual(im.size,resultado.size)
        self.assertIsNotNone(ImageChops.difference(im,resultado).getbbox())
        self.assertIs(decorar(im,"Tema ajeno"),im)

if __name__=="__main__":
    unittest.main()
