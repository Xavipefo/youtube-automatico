"""DN-49: ensayo seguro de archivo Commons exacto y especie correcta."""
import io
import json
import unittest
from unittest.mock import patch
from PIL import Image

import generar_video_nebular as motor
from montar_imagenes_dn45 import plan_busquedas, validar_titulo

TEMA = "Cómo se estudian las orcas"


class OrcasDN49(unittest.TestCase):
    def test_orcas_no_acepta_una_especie_diferente(self):
        self.assertFalse(validar_titulo(
            TEMA, "File:False killer whale 890002.jpg", ("killer whale", "orca")
        ))
        self.assertFalse(validar_titulo(
            TEMA, "File:Pseudorca crassidens marine mammal.jpg",
            ("orca", "killer whale")
        ))
        self.assertTrue(validar_titulo(
            TEMA, "File:OCNMS Orca breaching (50040737978).jpg",
            ("orca", "killer whale")
        ))

    def test_perfil_empieza_con_titulos_exactos_de_fotografias(self):
        plan = plan_busquedas(TEMA)
        self.assertEqual(plan[0][0],
            "File:OCNMS Orca breaching (50040737978).jpg")
        self.assertTrue(all(x[0].startswith("File:") for x in plan[:4]))

    def test_busqueda_exacta_no_usa_busqueda_generica(self):
        class Respuesta:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self,*args):
                return json.dumps({"query":{"pages":[{
                    "title":"File:Orca porpoising.jpg",
                    "imageinfo":[{
                        "mime":"image/jpeg",
                        "descriptionurl":"https://commons.wikimedia.org/wiki/File:Orca_porpoising.jpg",
                        "thumburl":"https://upload.wikimedia.org/ocra.jpg",
                        "extmetadata":{
                            "LicenseShortName":{"value":"CC BY 2.0"},
                            "Artist":{"value":"Foto de prueba"},
                            "LicenseUrl":{"value":"https://creativecommons.org/licenses/by/2.0"}
                        }
                    }]
                }]}}).encode("utf-8")
        img = Image.new("RGB",(600,450),(30,30,150))
        bio=io.BytesIO()
        img.save(bio,format="JPEG")
        urls=[]
        def fake_open(req,timeout):
            urls.append(req.full_url)
            return Respuesta()
        with patch.object(motor,"abrir_commons",side_effect=fake_open),patch.object(
            motor,"descargar",return_value=bio.getvalue()
        ):
            dato=motor.buscar_foto("File:Orca porpoising.jpg",("orca",),set())
        self.assertIsNotNone(dato)
        self.assertIn("titles=File%3AOrca+porpoising.jpg",urls[0])
        self.assertNotIn("gsrsearch",urls[0])


if __name__ == "__main__":
    unittest.main()
