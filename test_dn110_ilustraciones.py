import unittest
from unittest.mock import patch
from PIL import Image
from ilustraciones_dn110 import crear, validar
from montar_imagenes_dn45 import buscar_banco
from visuales_evidencia_dn109 import validar as evidencia

class DN110(unittest.TestCase):
    def test_ilustraciones_tematicas_y_trazables(self):
        for tema in ("Cómo detecta la lengua diferentes sabores","Cómo consigue una planta seguir la luz","Por qué vemos un lápiz torcido dentro del agua","Cómo se comprime la información de una fotografía","Por qué algunos olores despiertan recuerdos"):
            fotos=crear(tema)
            self.assertEqual(len(fotos),3)
            self.assertEqual(len({f["imagen"].tobytes() for f in fotos}),3)
            self.assertTrue(all(f["imagen"].size==(720,1280) for f in fotos))
            self.assertTrue(all(validar(tema,f["atribucion"]) for f in fotos))
            self.assertFalse(validar("Orcas",fotos[0]["atribucion"]))
            self.assertFalse(validar(tema,{**fotos[0]["atribucion"],"fuente":"https://example.com/falsa"}))
    def test_proveedor_bloqueado_respaldo_original(self):
        tema="Cómo se comprime la información de una fotografía"
        with patch("montar_imagenes_dn45.estado_commons",return_value={"bloqueado":True}):
            fotos,avisos=buscar_banco(tema,"")
            self.assertEqual(len(fotos),3)
            self.assertTrue(all(evidencia(tema,f["atribucion"],f["pistas"]) for f in fotos))
    def test_no_inventar_temas(self):
        self.assertEqual(crear("Orcas"),[])
