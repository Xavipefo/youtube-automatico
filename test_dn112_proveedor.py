import io,json,unittest
from PIL import Image
from proveedor_inaturalist_dn112 import obtener,validar,fuente_valida,foto_url
from comprobar_calidad_short import leer_creditos,validar_credito

class DN112(unittest.TestCase):
    def test_fuente_y_credito_exacto(self):
        tema="Qué tienen de sorprendente las mariposas monarca"
        imagen=io.BytesIO()
        Image.new("RGB",(500,700),"green").save(imagen,"JPEG")
        def descargar(url,limite):
            if "api.inaturalist.org" in url:
                return json.dumps({"results":[{"id":42,"quality_grade":"research","taxon":{"name":"Danaus plexippus"},"photos":[
                    {"id":10,"license_code":"cc-by-nc","attribution":"Autor NC","url":"https://inaturalist-open-data.s3.amazonaws.com/photos/10/square.jpg"},
                    {"id":11,"license_code":"cc0","attribution":"Autor CC0","url":"https://inaturalist-open-data.s3.amazonaws.com/photos/11/square.jpg"}]}]}).encode()
            self.assertTrue(url.endswith("/photos/11/large.jpg"))
            return imagen.getvalue()
        fotos=obtener(tema,set(),3,descargar)
        self.assertEqual(len(fotos),1)
        m=fotos[0]["atribucion"]
        self.assertTrue(validar(tema,m))
        self.assertFalse(validar("Orcas",m))
        e=[]
        linea="iNaturalist: "+" — ".join(m[k] for k in ("titulo","autor","licencia","licencia_url","fuente"))
        creditos=leer_creditos(linea,e)
        self.assertEqual(len(creditos),1)
        self.assertTrue(validar_credito(creditos[0],e))
        self.assertEqual(e,[])
        self.assertFalse(validar_credito({**creditos[0],"licencia":"CC BY 4.0"},[]))
    def test_host_y_id(self):
        self.assertFalse(fuente_valida("https://www.inaturalist.org.evil.test/photos/11"))
        with self.assertRaises(ValueError):foto_url("https://evil.test/photos/11/square.jpg",11)
        with self.assertRaises(ValueError):foto_url("https://static.inaturalist.org/photos/10/square.jpg",11)
