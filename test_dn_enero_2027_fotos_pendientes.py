"""DN-ENERO: los cuatro Shorts con fallo de consultas tienen búsquedas temáticas acotadas.
No rebaja la barrera de tres imágenes, licencias, evidencias visuales o privacidad.
"""
import unittest
from montar_imagenes_dn45 import plan_busquedas

CASOS = {
    "La ciencia detrás de los juguetes magnéticos": ("magnetic", "toy"),
    "Por qué el oro tiene su característico color": ("gold", "gold leaf"),
    "Cómo se detectan las partículas de los rayos cósmicos": ("cosmic", "cloud chamber"),
    "Cómo sobreviven los tardígrados en condiciones extremas": ("tardigrade", "tardigrada"),
}

class ConsultasPendientes(unittest.TestCase):
    def test_busquedas_especificas(self):
        for tema, claves in CASOS.items():
            with self.subTest(tema=tema):
                consultas = plan_busquedas(tema)
                self.assertGreaterEqual(len(consultas), 3)
                self.assertLessEqual(len(consultas), 9)
                self.assertEqual(len({q for q, _ in consultas}), len(consultas))
                self.assertTrue(all(isinstance(q, str) and q and isinstance(p, tuple) and p for q, p in consultas))
                self.assertTrue(all(any(k in (q + " " + " ".join(p)).lower() for k in claves) for q, p in consultas))

class IlustracionesDegeneracion(unittest.TestCase):
    def test_ilustraciones_originales_diferenciadas_y_atribuidas(self):
        import hashlib
        from ilustraciones_dn110 import crear, validar
        tema = "Qué es la materia degenerada de las enanas blancas"
        fotos = crear(tema)
        self.assertEqual(len(fotos), 3)
        firmas = set()
        for foto in fotos:
            meta = foto["atribucion"]
            self.assertTrue(validar(tema, meta))
            self.assertEqual(meta["origen"], "generado_localmente")
            self.assertEqual(meta["licencia"], "Ilustración original propia")
            self.assertGreaterEqual(min(foto["imagen"].size), 280)
            firmas.add(hashlib.sha256(foto["imagen"].tobytes()).hexdigest())
        self.assertEqual(len(firmas), 3)


if __name__ == "__main__":
    unittest.main()
