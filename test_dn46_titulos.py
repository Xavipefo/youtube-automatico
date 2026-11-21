"""DN-46: regresiones de títulos, sin IA, red ni YouTube."""
import unittest

from optimizar_titulos_nebular_dn373 import (
    evaluar, reparar_concordancia, respaldar_tema, seleccionar
)


class TitulosDN46(unittest.TestCase):
    def test_corrige_concordancia_del_historial(self):
        ejemplos = {
            "Cómo funciona los satélites de comunicaciones":
                "¿Cómo funcionan los satélites de comunicaciones?",
            "Qué tiene de sorprendente los fósiles":
                "¿Qué tienen de sorprendente los fósiles?",
            "Cómo se estudia las hormigas":
                "¿Cómo se estudian las hormigas?",
            "Cómo se estudian el magnetismo":
                "¿Cómo se estudia el magnetismo?",
        }
        for entrada, esperado in ejemplos.items():
            with self.subTest(entrada=entrada):
                self.assertEqual(respaldar_tema(entrada), esperado)

    def test_no_cambia_titulos_correctos_o_cifras(self):
        for titulo in (
            "¿Cómo funcionan los telescopios?",
            "¿Qué tienen de sorprendente las nebulosas?",
            "¿Cómo funciona el magnetismo?",
            "¿Por qué vemos la Luna desde la Tierra?",
        ):
            self.assertEqual(reparar_concordancia(titulo), titulo)

    def test_rechaza_candidato_incorrecto_y_puede_recurrir_al_tema(self):
        tema = "Cómo funciona los satélites de comunicaciones"
        guion = (
            "Los satélites de comunicaciones reciben señales y "
            "las transmiten mediante antenas."
        )
        nota, motivo = evaluar(
            "¿Cómo funciona los satélites de comunicaciones?", tema, guion
        )
        self.assertIsNone(nota)
        self.assertIn("concordancia", motivo)
        resultado, _, _ = seleccionar(
            tema, guion,
            "¿Cómo funciona los satélites de comunicaciones?", []
        )
        self.assertEqual(
            resultado, "¿Cómo funcionan los satélites de comunicaciones?"
        )


if __name__ == "__main__":
    unittest.main()
