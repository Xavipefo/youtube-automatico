"""AB-70: nunca aceptar narración genérica de asistencia técnica."""
import unittest
from unittest.mock import patch
import generar_guion_alerta_resistente as ab

TEMA="Cómo detectar una falsa asistencia técnica en una llamada"

class AsistenciaTecnicaAB70(unittest.TestCase):
    def test_alternativa_especifica_pasa_todos_los_controles(self):
        informe=ab.revisar(
            TEMA,ab.GUION_ASISTENCIA+" "+
            ab.original.FRASES["alerta_binaria"][0])
        self.assertEqual(informe.get("errores"),[],informe)
        ab.original.validar_guion(ab.GUION_ASISTENCIA,TEMA,"alerta_binaria")
        guion=ab.respaldo_especifico(TEMA)
        self.assertEqual(guion,ab.GUION_ASISTENCIA)
        self.assertTrue(ab.candidato_valido(TEMA,guion))
        self.assertTrue(70<=len(guion.split())<=100)
        self.assertIn("asistencia técnica",guion.lower())
        self.assertIn("llamada",guion.lower())

    def test_no_reutiliza_guion_con_otros_temas(self):
        self.assertIsNone(ab.respaldo_especifico(
            "Cómo reconocer un código QR colocado sobre otro"))

    def test_activacion_solo_tras_cuatro_intentos_fallidos(self):
        with patch.object(ab,"VALIDO_ORIGINAL",side_effect=RuntimeError(
             "No se consiguió generar un guion válido tras 4 intentos"
        )):
            guion=ab.generar_guion_valido_resistente(
                TEMA,"prompt","alerta_binaria",
                ab.original.FRASES["alerta_binaria"][0])
            self.assertEqual(guion,ab.GUION_ASISTENCIA)

if __name__=="__main__":
    unittest.main()
