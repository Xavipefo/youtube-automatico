import unittest
from unittest.mock import patch
import generar_guion_largo as dn

class DN129(unittest.TestCase):
    def test_ampliacion_mixta(self):
        previo = "Las partículas orbitan alrededor del planeta."
        nueva = "Las diferencias de velocidad entre órbitas cercanas producen encuentros que modifican gradualmente la distribución del material."
        self.assertEqual(dn.filtrar_ampliacion_nueva(previo, previo + " " + nueva + " " + nueva), nueva)

    def test_repeticion_total(self):
        previo = "Las partículas orbitan alrededor del planeta."
        with self.assertRaises(ValueError):
            dn.filtrar_ampliacion_nueva(previo, previo)

    def test_frase_incompleta(self):
        with self.assertRaises(ValueError):
            dn.filtrar_ampliacion_nueva("Texto previo.", "Una frase incompleta sin punto final")

    def test_recuperacion_sin_reducir_minimo(self):
        previo = " ".join(f"El contexto científico de la observación permite estudiar el mecanismo orbital número {i} con detalle." for i in range(13))
        extra = "Las partículas orbitan alrededor del planeta y sus interacciones modifican la distribución del material en distintas regiones. Las observaciones de varias longitudes de onda permiten contrastar las propiedades físicas inferidas del conjunto."
        with patch.object(dn, "consultar_qwen", return_value=dn.dividir_frases(previo)[0] + " " + extra):
            resultado = dn.completar_seccion_corta({"tema":"Anillos de Saturno"}, "Observaciones", "capitulo", previo)
        self.assertGreaterEqual(dn.contar(resultado), dn.RANGOS["capitulo"][2])
        self.assertEqual(len(dn.dividir_frases(resultado)),len(set(dn.dividir_frases(resultado))))
