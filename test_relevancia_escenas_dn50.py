"""DN-50: la prioridad visual debe ser verificable, no semántica inventada."""
import unittest
from relevancia_escenas_dn50 import medir, resumen
from montar_imagenes_dn45 import asignar_fotos


def foto(titulo, consulta):
    return {"atribucion":{"titulo":titulo},"consulta":consulta}


class RelevanciaDN50(unittest.TestCase):
    def test_bilingue_prioriza_foto_dorsal_en_escena_dorsal(self):
        f=[
            foto("File:Orca breaching near ocean.jpg","Orca breaching"),
            foto("File:Orcinus orca dorsal fin at sea.jpg","Orcinus orca"),
            foto("File:Orca pod near Iceland.jpg","killer whale pod"),
        ]
        plan=[{"frase":"La aleta dorsal de las orcas ayuda a identificarlas"}]
        self.assertEqual(asignar_fotos(plan,f)[0],1)

    def test_equilibra_fotos_repetidas_e_impide_inmediatas(self):
        fotos=[foto(f"File:Orca {x}.jpg","orca") for x in ("A","B","C")]
        plan=[{"frase":"Las orcas nadan en el océano"} for _ in range(15)]
        indices=asignar_fotos(plan,fotos)
        self.assertTrue(all(a!=b for a,b in zip(indices,indices[1:])))
        self.assertGreaterEqual(len(set(indices)),3)

    def test_informa_baja_coincidencia_sin_inventar_imagenes(self):
        f=[foto("File:Orcinus orca dorsal fin.jpg","orca")]
        plan=[{"frase":"Se analiza la temperatura del telescopio"}]
        informe=resumen(plan,f,[0])
        self.assertEqual(informe["escenas_sin_coincidencia_de_titulo"],1)
        self.assertTrue(informe["escenas"][0]["requiere_revision"])
        self.assertIn("Revisar fotografías",informe["advertencia"])

    def test_arcoiris_es_rainbow_y_no_queda_todo_sin_coincidencia(self):
        fotos=[foto("File:Rainbow with reflection - NOAA.jpg","rainbow")]
        plan=[{"frase":"El agua separa la luz en colores"}]
        reporte=resumen(plan,fotos,[0],tema="Por qué aparecen los arcoíris")
        self.assertEqual(reporte["escenas_sin_coincidencia_de_titulo"],0)
        self.assertTrue(reporte["escenas"][0]["solo_contexto_general"])

    def test_flamencos_son_relevantes_a_tema_sin_aparecer_en_cada_frase(self):
        fotos=[foto("File:Greater Flamingo Phoenicopterus roseus.jpg",
                    "Greater Flamingo")]
        escenas=[{"frase":"Comen algas con pigmentos carotenoides"}]
        reporte=resumen(escenas,fotos,[0],
                        tema="Cómo consiguen su color los flamencos")
        self.assertEqual(reporte["escenas_sin_coincidencia_de_titulo"],0)
        self.assertTrue(reporte["escenas"][0]["solo_contexto_general"])
        self.assertFalse(reporte["escenas"][0]["frase_especifica"])

    def test_coincidencia_explicable_con_titulo(self):
        result=medir("Las orcas muestran la aleta dorsal",
                     "File:Orcinus orca dorsal fin.jpg","Orcinus orca")
        self.assertIn("dorsal",result["coincidencias_titulo"])
        self.assertGreater(result["puntuacion"],0)


if __name__=="__main__":
    unittest.main()
