import unittest
from indice_visual_bv116 import fusionar
class BV116(unittest.TestCase):
    def test_fuentes_por_canal_y_fecha(self):
        viejo={"canal":"dato_nebular","fuente":"https://example.test/a","temas":["A"],"verificado_utc":"2026-12-10","licencia":"CC0"}
        nuevo={**viejo,"temas":["B"],"verificado_utc":"2026-12-11","licencia":"CC BY 4.0"}
        ab={**viejo,"canal":"alerta_binaria"}
        r=fusionar([viejo],[nuevo,ab])
        self.assertEqual(len(r),2)
        dn=next(f for f in r if f["canal"]=="dato_nebular")
        self.assertEqual(dn["temas"],["A","B"])
        self.assertEqual(dn["licencia"],"CC BY 4.0")
        self.assertEqual(fusionar([nuevo],[viejo])[0]["verificado_utc"],"2026-12-11")
