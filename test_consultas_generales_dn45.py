"""DN-45.1: pruebas de cobertura del catálogo sin solicitudes de red."""
import io
import json
import os
import unittest
from unittest.mock import patch

import consultas_generales_dn45 as wiki
import montar_imagenes_dn45 as visual
import generar_guion_local as guiones


class Respuesta:
    def __init__(self,doc):
        self.bytes=json.dumps(doc).encode("utf-8")
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def geturl(self):return "https://es.wikipedia.org/w/api.php"
    def read(self,n):return self.bytes[:n]


class BusquedasExtensibles(unittest.TestCase):
    def setUp(self):
        wiki.wikipedia_en.cache_clear()

    def test_extrae_asunto_de_preguntas(self):
        casos={
            "Cómo funcionan los espectroscopios":"espectroscopios",
            "Cómo funciona el hormigón":"hormigón",
            "Qué tiene de sorprendente la paleontología":"paleontología",
            "Por qué aparecen los arcoíris":"arcoíris",
            "Cómo se estudian las orcas":"orcas",
        }
        for titulo,esperado in casos.items():
            self.assertEqual(wiki.asunto(titulo),esperado)

    def test_traduccion_de_wikipedia_verificada(self):
        respuesta=Respuesta({
            "query":{"pages":[
                {"title":"Espectroscopio","langlinks":[
                    {"lang":"en","title":"Spectroscope"}]},
                {"title":"Astronomía","langlinks":[
                    {"lang":"en","title":"Astronomy"}]},
            ]}
        })
        with patch.object(wiki.urllib.request,"urlopen",return_value=respuesta) as api:
            self.assertEqual(
                wiki.wikipedia_en("Cómo funcionan los espectroscopios"),
                "Spectroscope"
            )
            self.assertEqual(api.call_count,1)
        self.assertEqual(wiki.consultas_genericas(
            "Cómo funcionan los espectroscopios",wiki.wikipedia_en
        )[0],("Spectroscope",("spectroscope",)))

    def test_rechaza_traduccion_de_otro_tema(self):
        respuesta=Respuesta({"query":{"pages":[
            {"title":"Huracán","langlinks":[
                {"lang":"en","title":"Hurricane"}]},
        ]}})
        with patch.object(wiki.urllib.request,"urlopen",return_value=respuesta):
            self.assertIsNone(wiki.wikipedia_en(
                "Cómo funciona el hormigón"
            ))

    def test_familia_espectroscopios_tiene_busquedas_propias(self):
        plan=visual.plan_busquedas(
            "Cómo funcionan los espectroscopios"
        )
        self.assertGreaterEqual(len(plan),6)
        self.assertTrue(any("spectroscope" in q for q,p in plan))
        self.assertTrue(all("spectro" in " ".join(p) for q,p in plan))
        self.assertFalse(any("underwater" in q for q,p in plan))

    def test_selector_manual_solo_acepta_temas_del_catalogo(self):
        titulo="Cómo funcionan los espectroscopios"
        with patch.dict(os.environ,{"DN_TEMA_PRUEBA":titulo}):
            self.assertEqual(
                guiones.seleccionar_tema([titulo,"Cómo se forma la lluvia"],
                                        [],"dato_nebular"),
                titulo
            )
        with patch.dict(os.environ,{"DN_TEMA_PRUEBA":"tema inventado"}):
            with self.assertRaisesRegex(ValueError,"catálogo"):
                guiones.seleccionar_tema([titulo],[],"dato_nebular")

    def test_instrumento_desconocido_usa_enlace_inglés(self):
        with patch.object(wiki,"consultas_genericas",
                          return_value=[("Concrete",("concrete",))]) as trad:
            p=visual.plan_busquedas("Cómo funciona el hormigón")
            self.assertEqual(p,[("Concrete",("concrete",))])
            trad.assert_called_once()


if __name__=="__main__":
    unittest.main()
