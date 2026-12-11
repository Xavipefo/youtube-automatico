import unittest
from imagenes_tematicas_alerta_ab42 import tema_categoria,consultas,PERFILES
from categorias_commons_alerta_ab43 import CATEGORIAS,titulo_pertinente
from recreaciones_ab82 import panel
CASOS=(
    ("Cómo reconocer una encuesta que exige datos para entregar un regalo","enlaces"),
    ("Cómo reconocer una inscripción a un curso que exige transferencia urgente","tiendas"),
    ("Cómo reconocer un supuesto envío de fotos íntimas sin consentimiento","chats"),
    ("Cómo reconocer una falsa notificación de un envío retenido","sms"),
    ("Qué hacer si alguien te pide un código de verificación","sms"),
    ("Cómo reconocer una invitación falsa a un evento de pago","tiendas"),
    ("Cómo reconocer una notificación falsa de pago por Bizum","sms_banco"),
)
class AB83(unittest.TestCase):
    def test_siete_categorias(self):
        for tema,esperada in CASOS:
            with self.subTest(tema=tema):
                self.assertEqual(tema_categoria(tema),esperada)
                categoria,plan=consultas(tema)
                self.assertEqual(categoria,esperada)
                self.assertIn(categoria,PERFILES)
                self.assertIn(categoria,CATEGORIAS)
                self.assertGreaterEqual(len(plan),5)
                self.assertFalse(titulo_pertinente(categoria,"File:Movie poster.jpg"))
    def test_privacidad_neutra(self):
        tema=CASOS[2][0]
        _,plan=consultas(tema)
        self.assertTrue(all(not any(k in q.lower() for k in ("intimate","nude","sexual")) for q,_ in plan))
        self.assertIsNone(panel(tema,"Suscríbete para más consejos"))
        self.assertIn("No reenvíes",panel(tema,"No compartas sin consentimiento")[1])
    def test_regresiones(self):
        self.assertEqual(tema_categoria("Cómo detectar un SMS falso del banco"),"sms_banco")
        self.assertEqual(tema_categoria("Cómo reconocer un sorteo por redes que pide datos bancarios"),"redes")
    def test_no_categoria_por_palabra_aislada(self):
        from clasificacion_visual_ab83 import clasificar
        self.assertIsNone(clasificar("historia de un curso de fotografia"))
