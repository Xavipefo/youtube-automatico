"""DN-101: selección de fotografías astronómicas con pruebas sin red."""
import unittest
from unittest.mock import patch

from PIL import Image

import montar_imagenes_dn45 as visual


GEOMETRIA = "Por qué la geometría del espacio puede curvarse"
AGUJERO = "Qué le ocurre a la luz cerca de un agujero negro"
FOTOGRAFIA = "Qué vemos realmente en una fotografía de un agujero negro"


class FotografiasAbstractasDN101(unittest.TestCase):
    def test_curvatura_tiene_consultas_reales_no_genericas(self):
        plan = visual.plan_busquedas(GEOMETRIA)
        self.assertEqual(len(plan), 9)
        self.assertTrue(plan[0][0].startswith("File:"))
        texto = " ".join(x for x, _ in plan).lower()
        self.assertIn("gravitational lensing", texto)
        self.assertIn("einstein ring", texto)
        self.assertIn("abell 1689", texto)
        self.assertFalse(any("ocean" in c.lower() for c, _ in plan))
        self.assertTrue(all(p for _, p in plan))

    def test_aliases_y_otros_dos_temas_abstractos(self):
        for tema in (
            GEOMETRIA, "Curvatura del espacio-tiempo",
            "Cómo funciona una lente gravitacional",
            "Qué explica la relatividad general",
        ):
            with self.subTest(tema=tema):
                consultas = visual.plan_busquedas(tema)
                self.assertIn("gravitational", consultas[0][0].lower())
        for tema in (AGUJERO, FOTOGRAFIA):
            with self.subTest(tema=tema):
                consultas = visual.plan_busquedas(tema)
                self.assertTrue(consultas[0][0].startswith("File:"))
                self.assertIn("black hole", consultas[0][0].lower())

    def test_rechazar_imagenes_que_no_son_evidencia_cientifica(self):
        self.assertFalse(visual.validar_titulo(
            GEOMETRIA, "File:A random ocean sunset.jpg", ("gravitational lensing",)
        ))
        self.assertFalse(visual.validar_titulo(
            GEOMETRIA, "File:Einstein ring movie poster.jpg", ("einstein ring",)
        ))
        self.assertTrue(visual.validar_titulo(
            GEOMETRIA, "File:Abell 1689 Gravitational Lensing.jpg",
            ("gravitational lensing",)
        ))

    def test_banco_acepta_solo_fotos_unicas_con_metadatos(self):
        def buscar(consulta, pistas, usadas):
            titulo = consulta.removeprefix("File:")
            url = "https://commons.wikimedia.org/wiki/File:" + titulo.replace(" ", "_")
            if url in usadas:
                return None
            return Image.new("RGB", (850, 700), "navy"), {
                "titulo": titulo,
                "autor": "Observatorio astronómico",
                "licencia": "CC BY 4.0",
                "fuente": url,
            }
        with patch.object(visual, "estado_commons", return_value={"bloqueado": False}):
            fotos, avisos = visual.buscar_banco(GEOMETRIA, "", buscar=buscar)
        self.assertGreaterEqual(len(fotos), 3)
        self.assertLessEqual(len(fotos), 6)
        self.assertEqual(
            len({f["atribucion"]["fuente"] for f in fotos}), len(fotos)
        )
        self.assertTrue(all(
            visual.validar_titulo(
                GEOMETRIA, f["atribucion"]["titulo"], f["pistas"]
            ) for f in fotos
        ))

    def test_bloquear_video_sin_tres_imagenes_relevantes(self):
        def no_encontrado(consulta, pistas, usadas):
            return None
        with patch.object(visual, "estado_commons", return_value={"bloqueado": False}):
            with self.assertRaisesRegex(RuntimeError, "fotografías verificadas"):
                visual.buscar_banco(GEOMETRIA, "", buscar=no_encontrado)


if __name__ == "__main__":
    unittest.main()
