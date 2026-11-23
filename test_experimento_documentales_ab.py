"""AB-90: pruebas de tres títulos y tres miniaturas, sin subir vídeos."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

import experimento_documentales_ab as ab90
import generar_documental_alerta as ab


class PruebasAB90(unittest.TestCase):
    def test_tres_titulos_especificos_para_todo_el_catalogo(self):
        catalogo=ab.leer(ab.CATALOGO)
        self.assertGreaterEqual(len(catalogo),20)
        for tema in catalogo:
            with self.subTest(tema=tema["id"]):
                pares=ab90.opciones(tema)
                self.assertEqual(len(pares),3)
                self.assertEqual(pares[0][0],tema["tema"])
                self.assertEqual(len({t.casefold() for t,_ in pares}),3)
                self.assertEqual(len({r for _,r in pares}),3)
                self.assertTrue(all(16<=len(t)<=100 for t,_ in pares))

    def test_tres_imagenes_titulos_y_comparativa_sin_publicacion(self):
        tema=ab.leer(ab.CATALOGO)[0]
        with tempfile.TemporaryDirectory() as temporal:
            path=Path(temporal)
            fotos=[{"imagen":Image.new("RGB",(1280,720),
                (45+i*30,80+i*22,155+i*15))} for i in range(3)]
            with patch.object(ab,"TRABAJO",path):
                rutas=ab.crear_presentacion(tema,fotos,[],[40]*7)
            self.assertEqual(len(rutas),3)
            paquete=ab90.validar_paquete(path)
            self.assertEqual(paquete["tema_id"],tema["id"])
            self.assertEqual(len(paquete["variantes"]),3)
            self.assertTrue((path/"titulos_alternativos.txt").exists())
            with Image.open(path/"comparativa_3_miniaturas.jpg") as im:
                self.assertEqual(im.size,(960,810))
            for i in (1,2,3):
                ruta=path/("titulo.txt" if i==1 else f"titulo_{i}.txt")
                self.assertEqual(ruta.read_text(encoding="utf-8").strip(),
                                 paquete["variantes"][i-1]["titulo"])

    def test_no_acepta_tres_miniaturas_repetidas(self):
        tema=ab.leer(ab.CATALOGO)[0]
        with tempfile.TemporaryDirectory() as temporal:
            path=Path(temporal)
            img=Image.new("RGB",(1280,720),(35,85,140))
            rutas=[]
            for i in (1,2,3):
                foto=path/("miniatura.jpg" if i==1 else f"miniatura_{i}.jpg")
                img.save(foto,quality=85)
                rutas.append(foto)
            with self.assertRaisesRegex(RuntimeError,"idénticas"):
                ab90.guardar_experimento(tema,rutas,path)

    def test_preparacion_no_permite_experimento_incompleto(self):
        with tempfile.TemporaryDirectory() as temporal:
            with self.assertRaises(RuntimeError):
                ab90.validar_paquete(temporal)

if __name__=="__main__":
    unittest.main()
