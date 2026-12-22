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

if __name__ == "__main__":
    unittest.main()
