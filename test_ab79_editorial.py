"""AB-79: generar de nuevo cuando el guion falla por lenguaje artificial."""
import unittest
from revisar_guion_alerta import revisar
from generar_guion_alerta_resistente import GUION_ASISTENCIA

TEMA="Cómo detectar una falsa asistencia técnica en una llamada"

class EditorialAB79(unittest.TestCase):
    def test_respaldo_bien_redactado_sigue_siendo_apto(self):
        self.assertFalse(revisar(TEMA,GUION_ASISTENCIA)["errores"])

    def test_detecta_gramatica_incoherente(self):
        texto=GUION_ASISTENCIA.replace(
            "Corta la llamada", "No tienes que necesitas ayudar. Corta la llamada")
        info=revisar(TEMA,texto)
        self.assertTrue(any("necesitas ayudar" in e for e in info["errores"]))

    def test_rechaza_plantillas_repetitivas_antes_del_audio(self):
        texto=GUION_ASISTENCIA.replace(
            "Corta la llamada",
            "La segunda medida es cortar la llamada. Corta la llamada")
        info=revisar(TEMA,texto)
        self.assertIn("segunda_medida",info["formulas_artificiales"])
        self.assertTrue(any("plantilla" in e for e in info["errores"]))

    def test_rechaza_gancho_de_mas_de_20_palabras(self):
        primero="¿Te llaman ofreciendo una asistencia técnica que nunca solicitaste?"
        largo=("¿Te llama alguien diciendo que representa al soporte de tu "
               "ordenador y que es urgente instalar un programa, aunque "
               "no hayas solicitado ayuda ni abierto ninguna incidencia?")
        self.assertGreater(len(largo.split()),20)
        texto=GUION_ASISTENCIA.replace(primero,largo)
        info=revisar(TEMA,texto)
        self.assertTrue(any("Gancho" in e for e in info["errores"]))

if __name__=="__main__":
    unittest.main()
