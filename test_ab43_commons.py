"""AB-43: selección gratuita Commons, licencias y ambas variantes A/B.

Todos los recursos de estas pruebas son sintéticos; no se contacta a Commons
ni se afirma haber recibido fotos reales hasta el preflight de GitHub.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import imagenes_commons_alerta_ab43 as commons
import imagenes_tematicas_alerta_ab42 as selector
import comprobar_montaje_ab42 as qa
from comprobar_calidad_alerta import parsear_creditos
from test_ab42_montaje import TEMA


def simular(consulta, pistas, usados):
    i=len(usados)+1
    return (
        Image.new("RGB",(900,1050),(20+i*17,60+i*12,130)),
        {
            "titulo":f"File:Smartphone photograph {i}.jpg",
            "autor":"Foto de prueba "+str(i),
            "fuente":f"https://commons.wikimedia.org/wiki/File:Smartphone_{i}.jpg",
            "licencia":"CC BY 4.0",
            "licencia_url":"https://creativecommons.org/licenses/by/4.0/",
        }
    )


class WikimediaGratis(unittest.TestCase):
    def test_banco_de_4_fotos_sin_api_y_sin_fuentes_falsas(self):
        with patch.object(commons,"estado_commons",return_value={"bloqueado":False}):
            fotos,avisos=commons.obtener(TEMA,"sms_banco",buscar=simular)
        self.assertGreaterEqual(len(fotos),4)
        self.assertEqual(len({f["fuente"] for f in fotos}),len(fotos))
        self.assertTrue(all(f["proveedor"]=="commons" for f in fotos))
        self.assertTrue(all(f["licencia"]=="CC BY 4.0" for f in fotos))
        self.assertTrue(all(f["categoria"]=="sms_banco" for f in fotos))

    def test_selector_sin_pexels_prefiere_commons(self):
        with (
            patch.dict(os.environ,{"PEXELS_API_KEY":""}),
            patch.object(commons,"obtener",return_value=([1,2,3,4],[])) as obtener
        ):
            res=selector.seleccionar(TEMA)
            self.assertEqual(res[0],[1,2,3,4])
            obtener.assert_called_once_with(TEMA,"sms_banco",minimo=4)

    def test_url_extraña_y_licencias_rechazadas(self):
        self.assertFalse(commons._host(
            "https://commons.wikimedia.org.evil.invalid/wiki/File:X"))
        self.assertFalse(commons._host("http://commons.wikimedia.org/wiki/File:X"))
        def fake_licencia(consulta,pistas,usados):
            im,meta=simular(consulta,pistas,usados)
            meta["licencia"]="CC BY-SA 4.0"
            return im,meta
        with patch.object(commons,"estado_commons",return_value={"bloqueado":False}):
            with self.assertRaisesRegex(RuntimeError,"solo 0 de 4"):
                commons.obtener(TEMA,"sms_banco",buscar=fake_licencia)

    def test_creditos_wikimedia_y_comprobador_licencias(self):
        with patch.object(commons,"estado_commons",return_value={"bloqueado":False}):
            fotos,_=commons.obtener(TEMA,"sms_banco",buscar=simular)
        texto="\n\n".join(
            "Archivo: "+f["titulo"]+"\n"
            "Autor: "+f["autor"]+"\n"
            "Licencia: "+f["licencia"]+"\n"
            "Licencia URL: "+f["licencia_url"]+"\n"
            "Fuente: "+f["fuente"] for f in fotos
        )
        errores=[]
        creditos=parsear_creditos(texto,errores)
        self.assertFalse(errores,errores)
        self.assertEqual(len(creditos),len(fotos))
        self.assertTrue(all(c["proveedor"]=="commons" for c in creditos))

    def test_alternancia_ab42_permanece_intacta(self):
        from experimento_minijuego_ab42 import asignar,BASELINE
        v=[
            asignar(["ok"]*(BASELINE+i),"alterno")["variante"]
            for i in range(14)
        ]
        self.assertEqual(v.count("con_minijuego"),7)
        self.assertEqual(v.count("sin_minijuego"),7)

    def test_cortacircuitos_no_bloquea_licencia_inventada(self):
        with patch.object(commons,"estado_commons",return_value={"bloqueado":True}):
            def no_debe_llamar(*args):
                raise AssertionError("No se debe llamar a Wikimedia en 429")
            with self.assertRaisesRegex(RuntimeError,"solo 0 de 4"):
                commons.obtener(TEMA,"sms_banco",buscar=no_debe_llamar)


if __name__=="__main__":
    unittest.main()
