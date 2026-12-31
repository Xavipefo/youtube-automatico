import unittest
from plan import plan
class Tests(unittest.TestCase):
    def campaign(self):
        return dict(channel="AB",format="long",approved=True,approval_ref="TEST",expires="2099-01-01",permissions=dict(youtube=True,long=True,short=True,synthetic_voice=True,affiliate=True,product_assets=True),affiliate_url="https://example.com/affiliate",brand="FICTICIO",topic="Cómo conectarte fuera de casa",assets=[dict(brand="FICTICIO",approved=True,source="https://example.com/"+str(i),rights_ref="TEST") for i in range(2)],tips=["Comprueba la red","Activa HTTPS"],claim_source="https://example.com/docs",product_claim="Función de prueba",editorial_review=True)
    def test_package(self):
        p=plan(self.campaign())
        self.assertFalse(p["publish"])
        self.assertIn("Publicidad",p["description"])
        self.assertIn("descripción",p["scenes"][-1]["narration"])
    def test_blocks(self):
        for k,v in [("approved",False),("expires","2000-01-01"),("assets",[]),("affiliate_url","http://example.com"),("editorial_review",False),("permissions",{})]:
            c=self.campaign(); c[k]=v
            with self.subTest(k=k), self.assertRaises(ValueError): plan(c)
    def test_short(self):
        c=self.campaign(); c["format"]="short"
        with self.assertRaises(ValueError): plan(c)
        c["profile_link_verified"]=True
        self.assertIn("perfil",plan(c)["scenes"][-1]["narration"])
