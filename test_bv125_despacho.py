import json,os,unittest
from types import SimpleNamespace
from unittest.mock import patch
from despacho_resistente_dn111 import enviar_lote,identificador

class BV125Despacho(unittest.TestCase):
    def setUp(self):
        self.plan={"canal":"dato_nebular","formato":"short","workflow":"dato_nebular_publicar.yml","input_key":"tema_prueba","temas":["Tema A"]}
        self.env=patch.dict(os.environ,{"GH_REPO":"ejemplo/repo","GITHUB_RUN_ID":"12"})
        self.env.start();self.addCleanup(self.env.stop)
    def test_500_sin_confirmacion_no_segundo_post(self):
        envios=[]
        def runner(cmd,**kw):
            if cmd[1:3]==["workflow","run"]:
                envios.append(cmd)
                return SimpleNamespace(returncode=1,stdout="",stderr="HTTP 500")
            return SimpleNamespace(returncode=0,stdout=json.dumps({"workflow_runs":[]}),stderr="")
        with self.assertRaisesRegex(RuntimeError,"Solicitud sin confirmar"):
            enviar_lote(self.plan,runner,lambda _:None)
        self.assertEqual(len(envios),1)
    def test_get_recuperable_no_repite_post(self):
        key=identificador(self.plan,"Tema A")
        lecturas=[]
        def runner(cmd,**kw):
            if cmd[1:3]==["workflow","run"]:self.fail("No enviar")
            lecturas.append(cmd)
            if len(lecturas)==1:return SimpleNamespace(returncode=1,stdout="",stderr="HTTP 503")
            if "workflows/" in cmd[-1]:
                d={"workflow_runs":[{"id":123,"display_title":"DN | solicitud "+key,"status":"completed"}]}
            else:d={"status":"completed","conclusion":"success"}
            return SimpleNamespace(returncode=0,stdout=json.dumps(d),stderr="")
        self.assertEqual(enviar_lote(self.plan,runner,lambda _:None),["Tema A"])
    def test_403_bloquea_envio(self):
        def runner(cmd,**kw):
            if cmd[1:3]==["workflow","run"]:self.fail("No enviar")
            return SimpleNamespace(returncode=1,stdout="",stderr="HTTP 403")
        with self.assertRaisesRegex(RuntimeError,"no permite"):
            enviar_lote(self.plan,runner,lambda _:None)
