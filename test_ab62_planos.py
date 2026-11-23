"""Pruebas AB-62: relevancia de metadatos y distribución de fotos."""
import unittest
from planos_alerta_ab62 import elegir_plano, palabras

FOTOS=[
    {"titulo":"File:Email inbox and phishing warning.jpg",
     "consulta":"email phishing inbox"},
    {"titulo":"File:External hard disk drives for backup.jpg",
     "consulta":"backup storage disk"},
    {"titulo":"File:Smartphone 2FA authenticator app.jpg",
     "consulta":"authentication smartphone"},
    {"titulo":"File:Home wifi router.jpg",
     "consulta":"router home network"},
]

class TestAB62(unittest.TestCase):
    def test_sinonimos_espanol_ingles(self):
        self.assertIn("email",palabras("correos sospechosos"))
        self.assertIn("backup",palabras("copias de seguridad"))

    def test_escoge_foto_correspondiente_al_texto(self):
        i,coincide=elegir_plano(FOTOS,
            "¿Es phishing este correo? Revisa el remitente.",
            "Fraudes de correo electrónico",{},[])
        self.assertEqual(i,0)
        self.assertTrue(coincide)
        i,coincide=elegir_plano(FOTOS,
            "Guarda copias en un disco externo.",
            "Copias de seguridad",{},[])
        self.assertEqual(i,1)
        self.assertTrue(coincide)

    def test_qr_conserva_sigla_y_enlaza_con_foto(self):
        self.assertIn("qr", palabras("Comprobar un código QR antes de pagar"))
        fotos=[
            {"titulo":"File:QR code on parking sign.jpg",
             "consulta":"QR code payment parking sign"},
            {"titulo":"File:Smartphone backup cloud.jpg",
             "consulta":"backup drive cloud"},
        ]
        indice,coincide=elegir_plano(
            fotos, "Comprueba el QR del aparcamiento",
            "Cómo detectar un QR fraudulento", {}, [])
        self.assertEqual(indice,0)
        self.assertTrue(coincide)

    def test_no_repite_foto_inmediatamente(self):
        usos={}
        recientes=[]
        indices=[]
        for _ in range(16):
            i,_=elegir_plano(FOTOS,
                "Cómo reconocer correos fraudulentos",
                "Protección del correo",usos,recientes)
            indices.append(i)
            usos[i]=usos.get(i,0)+1
            recientes=(recientes+[i])[-2:]
        self.assertTrue(all(x!=y for x,y in zip(indices,indices[1:])))
        self.assertEqual(len(set(indices)),4)

    def test_exige_variedad_y_no_muta_datos(self):
        with self.assertRaisesRegex(ValueError,"dos fotografías"):
            elegir_plano(FOTOS[:1],"correo","correo",{},[])
        anterior=[dict(x) for x in FOTOS]
        elegir_plano(FOTOS,"wifi","red doméstica",{},[])
        self.assertEqual(FOTOS,anterior)

if __name__=="__main__":
    unittest.main()
