import json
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
                "resultado":"aprobado","modelo":"detector-test","video_sha256":"abc",
                "escenas":[{"sha256":"def","sexual_inapropiado":False,
                            "relevante_para_narracion":True,"descripcion":"cámara doméstica"}]}

    def check(self, data):
        self.path.write_text(json.dumps(data),encoding="utf-8")
        return validar_evidencia(self.path,"alerta_binaria","short")

    def test_sin_informe_bloquea(self):
        self.assertTrue(validar_evidencia(self.path,"alerta_binaria","short"))

    def test_valido(self):
        self.assertEqual(self.check(self.base()),[])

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
