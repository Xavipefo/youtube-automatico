import unittest
from descubrimiento_openverse_bv118 import descubrir,titulo_commons
class BV118(unittest.TestCase):
    def test_solo_indice_no_licencia_asumida(self):
        def fake(url):
            return {"results":[
                {"license":"cc0","foreign_landing_url":"https://commons.wikimedia.org/wiki/File:Ice_core.jpg"},
                {"license":"by-nc","foreign_landing_url":"https://commons.wikimedia.org/wiki/File:Other.jpg"},
                {"license":"by","foreign_landing_url":"https://evil.test/wiki/File:Other.jpg"},
                {"license":"by","foreign_landing_url":"https://commons.wikimedia.org/wiki/File:Ice_core.jpg"},
            ]}
        self.assertEqual(descubrir("ice core",fake),["File:Ice core.jpg"])
    def test_no_rutas_inventadas(self):
        self.assertIsNone(titulo_commons("https://commons.wikimedia.org.evil.test/wiki/File:Other.jpg"))
        self.assertIsNone(titulo_commons("https://commons.wikimedia.org/wiki/File:%2e%2e%2fother.jpg"))
        self.assertIsNone(titulo_commons("https://commons.wikimedia.org/wiki/File:Other.svg"))
