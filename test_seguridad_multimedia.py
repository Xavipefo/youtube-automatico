import json
import hashlib
import hmac
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path
from seguridad_multimedia import validar_evidencia

class SeguridadMultimediaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "evidencia.json"

    def tearDown(self):
        self.tmp.cleanup()

    def base(self):
        return {"canal":"alerta_binaria","formato":"short","analisis_pixeles_real":True,
                "resultado":"aprobado","modelo":"detector-test","video_sha256":hashlib.sha256(b"fixture").hexdigest(),
                "escenas":[{"sha256":"def","sexual_inapropiado":False,
                            "relevante_para_narracion":True,"descripcion":"cámara doméstica"}]}

    def check(self, data):
        video = self.path.with_suffix(".mp4")
        video.write_bytes(b"fixture")
        serial = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        data = dict(data, firma=hmac.new(b"test-key", serial, hashlib.sha256).hexdigest())
        self.path.write_text(json.dumps(data),encoding="utf-8")
        with patch.dict("os.environ", {"MEDIA_QA_HMAC_KEY": "test-key"}):
            return validar_evidencia(self.path,"alerta_binaria","short",video)

    def test_sin_informe_bloquea(self):
        self.assertTrue(validar_evidencia(self.path,"alerta_binaria","short"))

    def test_valido(self):
        self.assertEqual(self.check(self.base()),[])

    def test_video_modificado_bloquea(self):
        self.assertEqual(self.check(self.base()), [])
        video = self.path.with_suffix(".mp4")
        video.write_bytes(b"modified")
        with patch.dict("os.environ", {"MEDIA_QA_HMAC_KEY": "test-key"}):
            self.assertTrue(validar_evidencia(self.path, "alerta_binaria", "short", video))

    def test_firma_alterada_bloquea(self):
        self.assertEqual(self.check(self.base()), [])
        data = json.loads(self.path.read_text())
        data["firma"] = "0" * 64
        self.path.write_text(json.dumps(data))
        with patch.dict("os.environ", {"MEDIA_QA_HMAC_KEY": "test-key"}):
            self.assertTrue(validar_evidencia(self.path, "alerta_binaria", "short", self.path.with_suffix(".mp4")))

    def test_clave_ausente_bloquea(self):
        self.assertEqual(self.check(self.base()), [])
        with patch.dict("os.environ", {"MEDIA_QA_HMAC_KEY": ""}):
            self.assertTrue(validar_evidencia(self.path, "alerta_binaria", "short", self.path.with_suffix(".mp4")))

    def test_desnudez_bloquea(self):
        x=self.base(); x["escenas"][0]["sexual_inapropiado"]=True
        self.assertTrue(self.check(x))

    def test_irrelevancia_bloquea(self):
        x=self.base(); x["escenas"][0]["relevante_para_narracion"]=False
        self.assertTrue(self.check(x))

    def test_metadatos_sexuales_bloquea(self):
        x=self.base(); x["escenas"][0]["descripcion"]="topless"
        self.assertTrue(self.check(x))

    def test_no_analisis_bloquea(self):
        x=self.base(); x["analisis_pixeles_real"]=False
        self.assertTrue(self.check(x))

    def test_canal_incorrecto_bloquea(self):
        x=self.base(); x["canal"]="dato_nebular"
        self.assertTrue(self.check(x))

if __name__=="__main__":
    unittest.main()
