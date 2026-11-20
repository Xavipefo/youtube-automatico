#!/usr/bin/env python3
"""DN-42: pruebas offline de rigor, limitación Wikimedia y visuales."""
import hashlib
import io
import json
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import commons_restricciones_dn42 as red
import generar_video_nebular as motor
import generar_portadas_neon_nebular as minis
import insertar_clips_nebular_base as visuales
from generar_guion_local import crear_prompt, validar_guion
from ilustraciones_termicas_dn42 import tarjeta_termica
from rigor_cientifico_dn42 import errores_especificos
from seleccion_visual_nebular import consulta_contextual


GUION_ERRONEO = (
    "Tu cuerpo emite calor sin necesidad de contacto. "
    "Es la radiación térmica, un tipo de onda electromagnética que sale de "
    "cualquier objeto con temperatura superior a cero absoluto. "
    "Las moléculas en movimiento generan vibraciones que se propagan como "
    "luz invisible, como el calor que sientes al acercarte a una estufa. "
    "Esta radiación viaja en línea recta y puede ser detectada por "
    "termómetros o cámaras infrarrojas. "
    "El efecto se siente más fuerte en días calurosos porque el calor del "
    "suelo o de las paredes se transmite directamente al aire."
)
GUION_BUENO = (
    "Tu cuerpo emite radiación térmica incluso sin tocar nada. "
    "Es energía electromagnética que emiten todos los objetos con temperatura "
    "superior al cero absoluto. A temperatura ambiente, una parte importante "
    "de esta emisión es infrarroja y no podemos verla directamente. "
    "Por eso una cámara infrarroja puede mostrar diferencias de emisión "
    "entre superficies. La radiación viaja también por el vacío, a "
    "diferencia de la convección y la conducción, que requieren materia. "
    "Son mecanismos diferentes de transferencia energética."
)


class TestDn42(unittest.TestCase):
    def test_guion_detecta_confusion_real(self):
        self.assertGreaterEqual(
            len(errores_especificos("Cómo funciona la radiación térmica", GUION_ERRONEO)), 1
        )
        with self.assertRaisesRegex(ValueError, "DN-42"):
            validar_guion(GUION_ERRONEO, "Cómo funciona la radiación térmica",
                          "dato_nebular")
        self.assertEqual(
            errores_especificos("Cómo funciona la radiación térmica", GUION_BUENO),
            []
        )
        self.assertTrue(
            validar_guion(GUION_BUENO, "Cómo funciona la radiación térmica",
                          "dato_nebular")
        )
        self.assertEqual(
            errores_especificos("Las orcas", GUION_ERRONEO), []
        )

    def test_prompt_rigor_solo_dato_nebular(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "dato_nebular" / "prompt.txt"
            p.parent.mkdir()
            p.write_text("Explica {tema}", encoding="utf-8")
            generado = crear_prompt("radiación térmica", p)
            self.assertIn("RIGOR DN-42", generado)
            self.assertIn("convección", generado)
            gen2 = crear_prompt("las orcas", p)
            self.assertNotIn("RIGOR DN-42", gen2)

    def test_reconoce_conceptos_en_ambos_montadores(self):
        categoria = motor.elegir_concepto("Cómo funciona la radiación térmica")
        self.assertIsNotNone(categoria)
        self.assertEqual(categoria[1], "termica")
        self.assertEqual(
            visuales.concepto("La radiación térmica es infrarroja")[0],
            "radiacion termica"
        )
        self.assertEqual(
            visuales.esquema("La radiación térmica llega sin contacto")[0],
            "termica"
        )
        self.assertIsNotNone(
            consulta_contextual("El cuerpo emite radiación térmica", "")
        )
        plan = motor.plan_de_escenas("radiación térmica",
             "El cuerpo emite radiación térmica. La cámara infrarroja "
             "permite detectar sus efectos.", 14.0)
        self.assertTrue(all(x["clave"] == "termica" for x in plan))

    def test_esquemas_y_miniaturas_distintos(self):
        planos = [tarjeta_termica(i) for i in range(3)]
        digests = [
            hashlib.sha256(p.tobytes()).hexdigest()
            for p in planos
        ]
        self.assertEqual(len(set(digests)), 3)
        self.assertTrue(all(x.size == (540, 590) for x in planos))
        portadas = [
            minis.fondo_original(
                (1080, 1920), "radiación térmica", i, minis.PALETAS[i]
            )
            for i in range(3)
        ]
        self.assertEqual(len(set(
            hashlib.sha256(x.tobytes()).hexdigest() for x in portadas
        )), 3)

    def test_ratelimit_429_y_no_reintenta(self):
        antiguo_next, antiguo_block = red._Siguiente, red._Bloqueado
        self.addCleanup(setattr, red, "_Siguiente", antiguo_next)
        self.addCleanup(setattr, red, "_Bloqueado", antiguo_block)
        red._Siguiente = 0
        red._Bloqueado = 0
        peticion = urllib.request.Request(
            "https://commons.wikimedia.org/w/api.php?action=query"
        )
        error = urllib.error.HTTPError(
            peticion.full_url, 429, "Too many requests",
            {"Retry-After": "120"}, io.BytesIO(b"")
        )
        with patch.object(red.urllib.request, "urlopen", side_effect=error) as buscar:
            with self.assertRaises(red.CommonsEnfriamiento):
                red.abrir(peticion)
            with self.assertRaises(red.CommonsEnfriamiento):
                red.abrir(peticion)
            self.assertEqual(buscar.call_count, 1)
            self.assertTrue(red.estado()["bloqueado"])


if __name__ == "__main__":
    unittest.main()
