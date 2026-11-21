"""AB-42: persistir grupos y verificar privacidad antes de registrar."""
import json
import tempfile
import unittest
from pathlib import Path

from registrar_experimento_ab42 import registrar


class RegistrarAB42(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        self.reg=root/"registro.json"
        self.exp=root/"ensayo.json"
        self.yt=root/"youtube.json"
        self.title=root/"titulo.txt"
        self.reg.write_text('{"version":"AB-42","registros":[]}',encoding="utf-8")
        self.exp.write_text(json.dumps({
            "version":"AB-42","grupo":"B","variante":"sin_minijuego",
            "solicitud":"alterno","asignacion":"alternancia_por_publicaciones",
            "tema":"Cómo identificar SMS sospechosos",
            "duracion_s":27.5,"fotografias_unicas":5,"escenas":11,
        }),encoding="utf-8")
        self.yt.write_text(json.dumps({
            "canal":"alerta_binaria","subido":True,"video_id":"abc_123",
            "url":"https://www.youtube.com/watch?v=abc_123",
            "privacidad_real":"private","privacidad_verificada":True,
        }),encoding="utf-8")
        self.title.write_text("Cómo evitar un SMS falso",encoding="utf-8")

    def test_guarda_un_video_privado_y_no_duplica(self):
        x=registrar(self.reg,self.exp,self.yt,self.title,run_id="123456")
        self.assertEqual(len(x["registros"]),1)
        self.assertEqual(x["registros"][0]["grupo"],"B")
        self.assertEqual(x["registros"][0]["variante"],"sin_minijuego")
        self.assertEqual(x["registros"][0]["privacidad"],"private")
        self.assertEqual(x["registros"][0]["run_id"],"123456")
        y=registrar(self.reg,self.exp,self.yt,self.title)
        self.assertEqual(len(y["registros"]),1)
        self.assertIsNone(y["registros"][0]["se_quedaron_pct_48h"])

    def test_no_registra_si_youtube_es_publico(self):
        dato=json.loads(self.yt.read_text(encoding="utf-8"))
        dato["privacidad_real"]="public"
        self.yt.write_text(json.dumps(dato),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"privacidad"):
            registrar(self.reg,self.exp,self.yt,self.title)
        self.assertEqual(json.loads(self.reg.read_text())["registros"],[])

    def test_no_registra_si_falta_confirmacion(self):
        dato=json.loads(self.yt.read_text(encoding="utf-8"))
        dato["privacidad_verificada"]=False
        self.yt.write_text(json.dumps(dato),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"privacidad"):
            registrar(self.reg,self.exp,self.yt,self.title)


if __name__=="__main__":
    unittest.main()
