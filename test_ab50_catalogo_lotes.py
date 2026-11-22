"""AB-50: la generación manual y los lotes usan el mismo catálogo revisado."""
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from generar_guion_local import seleccionar_tema, RUTA_TEMAS_REVISADOS_ALERTA
from lanzar_lotes_privados import planificar

BASE=Path(__file__).resolve().parent


class TemasRevisadosAB50(unittest.TestCase):
    def test_lote_selecciona_tema_admitido_en_el_generador(self):
        temas=json.loads((BASE/"canales/alerta_binaria/temas.json").read_text(encoding="utf-8"))
        elegido=planificar("alerta_binaria","short",1)["temas"][0]
        with patch.dict(os.environ,{"AB_TEMA_PRUEBA":elegido}):
            self.assertEqual(seleccionar_tema(temas,[],"alerta_binaria"),elegido)

    def test_titulo_revisado_autorizado_y_tema_inventado_rechazado(self):
        temas=json.loads((BASE/"canales/alerta_binaria/temas.json").read_text(encoding="utf-8"))
        revisados=json.loads(RUTA_TEMAS_REVISADOS_ALERTA.read_text(encoding="utf-8"))
        self.assertGreater(len(revisados),20)
        with patch.dict(os.environ,{"AB_TEMA_PRUEBA":revisados[0]}):
            self.assertEqual(seleccionar_tema(temas,[],"alerta_binaria"),revisados[0])
        with patch.dict(os.environ,{"AB_TEMA_PRUEBA":"Tema inventado que no está en el catálogo"}):
            with self.assertRaisesRegex(ValueError,"fuera"):
                seleccionar_tema(temas,[],"alerta_binaria")


if __name__=="__main__":
    unittest.main()
