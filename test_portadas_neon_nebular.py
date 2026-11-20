#!/usr/bin/env python3
"""Pruebas de DN-40 sin red, FFmpeg ni publicación."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import generar_portadas_neon_nebular as dn


class PortadasDN40(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.short = self.raiz / "videos"
        self.work = self.raiz / "videos_largos" / "trabajo"
        (self.raiz / "guiones").mkdir()
        self.short.mkdir()
        (self.work / "imagenes").mkdir(parents=True)
        self.patches = [
            patch.object(dn, "BASE", self.raiz),
            patch.object(dn, "SHORT", self.short),
            patch.object(dn, "WORK", self.work),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def _image(self, ruta):
        Image.new("RGB", (800, 1200), (45, 90, 135)).save(ruta, "JPEG")

    def _check_variantes(self, carpeta, formato):
        sizes = (1080, 1920) if formato == "short" else (1280, 720)
        for nombre in ("miniatura.jpg", "miniatura_alternativa_2.jpg",
                       "miniatura_alternativa_3.jpg"):
            ruta = carpeta / nombre
            self.assertTrue(ruta.is_file(), nombre)
            self.assertLess(ruta.stat().st_size, 2*1024*1024)
            with Image.open(ruta) as im:
                self.assertEqual(im.size, sizes)
                self.assertEqual(im.format, "JPEG")
        self.assertTrue((carpeta / "comparativa_portadas_dn40.jpg").is_file())
        rep = json.loads((carpeta / "informe_portadas_dn40.json").read_text())
        self.assertEqual([x["opcion"] for x in rep["variantes"]], ["A", "B", "C"])
        self.assertTrue(all(1 <= len(x["texto"].split()) <= 5 for x in rep["variantes"]))

    def test_short_con_fotografia_acreditada(self):
        self._image(self.short / "portada_fuente_dn40.jpg")
        (self.raiz / "guiones"/ "tema_actual.txt").write_text(
            "Cómo se estudia el cerebro", encoding="utf-8")
        (self.raiz / "guiones"/ "titulo.txt").write_text(
            "Cómo investigamos el cerebro", encoding="utf-8")
        (self.short / "informe_clips_nebular.json").write_text(json.dumps({
            "canal": "dato_nebular",
            "imagen_portada_dn40": {
                "fuente": "https://commons.wikimedia.org/wiki/File:Brain.jpg",
                "licencia": "CC BY 4.0",
                "titulo": "File:Brain.jpg",
            }
        }), encoding="utf-8")
        rep = dn.generar("short")
        self.assertEqual(rep["imagen_principal"]["tipo"], "fotografia_ya_incorporada")
        self._check_variantes(self.short, "short")

    def test_short_sin_foto_tiene_respaldo(self):
        (self.raiz / "guiones"/ "tema_actual.txt").write_text(
            "Cómo funcionan las orcas", encoding="utf-8")
        (self.raiz / "guiones"/ "titulo.txt").write_text(
            "El comportamiento de las orcas", encoding="utf-8")
        rep = dn.generar("short")
        self.assertEqual(rep["imagen_principal"]["tipo"], "arte_original")
        self._check_variantes(self.short, "short")

    def test_documental_foto_con_creditos(self):
        self._image(self.work / "imagenes" / "commons_00.jpg")
        (self.work / "tema.json").write_text(json.dumps({
            "id": "agujeros-negros", "tema": "Agujeros negros",
            "enfoque": "Fotografiar un agujero negro",
        }), encoding="utf-8")
        (self.work / "presentacion.json").write_text(json.dumps({
            "canal": "dato_nebular", "tema_id": "agujeros-negros",
            "titulo_principal": "Agujeros negros y la ciencia",
        }), encoding="utf-8")
        (self.work / "plan_visual.json").write_text(json.dumps({
            "escenas": [{"origen": "commons", "archivo": "imagenes/commons_00.jpg"}],
            "fotografias": [{
                "archivo": "commons_00.jpg", "titulo": "Black hole M87",
                "fuente": "https://commons.wikimedia.org/wiki/File:Black_hole_M87.jpg",
                "licencia": "CC BY 4.0", "busqueda": "black hole",
            }],
        }), encoding="utf-8")
        rep = dn.generar("largo")
        self.assertEqual(rep["imagen_principal"]["tipo"],
                         "commons_verificada_en_montaje")
        self._check_variantes(self.work, "largo")

    def test_etiquetas_no_inventan_hechos(self):
        etiquetas = dn.rotulos_short("Cómo funciona el hormigón",
                                   "Cómo funciona el hormigón")
        self.assertEqual(len(etiquetas), 3)
        self.assertEqual(len(set(etiquetas)), 3)
        self.assertTrue(all(len(x.split()) <= 5 for x in etiquetas))


if __name__ == "__main__":
    unittest.main()
