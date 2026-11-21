"""AB-46: pruebas sin red del análisis A/B y del prompt visual."""
import unittest
from pathlib import Path
from analizar_experimento_ab46 import analizar


def registro(grupo, i, **extra):
    fila = {
        "youtube_id": f"youtube-{grupo}-{i}",
        "grupo": grupo,
        "variante": "con_minijuego" if grupo == "A" else "sin_minijuego",
        "privacidad": "public",
        "fecha_publica": "2026-11-19T10:00:00+00:00",
        "asignacion": "alternancia_por_publicaciones",
        "visualizaciones_48h": 100,
        "se_quedaron_pct_48h": 55 if grupo == "A" else 47,
        "duracion_media_s_48h": 19 if grupo == "A" else 17,
        "segundos": 30,
    }
    fila.update(extra)
    return fila


class AnalisisAB46(unittest.TestCase):
    def test_no_declara_ganador_con_videos_privados(self):
        datos = {"registros": [
            registro("A", 1, privacidad="private", fecha_publica=None),
            registro("B", 1, excluido_por_control_visual=True),
        ]}
        informe = analizar(datos)
        self.assertEqual(informe["estado"], "pendiente_de_datos")
        self.assertEqual(informe["validos"], 0)

    def test_no_acepta_metricas_faltantes_ni_con_menos_de_50_vistas(self):
        datos = {"registros": [
            registro("A", 1, se_quedaron_pct_48h=None),
            registro("B", 1, visualizaciones_48h=49),
            registro("B", 2, se_quedaron_pct_48h=150),
            registro("A", 3, asignacion="eleccion_manual"),
        ]}
        self.assertEqual(analizar(datos)["validos"], 0)

    def test_comparacion_descriptiva_solo_con_siete_por_grupo(self):
        datos = {"registros": [
            registro(grupo, i) for grupo in ("A", "B") for i in range(7)
        ]}
        res = analizar(datos)
        self.assertEqual(res["estado"], "comparacion_descriptiva_disponible")
        self.assertEqual(res["grupos"]["A"]["videos"], 7)
        self.assertEqual(res["grupos"]["B"]["videos"], 7)
        self.assertEqual(res["diferencia_A_menos_B_puntos"], 8)
        self.assertIn("No prueba causalidad", res["conclusion"])

    def test_prompt_exige_ejemplos_visuales_sin_inventar_enlaces(self):
        ruta = (Path(__file__).resolve().parent /
                "canales/alerta_binaria/prompt.txt")
        texto = ruta.read_text(encoding="utf-8")
        self.assertIn("CRITERIO VISUAL", texto)
        self.assertIn("No inventes capturas", texto)
        self.assertIn("7 frases", texto)


if __name__ == "__main__":
    unittest.main()
