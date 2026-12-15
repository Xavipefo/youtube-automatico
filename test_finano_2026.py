import unittest
from collections import Counter
from PIL import Image,ImageChops
from producir_finano_2026 import slots,clave
from visuales_navidad_2026 import perfil,es_finano,decorar
from imagenes_tematicas_alerta_ab42 import consultas
from montar_imagenes_dn45 import plan_busquedas
from generar_documental_alerta import validar_tema
import json
from pathlib import Path
class FinAno(unittest.TestCase):
    def test_plan(self):
        ss=slots()
        self.assertEqual(len(ss),45)
        for c in ("alerta_binaria","dato_nebular"):
            sc=slots(c,"short")
            self.assertEqual(len(sc),21)
            self.assertEqual(len({clave(s) for s in sc}),21)
            self.assertEqual(set(Counter(s["fecha"] for s in sc).values()),{3})
            self.assertEqual(sum(s["fin_ano"] for s in sc),9)
            base=Path("canales")/c
            cat=json.loads((base/("temas_revisados.json" if c=="alerta_binaria" else "temas.json")).read_text())
            docs={d["id"]:d for d in json.loads((base/"temas_largos.json").read_text())}
            for s in sc:
                t=s["tema"]; self.assertIn(t,cat)
                p=perfil(c,t);self.assertIsNotNone(p)
                if c=="alerta_binaria":
                    self.assertEqual(consultas(t)[0],p["categoria"])
                    self.assertEqual(consultas(t)[1][0][0],p["consultas"][0])
                else:self.assertEqual(plan_busquedas(t)[0][0],p["consultas"][0])
                self.assertEqual(es_finano(t),s["fin_ano"])
            for s in slots(c,"largo"):
                d=docs[s["tema_id"]]
                if c=="alerta_binaria":validar_tema(d)
                else:self.assertEqual(len(d["busquedas_capitulos"]),7)
        self.assertEqual([(s["fecha"],s["hora"]) for s in slots("dato_nebular","largo")],[("2026-12-29","22:00"),("2027-01-03","22:00")])
    def test_decoracion(self):
        im=Image.new("RGB",(540,960),"black")
        t=next(s["tema"] for s in slots() if s["fin_ano"])
        self.assertIsNotNone(ImageChops.difference(im,decorar(im,t)).getbbox())
        self.assertIs(decorar(im,"Tema ajeno"),im)
