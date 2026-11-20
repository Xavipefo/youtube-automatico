"""DN/AB-41: pruebas sin descargas de modelos ni publicaciones.

Protege las restricciones editoriales existentes, comprueba el ritmo visual
y genera miniaturas AB con imágenes sintéticas locales.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import generar_guion_local as guiones
import generar_video_nebular_dn377 as ritmo
import generar_guion_alerta_resistente as alerta
import insertar_visuales_alerta as visual_alerta
import insertar_clips_nebular_base as visual_nebular
import portadas_neon_alerta_ab41 as portadas


class Ritmo41(unittest.TestCase):
    def test_dato_mas_planos_sin_duplicar_audio(self):
        pruebas = [(18, 2.65), (30, 2.95), (55, 3.25), (90, 3.55)]
        for duracion, intervalo in pruebas:
            self.assertEqual(ritmo.elegir_intervalo(duracion), intervalo)
            self.assertLess(intervalo, 4.3)
        with self.assertRaises(ValueError):
            ritmo.elegir_intervalo(0)

    def test_instrucciones_dato_sin_alterar_otros_canales(self):
        with tempfile.TemporaryDirectory() as temp:
            t = Path(temp)
            carpeta = t / "dato_nebular"
            carpeta.mkdir()
            prompt = carpeta / "prompt.txt"
            prompt.write_text("Habla sobre {tema}", encoding="utf-8")
            resultado = guiones.crear_prompt("agujeros negros", prompt)
            self.assertIn("DN-41 RETENCIÓN", resultado)
            self.assertIn("sin cifras", resultado)

    def test_instrucciones_alerta_especificas(self):
        with tempfile.TemporaryDirectory() as temp:
            t = Path(temp) / "alerta_binaria"
            t.mkdir()
            plantilla = t / "prompt.txt"
            plantilla.write_text("Cuenta {tema}", encoding="utf-8")
            resultado = alerta.crear_prompt_mejorado(
                "cómo revisar una red wifi", plantilla
            )
            self.assertIn("AB-41 RETENCIÓN", resultado)
            self.assertIn("7 frases", resultado)
            self.assertNotIn("DN-41", resultado)

    def test_limites_y_montaje_anterior_conservado(self):
        self.assertEqual(visual_alerta.MAX_ESCENAS, 4)
        guion = (
            "Si recibes un SMS sospechoso de tu banco comprueba el origen. "
            "Nunca compartas tus claves con quien te llame por teléfono. "
            "Consulta el sitio oficial antes de responder."
        )
        plan, categoria, _ = visual_alerta.planificar(
            guion, "SMS sospechoso de un banco", 24.0
        )
        self.assertLessEqual(len(plan), 4)
        self.assertTrue(all(0 < x["duracion"] <= 2.85 for x in plan))
        self.assertTrue(hasattr(visual_nebular, "planificar"))

    def test_miniaturas_conservan_canal_y_titulo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            videos, guiones = root / "videos", root / "guiones"
            videos.mkdir()
            guiones.mkdir()
            tema = "Cómo reconocer mensajes SMS sospechosos"
            titulo = "Cómo detectar mensajes SMS sospechosos"
            (guiones / "tema_actual.txt").write_text(tema, encoding="utf-8")
            (guiones / "titulo.txt").write_text(titulo, encoding="utf-8")
            (videos / "informe_miniatura_alerta.json").write_text(
                json.dumps({
                    "canal": "alerta_binaria", "fase": "AB-34.5",
                    "tema": tema, "titulo": titulo,
                    "categoria": "sms", "miniatura_principal": "SMS SOSPECHOSO",
                    "miniatura_apoyo": "REVISA EL REMITENTE",
                }), encoding="utf-8"
            )
            Image.new("RGB", (1080, 1920), (10, 30, 65)).save(
                videos / "miniatura.jpg", "JPEG"
            )
            antes = (videos / "miniatura.jpg").read_bytes()
            reporte = portadas.generar(videos=videos, guiones=guiones)
            self.assertEqual(reporte["version"], "AB-41")
            self.assertEqual((videos / "miniatura.jpg").read_bytes(), antes)
            nombres = (
                "miniatura.jpg", "miniatura_alternativa_2.jpg",
                "miniatura_alternativa_3.jpg", "comparativa_portadas_ab41.jpg",
            )
            for nombre in nombres:
                ruta = videos / nombre
                self.assertTrue(ruta.is_file(), nombre)
                self.assertLess(ruta.stat().st_size, 2 * 1024 * 1024)
                with Image.open(ruta) as imagen:
                    self.assertEqual(imagen.format, "JPEG")
                    if nombre != "comparativa_portadas_ab41.jpg":
                        self.assertEqual(imagen.size, (1080, 1920))
            self.assertTrue((videos / "informe_portadas_ab41.json").is_file())

    def test_rechaza_miniatura_desconectada_del_tema(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "videos").mkdir()
            (root / "guiones").mkdir()
            (root / "guiones" / "tema_actual.txt").write_text("tema real")
            (root / "guiones" / "titulo.txt").write_text("título real")
            (root / "videos" / "informe_miniatura_alerta.json").write_text(
                json.dumps({
                    "canal": "alerta_binaria", "fase": "AB-34.5",
                    "tema": "otro tema", "titulo": "título real",
                }), encoding="utf-8"
            )
            with self.assertRaises(RuntimeError):
                portadas.generar(root / "videos", root / "guiones")


if __name__ == "__main__":
    unittest.main()
