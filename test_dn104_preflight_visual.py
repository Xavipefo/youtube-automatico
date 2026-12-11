"""DN-104: regresiones sin red, sin voz, sin render ni subidas."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import montar_imagenes_dn45 as visual
import preparacion_visual_dn45 as previo


def foto(numero, tema="fossil"):
    return {
        "imagen": Image.new("RGB", (560, 720), "navy"),
        "atribucion": {
            "titulo": f"File:Marine fossil specimen {numero}.jpg",
            "fuente": f"https://commons.wikimedia.org/wiki/File:Marine_fossil_{numero}.jpg",
            "licencia": "CC BY 4.0", "autor": "Museo de pruebas",
            "licencia_url": "https://creativecommons.org/licenses/by/4.0/",
        },
        "consulta": "marine fossil",
        "pistas": ["fossil"],
    }


class PreflightDN104(unittest.TestCase):
    def setUp(self):
        self.tema = "Qué revelan los fósiles sobre antiguos océanos"
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        patches = [
            patch.dict(os.environ, {"BV113_ACTIVO":"0"}),
            patch.object(previo, "CACHE", base / "cache"),
            patch.object(previo, "MANIFEST", base / "cache" / "manifest.json"),
            patch.object(previo, "INFORME", base / "informe.json"),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_temas_fallidos_se_omiten_solo_en_esta_ejecucion(self):
        with patch.object(previo, "candidatos", return_value=[
            "Tema sin fotos", self.tema,
        ]), patch.object(visual, "buscar_banco", side_effect=[
            RuntimeError("no hay consultas"),
            ([foto(0), foto(1), foto(2)], []),
        ]), patch.dict(os.environ, {"GITHUB_ENV": str(Path(self.temp.name)/"env")}):
            self.assertEqual(previo.preparar(), self.tema)
        informe = json.loads(previo.INFORME.read_text(encoding="utf-8"))
        self.assertEqual(informe["intentos"][0]["estado"], "sin_cobertura")
        self.assertEqual(informe["seleccionado"], self.tema)
        self.assertEqual(len(previo.cargar(self.tema)), 3)
        self.assertIn("DN_PREFLIGHT_TEMA="+self.tema,
                      (Path(self.temp.name)/"env").read_text(encoding="utf-8"))

    def test_tema_explicito_no_se_sustituye(self):
        with patch.object(previo, "candidatos", return_value=[self.tema]) as seleccion, \
             patch.object(visual, "buscar_banco", side_effect=RuntimeError("sin fotos")):
            with self.assertRaisesRegex(RuntimeError, "se detiene antes"):
                previo.preparar(self.tema)
        seleccion.assert_called_once_with(self.tema, 5)
        informe = json.loads(previo.INFORME.read_text(encoding="utf-8"))
        self.assertIsNone(informe["seleccionado"])

    def test_integridad_y_vinculacion_a_tema(self):
        previo.guardar(self.tema, [foto(0), foto(1), foto(2)])
        self.assertIsNone(previo.cargar("Otro tema"))
        self.assertEqual(len(previo.cargar(self.tema)), 3)
        (previo.CACHE/"dn45_preflight_00.png").write_bytes(b"manipulada")
        with self.assertRaisesRegex(RuntimeError, "modificada"):
            previo.cargar(self.tema)

    def test_reutilizacion_entre_ejecuciones_sin_red(self):
        previo.guardar(self.tema, [foto(0), foto(1), foto(2)])
        with patch.object(previo, "candidatos", return_value=[self.tema]), \
             patch.object(visual, "buscar_banco", side_effect=AssertionError("No debería consultar Commons")):
            self.assertEqual(previo.preparar(self.tema), self.tema)
        informe=json.loads(previo.INFORME.read_text(encoding="utf-8"))
        self.assertEqual(informe["intentos"][0]["estado"], "reutilizado")

    def test_caducidad_del_banco_obliga_a_revalidar(self):
        previo.guardar(self.tema, [foto(0), foto(1), foto(2)])
        datos=json.loads(previo.MANIFEST.read_text(encoding="utf-8"))
        datos["verificado_utc"]="2020-01-01T00:00:00+00:00"
        previo.MANIFEST.write_text(json.dumps(datos),encoding="utf-8")
        self.assertIsNone(previo.cargar(self.tema))

    def test_no_acepta_misma_fuente_dos_veces(self):
        fotos = [foto(0), foto(1), foto(2)]
        fotos[1]["atribucion"]["fuente"] = fotos[0]["atribucion"]["fuente"]
        previo.guardar(self.tema, fotos)
        with self.assertRaisesRegex(RuntimeError, "metadatos"):
            previo.cargar(self.tema)

    def test_los_dos_temas_fallidos_tienen_busquedas_concretas(self):
        a=visual.plan_busquedas(self.tema)
        b=visual.plan_busquedas("Por qué la luz blanca contiene diferentes colores")
        self.assertGreaterEqual(len(a), 6)
        self.assertGreaterEqual(len(b), 6)
        self.assertTrue(any("fossil" in c.lower() for c,p in a))
        self.assertTrue(any("prism" in c.lower() for c,p in b))
        self.assertEqual(b[0][0], "File:Dispersion of White Light Through a Prism.jpg")
        self.assertTrue(all(c.startswith("File:") for c,p in b[:7]))
        self.assertTrue(all(p for c,p in a+b))
        self.assertFalse(any(c in ("science","ocean","laboratory") for c,p in a+b))


if __name__ == "__main__":
    unittest.main()
