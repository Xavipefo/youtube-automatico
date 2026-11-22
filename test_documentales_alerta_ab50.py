"""AB-50: validación local de documentales largos sin red, modelo ni YouTube."""
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
import generar_documental_alerta as ab


class DocumentalesAlertaTest(unittest.TestCase):
    def test_dos_guiones_originales_tienen_siete_capitulos_y_fuentes(self):
        temas=ab.leer(ab.CATALOGO)
        self.assertGreaterEqual(len(temas),2)
        for tema in temas:
            with self.subTest(tema=tema["id"]):
                self.assertGreaterEqual(ab.validar_tema(tema),550)
                self.assertEqual(len(tema["capitulos"]),7)
                self.assertTrue(all(url.startswith("https://") for url in tema["fuentes"]))

    def test_tema_largo_solicitado_exactamente_y_no_repetido(self):
        temas=ab.leer(ab.CATALOGO)
        actual=temas[0]["id"]
        self.assertEqual(ab.elegir(temas,[],actual)["id"],actual)
        with self.assertRaisesRegex(RuntimeError,"usado"):
            ab.elegir(temas,[{"id":actual}],actual)
        with self.assertRaises(RuntimeError):
            ab.elegir(temas,[],"tema-inventado")

    def test_rechaza_documentales_incompletos(self):
        tema=dict(ab.leer(ab.CATALOGO)[0])
        tema["capitulos"]=tema["capitulos"][:3]
        with self.assertRaisesRegex(ValueError,"siete"):
            ab.validar_tema(tema)

    def test_fotograma_16_9_con_fotografia_y_consejo(self):
        with tempfile.TemporaryDirectory() as carpeta:
            img=Image.new("RGB",(640,480),(50,80,110))
            salida=ab.fotograma(img,"Tema de prueba","Cómo detectar un engaño",
                "Comprueba la dirección del servicio",
                "El título de una página no confirma la identidad",1,7,"Fotógrafo")
            self.assertEqual(salida.size,(1280,720))
            ruta=Path(carpeta)/"frame.jpg"
            salida.save(ruta)
            self.assertGreater(ruta.stat().st_size,2000)

    def test_cada_capitulo_produce_frases_breves(self):
        tema=ab.leer(ab.CATALOGO)[0]
        for cap in tema["capitulos"]:
            self.assertGreaterEqual(len(ab.escenas(cap["texto"])),3)


if __name__=="__main__":
    unittest.main()
