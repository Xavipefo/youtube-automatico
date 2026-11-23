"""AB-43: selección gratuita Commons, licencias y ambas variantes A/B.

Todos los recursos de estas pruebas son sintéticos; no se contacta a Commons
ni se afirma haber recibido fotos reales hasta el preflight de GitHub.
"""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import imagenes_commons_alerta_ab43 as commons
import categorias_commons_alerta_ab43 as categorias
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
        with (
            patch.object(commons,"estado_commons",return_value={"bloqueado":False}),
            patch.object(categorias,"obtener_desde_categorias",return_value=[]),
        ):
            with self.assertRaisesRegex(RuntimeError,"solo 0 de 4"):
                commons.obtener(TEMA,"sms_banco",buscar=fake_licencia)

    def test_categoria_wikimedia_descarga_fotos_reales_simuladas(self):
        datos={"query":{"pages":[]}}
        for i in range(1,6):
            datos["query"]["pages"].append({
                "title":f"File:Person using mobile phone {i}.jpg",
                "imageinfo":[{
                    "mime":"image/jpeg",
                    "descriptionurl":f"https://commons.wikimedia.org/wiki/File:Phone_{i}.jpg",
                    "thumburl":f"https://upload.wikimedia.org/wikipedia/commons/thumb/phone_{i}.jpg",
                    "extmetadata":{
                        "LicenseShortName":{"value":"CC BY 4.0"},
                        "Artist":{"value":"Author"},
                        "LicenseUrl":{"value":"https://creativecommons.org/licenses/by/4.0/"},
                    },
                }]
            })
        class Respuesta:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def read(self,num):return json.dumps(datos).encode()
        imagen=Image.new("RGB",(820,1000),(30,90,125))
        buf=io.BytesIO()
        imagen.save(buf,"JPEG")
        def bajar(url):
            return buf.getvalue()
        usados=set()
        with patch.object(categorias,"estado_commons",return_value={"bloqueado":False}):
            imgs=categorias.buscar_categoria(
                "Mobile phones",usados,max_fotos=4,
                abrir=lambda req,timeout: Respuesta(),descargar=bajar
            )
        self.assertEqual(len(imgs),4)
        self.assertEqual(len(usados),4)
        self.assertTrue(all(i.size==(820,1000) for i,m in imgs))

    def test_filtro_rechaza_fotos_de_cocinas_y_conferencias(self):
        ejemplos_rechazados=(
            "File:Breakfast Nook - North Vancouver.jpg",
            "File:Albert-László Barabási giving a presentation.jpg",
            "File:Text message MSU shooting.jpg",
            "File:Aroundly app influencer, guida turistica.jpg",
        )
        for titulo in ejemplos_rechazados:
            self.assertFalse(
                categorias.titulo_pertinente("sms_banco",titulo),titulo
            )
        ejemplos_admitidos=(
            "File:Woman with smartphone.jpg",
            "File:Person holding mobile phone 2020.jpg",
            "File:Smartphone in hands.jpg",
            "File:SMS displayed on phone.jpg",
        )
        for titulo in ejemplos_admitidos:
            self.assertTrue(
                categorias.titulo_pertinente("sms_banco",titulo),titulo
            )

    def test_copias_rechaza_usb_antiguos_y_hubs(self):
        rechazar=(
            "File:DisgoLite USB stick 28mb 1.jpg",
            "File:4 USB hubs connected to several devices.JPG",
            "File:CD-R King USB Flash Disk AX Series 16GB.jpg",
        )
        for titulo in rechazar:
            self.assertFalse(categorias.titulo_pertinente(
                "copias",titulo),titulo)
        self.assertTrue(categorias.titulo_pertinente(
            "copias","File:External hard disk drives for data storage.jpg"))
        self.assertNotIn("USB flash drives",categorias.CATEGORIAS["copias"])

    def test_qr_real_no_acepta_pasteles_pintura_ni_lectores_de_barras(self):
        rechazar=(
            "File:Body painting - QR code.jpg",
            "File:QR Code Cupcake (3985603967).jpg",
            "File:CCD Barcode Scanner-1.jpg",
            "File:QR code tattoo on arm.jpg",
        )
        for titulo in rechazar:
            self.assertFalse(categorias.titulo_pertinente(
                "qr",titulo),titulo)
        for titulo in (
            "File:QR code sign at parking meter.jpg",
            "File:Smartphone scanning QR code.jpg",
        ):
            self.assertTrue(categorias.titulo_pertinente(
                "qr",titulo),titulo)

    def test_cdn_thumbnail_oficial_y_redireccion_segura(self):
        self.assertIsNotNone(categorias._metadatos({
            "title":"File:Man using smartphone.jpg",
            "imageinfo":[{
                "mime":"image/jpeg",
                "descriptionurl":"https://commons.wikimedia.org/wiki/File:Smartphone.jpg",
                "thumburl":"https://thumb.wikimedia.org/x/phone.jpg",
                "extmetadata":{
                    "LicenseShortName":{"value":"CC BY 4.0"},
                    "Artist":{"value":"Fotógrafo"},
                    "LicenseUrl":{"value":"https://creativecommons.org/licenses/by/4.0/"},
                }
            }]
        },set()))
        with self.assertRaisesRegex(ValueError,"CDN oficial"):
            categorias.descargar_wikimedia(
                "https://thumb.wikimedia.org.evil.test/phone.jpg"
            )
        class Respuesta:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def geturl(self): return "https://evil.invalid/foto.jpg"
            def read(self,n): return b"dummy"
        with patch.object(categorias,"abrir_commons",
                          return_value=Respuesta()):
            with self.assertRaisesRegex(ValueError,"Redirección"):
                categorias.descargar_wikimedia(
                    "https://thumb.wikimedia.org/phone.jpg"
                )

    def test_ficheros_curados_exigen_licencia_y_titulo(self):
        datos={"query":{"pages":[]}}
        for i,nombre in enumerate((
            "File:Man using smartphone.jpg",
            "File:Smart phone device.jpg",
            "File:Organizer with smartphone.jpg",
            "File:Wikipedia mobile on Android.jpg",
        )):
            datos["query"]["pages"].append({
                "title":nombre,
                "imageinfo":[{
                    "mime":"image/jpeg",
                    "descriptionurl":(
                        "https://commons.wikimedia.org/wiki/File:Phone_"+str(i)+".jpg"
                    ),
                    "thumburl":(
                        "https://upload.wikimedia.org/wikipedia/commons/"
                        "thumb/phone_"+str(i)+".jpg"
                    ),
                    "extmetadata":{
                        "LicenseShortName":{"value":"CC BY 4.0"},
                        "Artist":{"value":"Autor de prueba"},
                        "LicenseUrl":{"value":
                            "https://creativecommons.org/licenses/by/4.0/"},
                    },
                }]
            })
        class Resultado:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self,n): return json.dumps(datos).encode()
        img=Image.new("RGB",(900,1000),(45,80,100))
        buf=io.BytesIO()
        img.save(buf,"JPEG")
        usados=set()
        with patch.object(categorias,"estado_commons",
                          return_value={"bloqueado":False}):
            fotos=categorias.buscar_curadas(
                "sms_banco",usados,max_fotos=4,
                abrir=lambda req,timeout:Resultado(),
                descargar=lambda url:buf.getvalue(),
            )
        self.assertEqual(len(fotos),4)
        self.assertEqual(len(usados),4)
        self.assertTrue(all(
            categorias.titulo_pertinente("sms_banco",meta["titulo"])
            for _,meta in fotos
        ))

    def test_categoria_completa_banco_si_busqueda_no_basta(self):
        def solo_una(consulta,pistas,usados):
            if usados:
                return None
            return simular(consulta,pistas,usados)
        extras=[]
        for i in range(2,6):
            im,meta=simular("smartphone",("smartphone",),set(
                f"https://commons.wikimedia.org/wiki/File:Smartphone_{k}.jpg"
                for k in range(1,i)
            ))
            extras.append((im,{**meta,"categoria_commons":"Mobile phones"}))
        with (
            patch.object(commons,"estado_commons",return_value={"bloqueado":False}),
            patch.object(categorias,"obtener_desde_categorias",return_value=extras),
        ):
            fotos,_=commons.obtener(TEMA,"sms_banco",buscar=solo_una)
        self.assertGreaterEqual(len(fotos),4)
        self.assertEqual(len({x["fuente"] for x in fotos}),len(fotos))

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
