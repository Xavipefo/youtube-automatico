"""Validación de los tres documentales privados del 4 al 10 enero 2027."""
import json
import unittest
from pathlib import Path
from generar_documental_alerta import validar_tema
from producir_enero_dn_2027 import cargar as shorts_dn

BASE=Path(__file__).parent

def leer(nombre):
    return json.loads((BASE/nombre).read_text(encoding="utf-8"))

DN_IDS=("enero-2027-estrella-belen","enero-2027-oceanos-hielo")
AB_ID="enero-2027-hogar-inteligente-privacidad"

class TestLargosEnero2027(unittest.TestCase):
    def test_short_dn_antes_de_largos(self):
        titles=shorts_dn()
        self.assertEqual(len(titles),21)
        self.assertEqual(len(set(titles)),21)

    def test_documentales_dn_especificos(self):
        catalogo=leer("canales/dato_nebular/temas_largos.json")
        registrados={x["id"] for x in leer("canales/dato_nebular/historial_largos.json")}
        for ident in DN_IDS:
            with self.subTest(id=ident):
                e=next(x for x in catalogo if x["id"]==ident)
                self.assertNotIn(ident,registrados)
                self.assertEqual(len(e["capitulos"]),7)
                self.assertEqual(len(e["busquedas_capitulos"]),7)
                self.assertGreaterEqual(len(e["busquedas_visuales"]),4)
                self.assertTrue(all(isinstance(x,str) and len(x)>10 for x in e["capitulos"]))
                self.assertTrue(len(e["enfoque"])>70)

    def test_documental_ab_qa77(self):
        catalogo=leer("canales/alerta_binaria/temas_largos.json")
        registrados={x["id"] for x in leer("canales/alerta_binaria/historial_largos.json")}
        e=next(x for x in catalogo if x["id"]==AB_ID)
        self.assertNotIn(AB_ID,registrados)
        self.assertGreaterEqual(validar_tema(e),550)
        self.assertEqual(len(e["capitulos"]),7)
        self.assertGreaterEqual(len(e["fuentes"]),2)

    def test_sin_activar_publicidad_y_privacidad(self):
        plan=leer("plan_shorts_dn_04_10_enero_2027.json")
        self.assertEqual(plan["privacidad"],"private")
        self.assertIs(plan["publicidad"],False)
        self.assertIs(plan["afiliacion"],False)
        self.assertIs(plan["programacion_automatica"],False)

if __name__=="__main__":
    unittest.main()
