#!/usr/bin/env python3
"""Pruebas rápidas, sin red, modelos ni vídeos, del selector DN-39."""
import unittest

from seleccion_visual_nebular import (
    CacheConsultas, consulta_contextual, consultas_documental,
    ordenar_candidatos, puntuar_recurso,
)


def commons(titulo, fuente):
    return {
        "origen": "commons_foto", "titulo": titulo, "fuente": fuente,
        "consulta": "black hole astronomy",
    }


class TestVisualDN39(unittest.TestCase):
    def test_consulta_especifica_guion(self):
        consulta = consulta_contextual(
            "¿Cómo consiguieron fotografiar el agujero negro de M87?",
            "scientific experiment laboratory",
        )
        self.assertIsNotNone(consulta)
        self.assertIn("black hole", consulta[0])

    def test_no_se_inventa_consulta_sin_concepto(self):
        self.assertIsNone(
            consulta_contextual("Es un dato muy sorprendente.", "science")
        )

    def test_acepta_commons_relevante_y_descarta_ajeno(self):
        items = [
            commons("File:Football stadium.jpg", "https://commons.wikimedia.org/wiki/File:Football"),
            commons("File:Black hole M87 EHT 2019.jpg", "https://commons.wikimedia.org/wiki/File:M87"),
        ]
        seleccionados = ordenar_candidatos(
            items, "Imagen del agujero negro M87", "black hole astronomy"
        )
        self.assertEqual(len(seleccionados), 1)
        self.assertIn("M87", seleccionados[0]["titulo"])
        self.assertGreater(seleccionados[0]["puntuacion_visual"], 0)

    def test_oceano_profundo_no_usa_oceangate_ni_ballenas_ajenas(self):
        malos=(
            "File:OceanGate Titan submersible ocean floor footage.webm",
            "File:Underwater video of melon-headed whales at Palmyra Atoll.webm",
            "File:Sibiu Nano Underwater Drone showcase.webm",
        )
        for title in malos:
            recurso={"origen":"commons_clip","titulo":title,
                     "fuente":"https://commons.wikimedia.org/wiki/"+title,
                     "consulta":"ocean underwater"}
            self.assertEqual(puntuar_recurso(
                recurso,
                "Los organismos del océano profundo viven con poca luz.",
                "ocean underwater"
            ),-1,title)

    def test_acepta_fuente_hidrotermal_real(self):
        recurso={"origen":"commons_clip",
                 "titulo":"File:Deep ocean underwater hydrothermal vents.webm",
                 "fuente":"https://commons.wikimedia.org/wiki/File:Deep",
                 "consulta":"ocean underwater"}
        self.assertGreaterEqual(puntuar_recurso(
            recurso,"Las fuentes hidrotermales sustentan ecosistemas.",
            "ocean underwater"),0)

    def test_no_considera_pexels_prueba_cientifica(self):
        pexels = {
            "origen": "pexels", "fuente": "https://www.pexels.com/video/123",
        }
        self.assertEqual(
            puntuar_recurso(pexels, "Se vio M87*", "black hole"), -1,
        )
        self.assertGreaterEqual(
            puntuar_recurso(pexels, "En un laboratorio", "laboratory research"), 0,
        )

    def test_no_repite_fuentes(self):
        items = [
            commons("File:Black hole.jpg", "misma"),
            commons("File:Black hole M87.jpg", "misma"),
            commons("File:Black hole EHT.jpg", "segunda"),
        ]
        elegidas = ordenar_candidatos(items, "Agujero negro", "black hole")
        self.assertEqual(len(elegidas), 2)
        self.assertEqual(
            len(ordenar_candidatos(items, "Agujero negro", "black hole", {"misma"})),
            1,
        )

    def test_consultas_largas_preservadas(self):
        anteriores = ["busqueda " + str(i) for i in range(7)]
        tema = {"capitulos": ["tema"] * 7, "busquedas_visuales": ["black hole telescope"]}
        self.assertEqual(consultas_documental(tema, anteriores), anteriores)

    def test_consultas_largas_con_banco(self):
        tema = {
            "tema": "Viaje a las profundidades del océano",
            "capitulos": [
                "De dónde procede la luz", "La presión del agua",
                "Las medusas", "Fuentes hidrotermales",
                "Robots submarinos", "Animales extraños", "Conclusiones",
            ],
            "busquedas_visuales": [
                "deep sea fish", "hydrothermal vent ocean",
                "underwater ROV", "ocean bioluminescence",
            ],
        }
        consultas = consultas_documental(tema, [])
        self.assertEqual(len(consultas), 7)
        self.assertTrue(all(consultas))
        self.assertIn("hydrothermal", consultas[3])

    def test_largo_sin_banco_usa_concepto_conocido(self):
        tema = {"tema": "Ciencia", "capitulos": ["El cerebro"] * 7}
        consultas = consultas_documental(tema, [])
        self.assertEqual(consultas, ["brain neuroscience"] * 7)

    def test_cache_local_ahorra_busquedas_duplicadas(self):
        cache = CacheConsultas()
        llamadas = []
        def buscar(consulta):
            llamadas.append(consulta)
            return [commons("File:Black hole.jpg", "fuente")]
        a = cache.obtener(("commons", "black hole"), buscar, "black hole")
        a[0]["titulo"] = "Editado"
        b = cache.obtener(("commons", "black hole"), buscar, "black hole")
        self.assertEqual(len(llamadas), 1)
        self.assertEqual(cache.consultas_evitadas, 1)
        self.assertEqual(b[0]["titulo"], "File:Black hole.jpg")


if __name__ == "__main__":
    unittest.main()
