"""DN-107: regresiones de cobertura visual sin render ni publicación."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from PIL import Image
import generar_video_nebular as motor
from montar_imagenes_dn45 import plan_busquedas, validar_titulo, MIN_FOTOS

TEMAS = (
    "Por qué los dedos se arrugan dentro del agua",
    "Cómo consigue el cuerpo mantener su temperatura",
)

class DN107(unittest.TestCase):
    def test_fuentes_exactas_y_relevancia(self):
        for tema in TEMAS:
            with self.subTest(tema=tema):
                plan = plan_busquedas(tema)
                exactas = [(c,p) for c,p in plan if c.startswith("File:")]
                self.assertGreaterEqual(len(exactas), MIN_FOTOS)
                self.assertEqual(len(set(c for c,p in exactas)),len(exactas))
                self.assertTrue(all(validar_titulo(tema,c,p) for c,p in exactas))
                self.assertFalse(any(validar_titulo(tema,"File:Movie poster.jpg",p) for c,p in plan))
                self.assertFalse(any(validar_titulo(tema,"File:Ocean landscape.jpg",p) for c,p in plan))

    def test_licencias_no_se_relajan(self):
        for licencia in ("CC BY-SA 4.0","CC BY-NC 4.0","CC BY-ND 4.0",""):
            self.assertIsNone(motor.licencia_tipo(licencia))
        self.assertEqual(motor.licencia_tipo("CC BY 3.0"),"atribucion")

    def test_diagnostico_de_rechazo(self):
        class Respuesta:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self,*args):
                return json.dumps({"query":{"pages":[
                    {"title":"File:Irrelevant.jpg","imageinfo":[{"mime":"image/jpeg"}]},
                    {"title":"File:Wrinkly fingers.jpg","imageinfo":[{
                        "mime":"image/jpeg",
                        "descriptionurl":"https://commons.wikimedia.org/wiki/File:Wrinkly_fingers.jpg",
                        "thumburl":"https://upload.wikimedia.org/test.jpg",
                        "extmetadata":{"LicenseShortName":{"value":"CC BY-NC 2.0"}}
                    }]}
                ]}}).encode()
        salida=io.StringIO()
        with patch.object(motor,"abrir_commons",return_value=Respuesta()), patch.object(motor,"descargar") as descargar, redirect_stdout(salida):
            self.assertIsNone(motor.buscar_foto("wrinkly fingers",("wrinkly fingers",),set()))
            descargar.assert_not_called()
        self.assertIn("titulo_sin_coincidencia",salida.getvalue())
        self.assertIn("licencia_o_fuente_no_admitida",salida.getvalue())

if __name__ == "__main__":
    unittest.main()
