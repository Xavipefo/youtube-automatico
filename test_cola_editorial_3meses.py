"""CE-90: regresión y capacidad editorial para los siguientes 92 días."""
import json
import tempfile
import unittest
from pathlib import Path

import cola_editorial as ce

BASE = Path(__file__).resolve().parent

def data(canal, archivo):
    return json.loads((BASE / "canales" / canal / archivo).read_text(encoding="utf-8"))

class ColasTresMeses(unittest.TestCase):
    def test_cobertura_92_dias(self):
        calendario=json.loads((BASE/"calendario_editorial_3meses.json").read_text(encoding="utf-8"))
        self.assertEqual(calendario["inicio"], "2026-11-24")
        self.assertEqual(calendario["fin"], "2027-02-23")
        for canal, rutas in {
            "dato_nebular": ("temas.json", "historial_temas.json",
                             "temas_largos.json", "historial_largos.json"),
            "alerta_binaria": ("temas_revisados.json", "historial_temas.json",
                               "temas_largos.json", "historial_largos.json"),
        }.items():
            for formato, cat, hist in [
                ("short", rutas[0], rutas[1]), ("largo", rutas[2], rutas[3])
            ]:
                candidatos=ce.pendientes(canal,formato,data(canal,cat),data(canal,hist))
                demanda=calendario["total"][canal][formato]
                self.assertGreaterEqual(len(candidatos), demanda,
                    f"{canal}/{formato}: stock insuficiente para el calendario")

    def test_colas_diferentes_por_formato(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            folder=base/"canales"/"dato_nebular"
            folder.mkdir(parents=True)
            (folder/"cola_shorts.json").write_text(json.dumps(["s2","s1"]),encoding="utf-8")
            (folder/"cola_documentales.json").write_text(json.dumps(["l2","l1"]),encoding="utf-8")
            self.assertEqual(ce.elegir("dato_nebular","short",["s1","s2"],[],base=base),"s2")
            self.assertTrue(ce.retirar("dato_nebular","short","s2",base=base))
            self.assertEqual(ce.elegir("dato_nebular","short",["s1","s2"],[],base=base),"s1")
            self.assertEqual(ce.elegir("dato_nebular","largo",
                [{"id":"l1"},{"id":"l2"}],[],base=base)["id"],"l2")
            self.assertFalse(ce.retirar("dato_nebular","short","s2",base=base))
            (folder/"cola_shorts.json").write_text("[]",encoding="utf-8")
            with self.assertRaises(RuntimeError):
                ce.elegir("dato_nebular","short",["s1","s2"],[],base=base)

    def test_historial_excluye_y_formato_independiente(self):
        catalogo=["A","B","C"]
        historia=["A"]
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            folder=base/"canales"/"alerta_binaria"
            folder.mkdir(parents=True)
            (folder/"cola_shorts.json").write_text(json.dumps(catalogo),encoding="utf-8")
            (folder/"cola_documentales.json").write_text(json.dumps(["A"]),encoding="utf-8")
            self.assertEqual(ce.elegir("alerta_binaria","short",catalogo,historia,base=base),"B")
            self.assertEqual(ce.elegir("alerta_binaria","largo",
                [{"id":"A"}],[],base=base)["id"],"A")

    def test_documentales_alerta_validos(self):
        catalogo=data("alerta_binaria","temas_largos.json")
        for doc in catalogo:
            self.assertEqual(len(doc["capitulos"]),7,doc.get("id"))
            total=0
            for cap in doc["capitulos"]:
                self.assertTrue(cap.get("titulo") and cap.get("consejo"))
                n=len(cap.get("texto","").split())
                self.assertTrue(65<=n<=220,(doc["id"],n))
                total+=n
            self.assertTrue(550<=total<=1600,(doc["id"],total))
            self.assertTrue(doc.get("fuentes"),doc["id"])

    def test_documentales_nebular_estructura(self):
        for doc in data("dato_nebular","temas_largos.json"):
            self.assertEqual(len(doc["capitulos"]),7,doc["id"])
            self.assertTrue(doc["tema"])
            self.assertTrue(doc["enfoque"])

if __name__=="__main__":
    unittest.main()
