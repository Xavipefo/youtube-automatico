"""AB-42: pruebas offline de minijuego A/B, Pexels, licencias y render.

Fotos sintéticas únicamente en CI. La ejecución real requiere Pexels.
"""
import json
import math
import os
import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import experimento_minijuego_ab42 as experimento
import imagenes_tematicas_alerta_ab42 as banco
import montar_fotografico_alerta_ab42 as motor
import comprobar_montaje_ab42 as control
import comprobar_calidad_alerta as calidad
import generar_guion_local as generador
from generar_presentacion import ab_clasificar


TEMA="Cómo identificar un SMS falso de tu banco"
GUION=("Un SMS puede fingir que viene de tu banco y pedirte que pulses "
       "un enlace urgente. No abras ese enlace directamente. "
       "Entra en la aplicación oficial de tu banco o llama al número "
       "que aparece en su web oficial. Nunca compartas tus códigos "
       "de acceso o verificación por mensajes. Comprueba el remitente "
       "pero recuerda que también puede falsificarse. "
       "Suscríbete a Alerta Binaria para más seguridad digital.")


def mock_pexels(consulta,clave):
    return [
        {
            "id":i+1,"alt":"Person holding mobile phone and checking a message",
            "url":f"https://www.pexels.com/photo/test-{i+1}/",
            "photographer":f"Foto de prueba {i+1}",
            "src":{"large2x":f"https://images.pexels.com/photos/{i+1}/dummy.jpeg"},
        }
        for i in range(5)
    ]


def mock_descargar(_):
    return Image.new("RGB",(800,1000),(30,75,125))


class ExperimentoAB42(unittest.TestCase):
    def test_alternancia_catorce_publicaciones(self):
        grupos=[]
        for idx in range(14):
            hist=[f"tema {i}" for i in range(experimento.BASELINE+idx)]
            grupo=experimento.asignar(hist,"alterno")
            grupos.append(grupo["variante"])
        self.assertEqual(grupos.count("con_minijuego"),7)
        self.assertEqual(grupos.count("sin_minijuego"),7)
        self.assertEqual(experimento.asignar(
            ["tema"]*(experimento.BASELINE+14),"alterno"
        )["variante"],"con_minijuego")
        self.assertEqual(experimento.asignar([],"sin")["variante"],"sin_minijuego")
        self.assertEqual(experimento.asignar([],"con")["variante"],"con_minijuego")

    def test_tema_manual_es_del_catalogo(self):
        with patch.dict(os.environ,{"AB_TEMA_PRUEBA":TEMA}):
            self.assertEqual(
                generador.seleccionar_tema([TEMA,"otro tema"],[],"alerta_binaria"),
                TEMA
            )
        with patch.dict(os.environ,{"AB_TEMA_PRUEBA":"Tema inventado"}):
            with self.assertRaisesRegex(ValueError,"catálogo"):
                generador.seleccionar_tema([TEMA],[],"alerta_binaria")

    def test_banco_selecciona_tema_sin_fotos_de_otros_riesgos(self):
        self.assertEqual(banco.tema_categoria(TEMA),"sms_banco")
        self.assertEqual(banco.tema_categoria(
            "Cómo detectar un código QR fraudulento"
        ),"qr")
        fotos,_=banco.seleccionar(
            TEMA,key="clave-de-prueba",
            search=mock_pexels,download=mock_descargar
        )
        self.assertGreaterEqual(len(fotos),4)
        self.assertEqual(len({f["id"] for f in fotos}),len(fotos))
        self.assertTrue(all(f["categoria"]=="sms_banco" for f in fotos))
        self.assertTrue(all(f["licencia"]=="Pexels License" for f in fotos))
        e=[]
        parsed=calidad.parsear_creditos(
            "\n".join(f"Pexels — {f['autor']}: {f['fuente']}" for f in fotos),e
        )
        self.assertEqual(e,[])
        self.assertEqual(len(parsed),len(fotos))

    def test_rechaza_imagen_sin_movil_en_descripcion(self):
        def buscar(consulta,clave):
            elementos=mock_pexels(consulta,clave)
            for e in elementos:
                e["alt"]="Mountain landscape at sunset"
            return elementos
        with self.assertRaisesRegex(RuntimeError,"de 4 fotografías"):
            banco.seleccionar(
                TEMA,key="dummy",search=buscar,download=mock_descargar
            )

    def test_no_admite_links_externos_falsificados(self):
        self.assertFalse(banco._https_host(
            "https://www.pexels.com.evil.invalid/photo/1",
            {"www.pexels.com","pexels.com"}
        ))
        with self.assertRaises(ValueError):
            banco.descargar("https://evil.invalid/image.jpg")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "Prueba de vídeo requiere FFmpeg")
class MontajeAB42(unittest.TestCase):
    def test_los_dos_formatos_crean_mp4_real(self):
        for con_juego in (False,True):
            with self.subTest(con_juego=con_juego):
                with tempfile.TemporaryDirectory() as td:
                    t=Path(td)
                    (t/"videos").mkdir()
                    (t/"guiones").mkdir()
                    (t/"audio").mkdir()
                    (t/"guiones/tema_actual.txt").write_text(
                        TEMA,encoding="utf-8"
                    )
                    (t/"guiones/guion.txt").write_text(
                        GUION,encoding="utf-8"
                    )
                    (t/"guiones/descripcion.txt").write_text(
                        "Una guía práctica de seguridad digital para evitar "
                        "enlaces fraudulentos y comprobar el origen.",
                        encoding="utf-8"
                    )
                    (t/"videos/informe_miniatura_alerta.json").write_text(
                        json.dumps({
                            "canal":"alerta_binaria","fase":"AB-34.5",
                            "tema":TEMA,
                            "categoria":"sms_banco",
                            "miniatura_principal":"SMS FALSO",
                            "miniatura_apoyo":"NO PULSES",
                        }),encoding="utf-8"
                    )
                    (t/"videos/experimento_ab42.json").write_text(
                        json.dumps({
                            "version":"AB-42",
                            "minijuego":con_juego,
                            "variante":"con_minijuego" if con_juego else "sin_minijuego",
                            "grupo":"A" if con_juego else "B",
                        }),encoding="utf-8"
                    )
                    wav=t/"audio/narracion.wav"
                    with wave.open(str(wav),"wb") as w:
                        w.setnchannels(1)
                        w.setsampwidth(2)
                        w.setframerate(16000)
                        w.writeframes(bytes(16000*2*9))
                    fotos,_=banco.seleccionar(
                        TEMA,key="dummy",search=mock_pexels,
                        download=mock_descargar
                    )
                    with (patch.object(motor,"ROOT",t),
                          patch.object(motor,"GUIONES",t/"guiones"),
                          patch.object(motor,"VIDEOS",t/"videos"),
                          patch.object(motor,"AUDIO",wav),
                          patch.object(motor,"VIDEO",t/"videos/short.mp4"),
                          patch.object(motor,"FOTOS",t/"videos/fotos_alerta_ab42"),
                          patch.object(motor,"INFO",t/"videos/experimento_ab42.json"),
                          patch.object(motor,"seleccionar",return_value=(fotos,[]))):
                        motor.producir()
                    self.assertTrue((t/"videos/short.mp4").stat().st_size>30000)
                    metadata=control.comprobar(t/"videos",t)
                    self.assertEqual(metadata["variante"],
                                     "con_minijuego" if con_juego else "sin_minijuego")
                    self.assertGreaterEqual(metadata["fotos_diferentes"],4)
                    self.assertEqual(metadata["cobertura_fotografica"],1)
                    probe=subprocess.run(
                        ["ffprobe","-v","error","-show_entries",
                         "stream=width,height","-of","json",
                         str(t/"videos/short.mp4")],
                        capture_output=True,text=True,check=True,timeout=10,
                    )
                    self.assertIn('"width": 540',probe.stdout)
                    self.assertIn('"height": 960',probe.stdout)


if __name__=="__main__":
    unittest.main()
