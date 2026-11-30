import unittest
from montar_imagenes_dn45 import plan_busquedas, validar_titulo

class DN106(unittest.TestCase):
    def test_cinco_temas_bloqueados(self):
        for tema in ["Cómo detectan los ojos la luz con poca iluminación","Por qué algunos peces viven bajo el hielo","Por qué los dedos se arrugan dentro del agua","Qué hace que algunas personas estornuden con la luz","Cómo consigue el cuerpo mantener su temperatura"]:
            with self.subTest(tema=tema):
                plan=plan_busquedas(tema)
                self.assertGreaterEqual(len(plan),6)
                self.assertTrue(all(c and p for c,p in plan))
                self.assertFalse(any(validar_titulo(tema,"File:Movie poster.jpg",p) for c,p in plan))
    def test_pez_no_es_paisaje_generico(self):
        tema="Por qué algunos peces viven bajo el hielo"
        plan=plan_busquedas(tema)
        self.assertTrue(any("icefish" in c.lower() for c,p in plan))
        self.assertFalse(any(validar_titulo(tema,"File:Ocean landscape.jpg",p) for c,p in plan))
