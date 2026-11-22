"""AB-50: validación local de documentales largos sin red, modelo ni YouTube."""
import json
import tempfile
import unittest
import shutil
import wave
from unittest.mock import patch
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

    def test_foto_protagonista_y_credenciales_correctas(self):
        foto=Image.new("RGB",(1280,720),(48,95,160))
        tema=ab.leer(ab.CATALOGO)[0]
        imagen=ab.fotograma(foto,tema["tema"],
            "Capítulo de ejemplo","Comprueba el remitente",
            "Un mensaje puede parecer auténtico",1,7,"Fotógrafo")
        self.assertEqual(imagen.getpixel((1110,185)),(48,95,160))
        workflow=(ab.BASE/".github/workflows/alerta_binaria_largos.yml").read_text()
        self.assertIn("secrets.YOUTUBE_TOKEN_ALERTA_BINARIA",workflow)
        self.assertIn("secrets.YOUTUBE_CHANNEL_ID_ALERTA_BINARIA",workflow)
        self.assertNotIn("YOUTUBE_TOKEN: ${{ secrets.YOUTUBE_TOKEN }}",workflow)

    def test_miniaturas_nuevos_documentales_sin_titulos_desbordados(self):
        temas=ab.leer(ab.CATALOGO)
        codigos={"copias-seguridad-321","doble-factor","gestores-contrasenas"}
        for tema in temas:
            if tema["id"] not in codigos:
                continue
            with self.subTest(tema=tema["id"]):
                with tempfile.TemporaryDirectory() as temporal:
                    fotos=[{"imagen":Image.new("RGB",(1280,720),
                               (35+15*i,90,140))} for i in range(3)]
                    with patch.object(ab,"TRABAJO",Path(temporal)):
                        rutas=ab.crear_presentacion(
                            tema,fotos,[],[40]*7
                        )
                    self.assertEqual(len(rutas),3)
                    self.assertTrue(all(Path(p).stat().st_size>10000 for p in rutas))
                    self.assertTrue(all(Image.open(p).size==(1280,720) for p in rutas))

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

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                         "El render de prueba requiere FFmpeg")
    def test_ffmpeg_genera_mp4_horizontal_con_audio_real(self):
        tema=ab.leer(ab.CATALOGO)[0]
        with tempfile.TemporaryDirectory() as temp:
            trabajo=Path(temp)
            audio=trabajo/"voz.wav"
            segundos=4.2
            with wave.open(str(audio),"wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(12000)
                w.writeframes(bytes(2*int(segundos*12000)))
            fotos=[
                {"imagen":Image.new("RGB",(800,600),(40+i*30,60,110)),
                 "titulo":f"File:Foto-de-prueba-{i}.jpg",
                 "fuente":f"https://commons.wikimedia.org/wiki/File:Test_{i}.jpg",
                 "autor":"Autor de prueba","licencia":"CC BY 4.0"}
                for i in range(3)
            ]
            with patch.object(ab,"TRABAJO",trabajo):
                video,creditos,planos,duracion=ab.renderizar(
                    tema,fotos,audio,[0.6]*7
                )
            self.assertTrue(video.is_file())
            self.assertGreater(video.stat().st_size,3000)
            self.assertEqual(len(creditos),3)
            self.assertGreaterEqual(planos,21)
            self.assertAlmostEqual(duracion,4.2,delta=1.5)

    def test_cada_capitulo_produce_frases_breves(self):
        tema=ab.leer(ab.CATALOGO)[0]
        for cap in tema["capitulos"]:
            self.assertGreaterEqual(len(ab.escenas(cap["texto"])),3)


if __name__=="__main__":
    unittest.main()
