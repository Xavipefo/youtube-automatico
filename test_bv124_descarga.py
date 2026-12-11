import io,unittest
from urllib.request import Request
from urllib.error import HTTPError
from types import SimpleNamespace
from descarga_resiliente_bv124 import leer,Enfriamiento,_BLOQUEOS
class Respuesta(io.BytesIO):
    pass
class BV124(unittest.TestCase):
    def setUp(self):
        _BLOQUEOS.clear()
        self.req=Request("https://example.invalid/foto")
    def test_503_y_recuperacion(self):
        llamadas=[];pausas=[]
        def abrir(*a,**k):
            llamadas.append(1)
            if len(llamadas)==1:raise HTTPError(self.req.full_url,503,"Temporal",{"Retry-After":"2"},None)
            return Respuesta(b"abc")
        self.assertEqual(leer("a",SimpleNamespace(open=abrir),self.req,8,dormir=pausas.append),b"abc")
        self.assertEqual(pausas,[2])
    def test_429_no_reintenta_ni_afecta_otro_proveedor(self):
        llamadas=[]
        def abrir(*a,**k):
            llamadas.append(1)
            raise HTTPError(self.req.full_url,429,"Límite",{"Retry-After":"120"},None)
        for _ in range(2):
            with self.assertRaises(Enfriamiento):
                leer("a",SimpleNamespace(open=abrir),self.req,8,reloj=lambda:0,dormir=lambda _:self.fail("No reintentar"))
        self.assertEqual(len(llamadas),1)
        self.assertEqual(leer("b",SimpleNamespace(open=lambda *a,**k:Respuesta(b"x")),self.req,8,reloj=lambda:0),b"x")
    def test_no_reintenta_403_ni_post(self):
        def abrir(*a,**k):raise HTTPError(self.req.full_url,403,"Denegado",{},None)
        with self.assertRaises(HTTPError):leer("a",SimpleNamespace(open=abrir),self.req,8,dormir=lambda _:self.fail("403"))
        with self.assertRaises(ValueError):leer("a",None,Request(self.req.full_url,data=b"x"),8)
    def test_tamano(self):
        with self.assertRaises(ValueError):
            leer("a",SimpleNamespace(open=lambda *a,**k:Respuesta(b"12345")),self.req,4)
