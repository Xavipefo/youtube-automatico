import unittest
from imagenes_tematicas_alerta_ab42 import consultas
from imagenes_commons_alerta_ab43 import BUSQUEDAS
from categorias_commons_alerta_ab43 import titulo_pertinente, CATEGORIAS

TEMAS = [
  [
    "Cómo reconocer una videollamada con una identidad suplantada",
    "llamadas"
  ],
  [
    "Qué hacer si un desconocido te pide una transferencia",
    "tiendas"
  ],
  [
    "Cómo reconocer una amenaza de publicación de datos personales",
    "privacidad"
  ],
  [
    "Cómo reconocer una contraseña reutilizada en varias cuentas",
    "claves"
  ],
  [
    "Cómo reconocer una conversación de videojuegos que pide datos personales",
    "chats"
  ],
  [
    "Cómo reconocer una cuenta de correo con reenvío desconocido",
    "correo"
  ]
]

class TestAB107(unittest.TestCase):
    def test_seis_temas_con_familias_seguras(self):
        for tema, esperado in TEMAS:
            with self.subTest(tema=tema):
                categoria, plan = consultas(tema)
                self.assertEqual(categoria, esperado)
                self.assertGreaterEqual(len(plan), 4)
                self.assertIn(categoria, BUSQUEDAS)
                self.assertIn(categoria, CATEGORIAS)
                self.assertFalse(titulo_pertinente(categoria, "File:Sunset ocean beach.jpg"))

    def test_tema_desconocido_no_se_aprueba(self):
        with self.assertRaises(RuntimeError):
            consultas("Un tema abstracto sin objeto visual comprobable")

if __name__ == "__main__":
    unittest.main()
