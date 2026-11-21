"""DN-48: bloquear las tres imágenes no fotográficas del preflight real."""
import unittest
from montar_imagenes_dn45 import plan_busquedas, validar_titulo

TEMA="Cómo se estudian las orcas"
PISTAS=("orca","orcinus","killer whale")


class RelevanciaFotograficaDN48(unittest.TestCase):
    def test_descarta_preflight_de_fotos_historicas_e_ilustraciones(self):
        for titulo in (
            "File:Killer whale (Old Tom) and whalers - original.jpeg",
            "File:Killer whale echolocation.jpg",
            "File:FMIB 34083 Orca atra, Cope Killer.jpeg",
        ):
            with self.subTest(titulo=titulo):
                self.assertFalse(validar_titulo(TEMA,titulo,PISTAS))

    def test_acepta_fotos_de_orcas_con_titulos_verificables(self):
        for titulo in (
            "File:OCNMS Orca breaching (50040737978).jpg",
            "File:Orcinus orca NOAA Photo Library.jpg",
            "File:Killer whale pod Alaska.jpg",
        ):
            self.assertTrue(validar_titulo(TEMA,titulo,PISTAS))

    def test_prioriza_fotografias_de_campo_y_no_microcopios(self):
        q=plan_busquedas(TEMA)
        self.assertEqual(q[0][0],"Orca breaching")
        self.assertTrue(any("NOAA" in texto for texto,_ in q))
        self.assertFalse(any("microscope" in texto for texto,_ in q))


if __name__=="__main__":
    unittest.main()
