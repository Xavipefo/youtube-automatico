"""DN-47: pruebas sin red del perfil zoológico de orcas."""
import unittest
from unittest.mock import patch

from PIL import Image
import montar_imagenes_dn45 as dn


class BusquedasOrcasDN47(unittest.TestCase):
    def test_consultas_usar_nombres_zoologicos_sin_laboratorio(self):
        q = dn.plan_busquedas("Cómo se estudian las orcas")
        self.assertGreaterEqual(len(q), 6)
        self.assertTrue(any("Orcinus orca" in x[0] for x in q))
        self.assertTrue(any("killer whale" in x[0] for x in q))
        self.assertFalse(any(
            k in consulta.casefold()
            for consulta, _ in q for k in ("microscope", "experiment", "laboratory")
        ))

    def test_fotografias_permiten_titulos_con_diferentes_nombres(self):
        tema = "Cómo se estudian las orcas"
        self.assertTrue(dn.validar_titulo(
            tema, "File:Orcinus orca female.jpg",
            ("orca", "orcinus", "killer whale")
        ))
        self.assertTrue(dn.validar_titulo(
            tema, "File:Killer whale pod near Iceland.jpg",
            ("orca", "orcinus", "killer whale")
        ))
        self.assertFalse(dn.validar_titulo(
            tema, "File:Ocean beach resort.jpg",
            ("orca", "orcinus", "killer whale")
        ))

    def test_banco_reune_tres_fotos_de_orcas_sin_descargas(self):
        n = [0]
        def buscar(q, pistas, usados):
            n[0] += 1
            k=n[0]
            names = ("Orcinus orca", "Killer whale", "Orca")
            titulo = f"File:{names[(k-1)%3]} in ocean {k}.jpg"
            return Image.new("RGB",(480,350),(30,60,120)), {
                "fuente":f"https://commons.wikimedia.org/wiki/File:Orca_{k}.jpg",
                "titulo":titulo,
                "autor":"Autor de prueba",
                "licencia":"CC BY 4.0"
            }
        with patch.object(dn, "estado_commons", return_value={"bloqueado":False}):
            fotos,_=dn.buscar_banco("Cómo se estudian las orcas","",buscar=buscar)
        self.assertGreaterEqual(len(fotos), 3)
        self.assertTrue(all(x["imagen"].size == (480,350) for x in fotos))


if __name__ == "__main__":
    unittest.main()
