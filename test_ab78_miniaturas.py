"""AB-78: encabezados completos y opciones de miniatura legibles."""
import unittest

from generar_presentacion import ab_reglas
from portadas_neon_alerta_ab41 import _resumir
from optimizar_presentacion_alerta import concepto_y_titulo, concepto_portada

class TitularesAB78(unittest.TestCase):
    def test_asistencia_tecnica_tiene_titular_especifico(self):
        datos=ab_reglas("Cómo detectar una falsa asistencia técnica en una llamada")
        self.assertEqual(datos["principal"],"¿SOPORTE FALSO?")
        self.assertEqual(datos["apoyo"],"NO DES ACCESO REMOTO")
        self.assertEqual(datos["icono"],"telefono")
        titulo,concepto,apoyo=concepto_y_titulo(
            "Cómo detectar una falsa asistencia técnica en una llamada")
        self.assertEqual(concepto_portada(concepto),"SOPORTE FALSO")
        self.assertEqual(apoyo,"NO DES ACCESO REMOTO")

    def test_no_termina_en_preposicion_y_no_corta_palabra(self):
        self.assertEqual(_resumir("UNA FALSA ASISTENCIA TÉCNICA EN UNA LLAMADA"),
                         "UNA FALSA ASISTENCIA TÉCNICA")
        self.assertEqual(_resumir("CÓMO RECONOCER UN MENSAJE DE"),
                         "CÓMO RECONOCER UN MENSAJE")
        self.assertEqual(_resumir("CONSEJOS DE SEGURIDAD"),
                         "CONSEJOS DE SEGURIDAD")

    def test_texto_que_no_cabe_falla_sin_truncarse(self):
        with self.assertRaisesRegex(ValueError,"Palabra demasiado larga"):
            _resumir("X"*78)

if __name__=="__main__":
    unittest.main()
