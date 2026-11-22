"""AB-64: controles de render, relevancia y montaje con audio intacto."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from clips_animados_alerta_ab64 import fotograma,planificar,insertar_originales

CAPS=[
    {"titulo":"Cómo reconocer correos falsos","texto":"Correo y mensajes sospechosos"},
    {"titulo":"Cómo crear copias de seguridad","texto":"Disco externo y restauración"},
    {"titulo":"Activa el doble factor de autenticación","texto":"Segundo paso de protección"},
]

class ClipsOriginalesAB64(unittest.TestCase):
    def test_plan_sin_duplicados_temporales(self):
        escenas=planificar(CAPS,[26,38,44])
        self.assertEqual(len(escenas),3)
        self.assertEqual([x["tipo"] for x in escenas],["correo","copias","2fa"])
        self.assertTrue(all(x["inicio"]>0 for x in escenas))
        self.assertTrue(all(a["inicio"]+a["duracion"]<b["inicio"]
                            for a,b in zip(escenas,escenas[1:])))

    def test_short_de_prueba_sin_ventanas_se_respeta(self):
        self.assertFalse(planificar(CAPS,[0.6,0.6,0.6]))
        with self.assertRaises(ValueError):
            planificar(CAPS,[12])

    def test_fotogramas_moviles_originales_y_sin_red(self):
        e=planificar(CAPS,[16,16,16])[0]
        a=fotograma(e,0)
        b=fotograma(e,1)
        self.assertEqual(a.size,(480,256))
        self.assertNotEqual(a.tobytes(),b.tobytes())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                         "Requiere FFmpeg para un montaje real de 6 segundos")
    def test_monta_clip_animado_sin_perder_audio(self):
        with tempfile.TemporaryDirectory() as td:
            raiz=Path(td)
            entrada=raiz/"documental.mp4"
            resultado=subprocess.run([
                "ffmpeg","-y","-loglevel","error",
                "-f","lavfi","-i","color=c=blue:s=1280x720:r=24",
                "-f","lavfi","-i","sine=frequency=440:sample_rate=16000",
                "-t","6","-c:v","libx264","-preset","ultrafast",
                "-c:a","aac","-pix_fmt","yuv420p",str(entrada)
            ],capture_output=True,text=True,timeout=70)
            self.assertEqual(resultado.returncode,0,resultado.stderr[-500:])
            reporte=insertar_originales(entrada,[CAPS[0]],[15],raiz)
            self.assertEqual(reporte["clips_originales"],1)
            self.assertTrue((raiz/"clips_originales_ab64.json").is_file())
            self.assertGreater(entrada.stat().st_size,30000)
            salida=subprocess.run([
                "ffprobe","-v","error","-show_streams","-of","json",str(entrada)
            ],capture_output=True,text=True,timeout=20,check=True)
            streams=json.loads(salida.stdout)["streams"]
            self.assertTrue(any(x.get("codec_type")=="video" for x in streams))
            self.assertTrue(any(x.get("codec_type")=="audio" for x in streams))

if __name__=="__main__":
    unittest.main()
