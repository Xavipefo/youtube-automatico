"""Validaciones de seguridad y bancos para Shorts AB de 4-10 enero 2027."""
import json
import unittest
from pathlib import Path

from producir_enero_ab_2027 import validar_plan
from imagenes_tematicas_alerta_ab42 import PERFILES, tema_categoria
from imagenes_commons_alerta_ab43 import BUSQUEDAS
from categorias_commons_alerta_ab43 import CATEGORIAS, PALABRAS_VISUALES, titulo_pertinente


class TestABenero2027(unittest.TestCase):
    def test_solo_18_pendientes_tras_primera_solicitud(self):
        temas = validar_plan()
        self.assertEqual(len(temas), 18)
        self.assertEqual(len(set(temas)), 18)
        self.assertFalse(any("CES 2027" in tema for tema in temas))
        self.assertFalse(any("cámara inteligente" in tema for tema in temas))

    def test_todos_los_temas_tienen_categoria_y_banco(self):
        plan = json.loads(Path("planes/manifest_short_2027_01_04_10.json").read_text(encoding="utf-8"))
        ab = [s for s in plan["slots"] if s["canal"] == "alerta_binaria"
              and s["estado"] == "pendiente_preflight"]
        self.assertEqual(len(ab), 19)
        for s in ab:
            with self.subTest(tema=s["tema"]):
                categoria = tema_categoria(s["tema"])
                self.assertIn(categoria, PERFILES)
                self.assertIn(categoria, BUSQUEDAS)
                self.assertIn(categoria, CATEGORIAS)
                self.assertIn(categoria, PALABRAS_VISUALES)
                self.assertGreaterEqual(len(PERFILES[categoria]), 4)
                self.assertGreaterEqual(len(BUSQUEDAS[categoria]), 4)

    def test_recursos_explicitos_y_fotos_pertinentes(self):
        ejemplos = {
            "camaras": "IP security camera on wall",
            "juguetes": "Electronic robot toy",
            "consolas": "Nintendo Switch console",
            "llaves": "FIDO USB security key",
            "robots": "Roomba robotic vacuum cleaner",
            "relojes": "Smartwatch on wrist",
        }
        for categoria, titulo in ejemplos.items():
            with self.subTest(categoria=categoria):
                self.assertTrue(titulo_pertinente(categoria,titulo))
                self.assertFalse(titulo_pertinente(categoria,"Landscape sunset and holiday photo"))

    def test_sin_activacion_publica_o_comercial(self):
        plan = json.loads(Path("planes/manifest_short_2027_01_04_10.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["privacidad"], "private")
        self.assertIs(plan["publicacion_automatica"], False)
        self.assertIs(plan["publicidad"], False)
        self.assertIs(plan["afiliacion"], False)
        config = json.loads(Path("canales/alerta_binaria/config.json").read_text(encoding="utf-8"))
        self.assertIs(config["publicacion_habilitada"], False)
        self.assertIn("ACTIVAR_INSTAGRAM = False", Path("publicar_redes.py").read_text(encoding="utf-8"))
        self.assertIn("'privacyStatus': 'private'", Path("subir_youtube.py").read_text(encoding="utf-8"))


    def test_respaldo_juguetes_conectados_sin_plantillas(self):
        import generar_guion_alerta_resistente as ab
        tema="Cómo proteger los datos de los niños en juguetes conectados"
        texto=ab.respaldo_especifico(tema)
        self.assertIsNotNone(texto)
        self.assertTrue(70 <= len(texto.split()) <= 100)
        self.assertTrue(ab.candidato_valido(tema,texto))
        self.assertEqual(len(ab.dividir_frases(texto)),7)
        from unittest.mock import patch
        with patch.object(ab,"VALIDO_ORIGINAL",side_effect=RuntimeError(
                "No se consiguió generar un guion válido tras 4 intentos")):
            self.assertEqual(ab.generar_guion_valido_resistente(
                tema,"","alerta_binaria",ab.original.FRASES["alerta_binaria"][0]),texto)

    def test_respaldos_errores_enero(self):
        import generar_guion_alerta_resistente as ab
        for tema in ["Cinco ajustes de seguridad para tu nuevo móvil de Reyes","Qué debes borrar antes de devolver un dispositivo electrónico","Cómo detectar extensiones de navegador que recopilan demasiados datos","Cómo comprobar los permisos de una aplicación de teclado"]:
            with self.subTest(tema=tema):
                texto=ab.respaldo_especifico(tema)
                self.assertIsNotNone(texto)
                self.assertTrue(70 <= len(texto.split()) <= 100)
                self.assertTrue(ab.candidato_valido(tema,texto))
                self.assertEqual(len(ab.dividir_frases(texto)),7)

if __name__ == "__main__":
    unittest.main()
