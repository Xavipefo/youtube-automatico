import unittest
from unittest.mock import patch
import generar_guion_alerta_resistente as ab

TEMAS = (
    "Cómo reconocer una falsa alerta de virus en el navegador",
    "Cómo detectar una estafa mediante un falso alquiler de vivienda",
    "Cómo reconocer una estafa con reservas de hoteles para fin de año",
    "Cómo detectar enlaces peligrosos en felicitaciones de Año Nuevo",
    "Cinco propósitos de ciberseguridad para empezar bien 2027",
    "Cómo detectar falsas aplicaciones para cumplir tus propósitos de Año Nuevo",
    "Cómo detectar una aplicación falsa de seguimiento de paquetes",
    "Cómo evitar que alguien tome el control de tu número de teléfono mediante SIM swapping",
    "Cómo proteger tus fotografías y documentos con copias de seguridad cifradas",
    "Cómo detectar una aplicación falsa para gestionar tus inversiones",
    "Cómo detectar una oferta falsa en una tienda online",
    "Qué hacer si alguien te pide un código de verificación",
    "Cómo reconocer una encuesta que exige datos para entregar un regalo",
    "Cómo reconocer un enlace de pago dentro de una conversación de compraventa",
    "Qué hacer si una copia de seguridad no se puede restaurar",
)

class AB87(unittest.TestCase):
    def test_respaldos(self):
        for tema in TEMAS:
            with self.subTest(tema=tema):
                guion = ab.respaldo_especifico(tema)
                self.assertIsNotNone(guion)
                self.assertTrue(ab.candidato_valido(tema, guion))
                self.assertTrue(70 <= len(guion.split()) <= 100)

    def test_agotamiento(self):
        with patch.object(ab, "VALIDO_ORIGINAL", side_effect=RuntimeError("No se consiguió generar un guion válido")):
            for tema in TEMAS:
                with self.subTest(tema=tema):
                    self.assertEqual(ab.generar_guion_valido_resistente(tema, "", "alerta_binaria", ab.original.FRASES["alerta_binaria"][0]), ab.respaldo_especifico(tema))
            with self.assertRaises(RuntimeError):
                ab.generar_guion_valido_resistente("Tema ajeno de prueba", "", "alerta_binaria")

    def test_error_tecnico_no_oculto(self):
        with patch.object(ab, "VALIDO_ORIGINAL", side_effect=RuntimeError("Fallo al generar el guion")):
            with self.assertRaises(RuntimeError):
                ab.generar_guion_valido_resistente(TEMAS[0], "", "alerta_binaria")
