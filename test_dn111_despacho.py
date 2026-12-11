import os,json,unittest
from unittest.mock import patch
from types import SimpleNamespace
from despacho_resistente_dn111 import enviar_lote,identificador

class DN111(unittest.TestCase):
    def setUp(self):
        self.plan={"canal":"dato_nebular","formato":"short","workflow":"dato_nebular_publicar.yml","input_key":"tema_prueba","temas":["Tema A"]}
        self.env=patch.dict(os.environ,{"GH_REPO":"Xavipefo/youtube-automatico","GITHUB_RUN_ID":"12"})
        self.env.start()
        self.addCleanup(self.env.stop)
    def test_error_500_aceptado_no_duplica(self):
        key=identificador(self.plan,"Tema A")
        actual=[]
        n=[]
        def runner(cmd,**kw):
            if cmd[1:3]==["workflow","run"]:
                n.append(cmd)
                actual.append({"id":123,"display_title":"Dato Nebular | solicitud "+key,"status":"completed"})
                return SimpleNamespace(returncode=1,stderr="HTTP 500",stdout="")
            if "workflows/" in cmd[-1]:
                return SimpleNamespace(returncode=0,stderr="",stdout=json.dumps({"workflow_runs":actual}))
            return SimpleNamespace(returncode=0,stderr="",stdout=json.dumps({"status":"completed","conclusion":"success"}))
        self.assertEqual(enviar_lote(self.plan,runner,lambda _:None),["Tema A"])
        self.assertEqual(len(n),1)
        self.assertEqual(enviar_lote(self.plan,runner,lambda _:None),["Tema A"])
        self.assertEqual(len(n),1)
    def test_fallo_render_no_repite(self):
        key=identificador(self.plan,"Tema A")
        def runner(cmd,**kw):
            if cmd[1:3]==["workflow","run"]:raise AssertionError("No repetir")
            if "workflows/" in cmd[-1]:
                data={"workflow_runs":[{"id":123,"display_title":"Dato Nebular | solicitud "+key,"status":"completed"}]}
            else:data={"status":"completed","conclusion":"failure"}
            return SimpleNamespace(returncode=0,stderr="",stdout=json.dumps(data))
        with self.assertRaisesRegex(RuntimeError,"no completados"):
            enviar_lote(self.plan,runner,lambda _:None)
