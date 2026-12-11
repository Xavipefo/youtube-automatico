import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import preflight_visual_ab80 as p

class AB80(unittest.TestCase):
    def test_mismos_archivos_y_tema(self):
        tema="Cómo detectar un SMS falso del banco"
        fotos=[{"imagen":Image.new("RGB",(500,700),"blue"),"id":i,"titulo":"Smartphone "+str(i),"autor":"Autor",
            "fuente":f"https://commons.wikimedia.org/wiki/File:Smartphone_{i}.jpg",
            "consulta":"smartphone","licencia":"CC BY 4.0","licencia_url":"https://creativecommons.org/licenses/by/4.0/",
            "proveedor":"commons","categoria":"sms_banco"} for i in range(4)]
        with tempfile.TemporaryDirectory() as d, patch.object(p,"CACHE",Path(d)), patch.object(p,"MANIFEST",Path(d)/"manifest.json"):
            p.guardar(tema,fotos,[])
            self.assertEqual(len(p.cargar(tema)[0]),4)
            with self.assertRaises(RuntimeError):
                p.cargar("Otro tema")
            (Path(d)/"ab80_00.png").write_bytes(b"modificada")
            with self.assertRaisesRegex(RuntimeError,"modificada"):
                p.cargar(tema)
