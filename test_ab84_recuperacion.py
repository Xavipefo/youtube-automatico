import unittest
from unittest.mock import patch
from PIL import Image
from descarga_resiliente_bv124 import Enfriamiento
from imagenes_tematicas_alerta_ab42 import seleccionar,SinRedirecciones
from imagenes_commons_alerta_ab43 import obtener
class AB84(unittest.TestCase):
    def test_siete_categorias_con_consultas_commons(self):
        from test_ab83_categorias import CASOS
        for tema,cat in CASOS:
            vistas=[]
            def buscar(q,p,u):
                vistas.append(q)
                return None
            with self.subTest(tema=tema),patch("imagenes_commons_alerta_ab43.estado_commons",return_value={"bloqueado":False}),patch("categorias_commons_alerta_ab43.obtener_desde_categorias",return_value=[]):
                with self.assertRaises(RuntimeError):obtener(tema,cat,buscar=buscar)
                self.assertTrue(vistas)
                self.assertNotIn("intimate"," ".join(vistas).lower())
    def test_pexels_limitado_pasa_a_commons(self):
        fotos=[{"imagen":Image.new("RGB",(500,700),c),"fuente":str(i)} for i,c in enumerate(("red","green","blue","yellow"))]
        with patch("imagenes_tematicas_alerta_ab42.buscar_pexels",side_effect=Enfriamiento("429")) as buscar,patch("imagenes_commons_alerta_ab43.obtener",return_value=(fotos,[])) as alt:
            r,_=seleccionar("Cómo detectar un SMS falso del banco",key="ficticia")
            self.assertEqual(len(r),4)
            self.assertEqual(buscar.call_count,1)
            alt.assert_called_once()
    def test_no_redireccion_con_credencial(self):
        with self.assertRaises(ValueError):SinRedirecciones().redirect_request(None,None,302,"",{},"https://otro.invalid")
