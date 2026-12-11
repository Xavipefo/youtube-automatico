import tempfile,unittest
from pathlib import Path
from PIL import Image
from ilustraciones_dn110 import crear,validar
from proveedor_inaturalist_dn112 import taxon

class DN126(unittest.TestCase):
    def test_cuatro_nuevos_esquemas_distintos(self):
        for tema in ("Cómo se estudian los glóbulos rojos","Qué son las ondas gravitacionales en términos sencillos","Por qué el cielo cambia de color al atardecer","Por qué algunos materiales brillan en la oscuridad"):
            with self.subTest(tema=tema):
                fotos=crear(tema)
                self.assertEqual(len(fotos),3)
                self.assertEqual(len({f["imagen"].tobytes() for f in fotos}),3)
                self.assertTrue(all(validar(tema,f["atribucion"]) for f in fotos))
                self.assertTrue(all(f["atribucion"]["origen"]=="generado_localmente" for f in fotos))
    def test_no_asignar_taxon_inventado(self):
        self.assertEqual(taxon("Cómo vive el oso polar"),"Ursus maritimus")
        self.assertIsNone(taxon("Cómo vive un oso"))
