"""DN/AB-50: seguridad de la selección por lotes, sin GitHub ni YouTube."""
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import lanzar_lotes_privados as lotes


class LotesPrivadosTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.patch=patch.object(lotes,"BASE",self.base)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        for canal in ("dato_nebular","alerta_binaria"):
            p=self.base/"canales"/canal
            p.mkdir(parents=True)
            (p/"temas.json").write_text(json.dumps(["Tema A","Tema B","Tema C","Tema D"]),encoding="utf-8")
            (p/"historial_temas.json").write_text(json.dumps(["Tema A"]),encoding="utf-8")
            (p/"temas_revisados.json").write_text(json.dumps(["Tema A","Tema B","Tema C","Tema D"]),encoding="utf-8")
            (p/"temas_largos.json").write_text(json.dumps([
                {"id":"a","capitulos":[1]*7},{"id":"b","capitulos":[2]*7},{"id":"c","capitulos":[3]*7}
            ]),encoding="utf-8")
            (p/"historial_largos.json").write_text(json.dumps([{"id":"a"}]),encoding="utf-8")

    def test_shorts_nuevos_excluyen_historial(self):
        r=lotes.planificar("dato_nebular","short",2)
        self.assertEqual(r["temas"],["Tema B","Tema C"])
        self.assertEqual(r["privacidad"],"private")
        self.assertFalse(r["publicar_automaticamente"])

    def test_ab_tambien_excluye_tematicas_ya_publicadas(self):
        r=lotes.planificar("alerta_binaria","short",2)
        self.assertEqual(r["temas"],["Tema B","Tema C"])
        self.assertEqual(r["workflow"],"alerta_binaria_publicar.yml")

    def test_documentales_elegidos_por_id(self):
        r=lotes.planificar("dato_nebular","largo",2)
        self.assertEqual(r["temas"],["b","c"])
        self.assertEqual(r["input_key"],"tema_id")

    def test_explicitos_no_pueden_duplicarse(self):
        with self.assertRaises(ValueError):
            lotes.planificar("dato_nebular","short",2,"Tema B|Tema B")
        with self.assertRaises(ValueError):
            lotes.planificar("dato_nebular","short",1,"Tema A")
        with self.assertRaises(ValueError):
            lotes.planificar("dato_nebular","short",2,"Tema B")

    def test_limites_y_catologo_agotado(self):
        with self.assertRaises(ValueError):
            lotes.planificar("dato_nebular","short",7)
        with self.assertRaises(ValueError):
            lotes.planificar("alerta_binaria","largo",4)
        with self.assertRaises(ValueError):
            lotes.planificar("alerta_binaria","largo",3)

    def test_reserva_evitar_duplicados_y_expira_24_h(self):
        t=datetime(2026,11,22,12,tzinfo=timezone.utc)
        r=lotes.planificar("dato_nebular","short",1,ahora=t)
        lotes.preparar_reservas(r,ahora=t)
        nuevo=lotes.planificar("dato_nebular","short",1,ahora=t)
        self.assertEqual(nuevo["temas"],["Tema C"])
        despues=lotes.planificar("dato_nebular","short",1,ahora=t+timedelta(hours=25))
        self.assertEqual(despues["temas"],["Tema B"])

    def test_sin_confirmacion_no_se_envia_ningun_trabajo(self):
        p=lotes.planificar("dato_nebular","short",1)
        with patch.dict(os.environ,{"BATCH_CONFIRM":"NO_EJECUTAR","GH_REPO":"Xavipefo/youtube-automatico","GH_TOKEN":"demo"}):
            with self.assertRaises(PermissionError):
                lotes.despachar(p,runner=lambda *_a,**_k:None)

    def test_despacho_usa_gh_sin_comando_shell_y_sin_minijuego(self):
        p=lotes.planificar("alerta_binaria","short",2)
        llamadas=[]
        class Resultado:
            returncode=0
            stderr=""
        def runner(comando,**opciones):
            llamadas.append(comando)
            self.assertNotIn("shell",opciones)
            return Resultado()
        with patch.dict(os.environ,{"BATCH_CONFIRM":"GENERAR_PRIVADO","GH_REPO":"Xavipefo/youtube-automatico","GH_TOKEN":"demo","GITHUB_RUN_ID":""}):
            enviados=lotes.despachar(p,runner=runner)
        self.assertEqual(enviados,["Tema B","Tema C"])
        self.assertEqual(len(llamadas),2)
        self.assertIn("modo_minijuego=sin",llamadas[0])
        self.assertTrue(all("--public" not in item for row in llamadas for item in row))


if __name__ == "__main__":
    unittest.main()
