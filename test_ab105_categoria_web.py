"""AB-105: clasificación y fallos seguros sin conexiones ni subidas."""
import unittest
from unittest.mock import patch

import imagenes_tematicas_alerta_ab42 as visual
import imagenes_commons_alerta_ab43 as commons

TEMA = "Cómo reconocer una página que imita la web de tu banco"

class CategoriasAB105(unittest.TestCase):
    def test_pagina_bancaria_falsa_tiene_banco_visual_pertinente(self):
        self.assertEqual(visual.tema_categoria(TEMA), "enlaces")
        categoria, consultas = visual.consultas(TEMA)
        self.assertEqual(categoria, "enlaces")
        self.assertGreaterEqual(len(consultas), 4)
        self.assertIn(categoria, commons.BUSQUEDAS)
    def test_clasificador_preexistente_no_recibe_temas_cubiertos(self):
        with patch("generar_presentacion.ab_clasificar",side_effect=AssertionError("No debería consultarse")):
            self.assertEqual(visual.tema_categoria(TEMA), "enlaces")
    def test_categoria_nula_se_rechaza_con_error_explicito(self):
        with self.assertRaisesRegex(RuntimeError, "categoría recibida: None"):
            commons.obtener("Tema sin clasificar", None)
    def test_no_asigna_imagenes_no_relacionadas(self):
        from categorias_commons_alerta_ab43 import titulo_pertinente
        self.assertTrue(titulo_pertinente("enlaces","File:Laptop internet browser photograph.jpg"))
        self.assertFalse(titulo_pertinente("enlaces","File:Sunset ocean beach photograph.jpg"))

if __name__=="__main__":
    unittest.main()
