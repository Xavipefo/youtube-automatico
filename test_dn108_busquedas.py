"""DN-108: cobertura de consultas de los 21 temas de la semana, sin red."""
import unittest
from unittest.mock import patch
from montar_imagenes_dn45 import plan_busquedas, validar_titulo

TEMAS = [
    "Cómo detecta la lengua diferentes sabores",
    "Cómo respira una ballena mientras duerme",
    "Qué secretos guardan los núcleos de hielo",
    "Cómo se detecta un planeta fuera del Sistema Solar",
    "Qué tiene de sorprendente el cerebro",
    "Qué tienen de sorprendente los calamares gigantes",
    "Cómo aprovechan la energía las mareas",
    "Por qué un eclipse solar no ocurre todos los meses",
    "Cómo recupera el cerebro recuerdos olvidados",
    "Cómo se estudian los pulpos",
    "Qué es una estrella de neutrones y cómo se detecta",
    "Qué tiene de sorprendente la piel",
    "Cómo se estudian las tormentas de otros planetas",
    "Qué revela el color de una estrella",
    "Qué tiene de sorprendente el hielo",
    "Cómo consigue una planta seguir la luz",
    "Por qué vemos un lápiz torcido dentro del agua",
    "Qué puede revelar una gota de agua al microscopio",
    "Cómo se comprime la información de una fotografía",
    "Por qué algunas semillas necesitan fuego para germinar",
    "Por qué algunos olores despiertan recuerdos"
]

class DN108(unittest.TestCase):
    def test_todos_tienen_consultas_offline(self):
        with patch("consultas_generales_dn45.consultas_genericas", side_effect=AssertionError("Dependencia de Wikipedia")):
            for tema in TEMAS:
                with self.subTest(tema=tema):
                    plan = plan_busquedas(tema)
                    self.assertGreaterEqual(len(plan), 3)
                    self.assertTrue(all(q and p for q, p in plan))
                    for titulo in ("File:Movie poster.jpg", "File:Football advertisement.jpg", "File:Ocean landscape.jpg"):
                        self.assertFalse(any(validar_titulo(tema, titulo, p) for q,p in plan))

if __name__ == "__main__":
    unittest.main()
