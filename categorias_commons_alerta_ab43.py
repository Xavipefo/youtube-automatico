#!/usr/bin/env python3
"""AB-43.1: recuperar fotografías desde categorías reales de Commons.

Se utiliza cuando buscar por texto no encuentra suficientes archivos.
Solo se aceptan categorías estrechamente relacionadas con el dispositivo
ilustrativo del tema. Nunca usar fotos para acusar a las personas mostradas.
Licencias admitidas: CC0/PD/CC BY con atribución, sin CC BY-SA/NC/ND.
"""
import io
import json
import urllib.parse
import urllib.request

from PIL import Image, ImageOps

from commons_restricciones_dn42 import abrir as abrir_commons
from commons_restricciones_dn42 import estado as estado_commons
from commons_restricciones_dn42 import AGENTE

CATEGORIAS={
    "sms_banco": ("Mobile phones", "People with smartphones", "Smartphones"),
    "sms": ("Mobile phones","People with smartphones"),
    "chats": ("Mobile phones","People with smartphones"),
    "llamadas": ("People with mobile telephones","Mobile phones"),
    "privacidad": ("Mobile phones","Laptop computers"),
    "redes": ("People with smartphones","Mobile phones"),
    "qr": ("QR codes","QR code scanners"),
    "correo": ("Laptop computers","Computer keyboards"),
    "claves": ("Computer keyboards","Laptop computers"),
    "wifi": ("Wireless routers","Wireless networking"),
    "tiendas": ("Credit cards","Laptop computers"),
    "enlaces": ("Laptop computers","Computer keyboards"),
    "malware": ("Laptop computers","Computer keyboards"),
    "copias": ("External hard disk drives","USB flash drives"),
    "empleo": ("Laptop computers","People with smartphones"),
    "embarque": ("Boarding passes","Passports"),
}

# La categoría acredita el tipo de objeto, no una prueba de fraude.
MALOS_TITULOS=(
    "logo","poster","cartoon","drawing","diagram","screenshot",
    "advert","wallpaper","icon","illustration","vector","photomontage",
    "meme","infographic","movie","game","cover art",
)


def _metadatos(pagina,usados):
    from generar_video_nebular import limpiar_html
    from comprobar_calidad_alerta import licencia_tipo
    import re

    info=next(iter(pagina.get("imageinfo",[])),None)
    if not info or info.get("mime") not in ("image/jpeg","image/png"):
        return None
    titulo=str(pagina.get("title","")).strip()
    low=titulo.lower()
    if any(x in low for x in MALOS_TITULOS):
        return None
    fuente=str(info.get("descriptionurl",""))
    uri=urllib.parse.urlsplit(fuente)
    if (not titulo or uri.scheme!="https" or
            uri.hostname!="commons.wikimedia.org" or
            uri.username or uri.password or fuente in usados):
        return None
    url=str(info.get("thumburl") or info.get("url") or "")
    p=urllib.parse.urlsplit(url)
    if p.scheme!="https" or p.hostname!="upload.wikimedia.org":
        return None
    meta=info.get("extmetadata",{}) or {}
    def campo(x):
        return limpiar_html((meta.get(x) or {}).get("value",""))
    lic=campo("LicenseShortName")
    autor=campo("Artist") or "Wikimedia Commons"
    licence_url=campo("LicenseUrl")
    tipo=licencia_tipo(lic)
    if tipo not in ("dominio_publico","atribucion"):
        return None
    if tipo=="atribucion" and (not autor or not licence_url.startswith("https://")):
        return None
    return dict(
        titulo=titulo,fuente=fuente,licencia=lic,
        licencia_url=licence_url,autor=autor,url=url
    )


def buscar_categoria(nombre,usados,max_fotos=4,abrir=abrir_commons,
                     descargar=None):
    if max_fotos<1 or max_fotos>7:
        raise ValueError("Número de fotografías fuera de rango")
    if descargar is None:
        from generar_video_nebular import descargar
    url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({
        "action":"query","generator":"categorymembers",
        "gcmtitle":"Category:"+nombre,"gcmtype":"file",
        "gcmnamespace":6,"gcmlimit":"75",
        "prop":"imageinfo","iiprop":"url|mime|extmetadata",
        "iiurlwidth":1000,"format":"json","formatversion":"2",
    })
    req=urllib.request.Request(url,headers={
        "User-Agent":AGENTE,"Accept":"application/json"
    })
    with abrir(req,timeout=16) as response:
        doc=json.loads(response.read(2_500_000))
    items=[]
    for pagina in doc.get("query",{}).get("pages",[]):
        if len(items)>=max_fotos or estado_commons()["bloqueado"]:
            break
        meta=_metadatos(pagina,usados)
        if not meta:
            continue
        try:
            with Image.open(io.BytesIO(descargar(meta["url"]))) as imagen:
                imagen.load()
                imagen=ImageOps.exif_transpose(imagen)
                if min(imagen.size)<400 or imagen.width*imagen.height>20_000_000:
                    continue
                foto=imagen.convert("RGB")
        except (OSError,ValueError,TimeoutError):
            continue
        usados.add(meta["fuente"])
        items.append((foto,{k:v for k,v in meta.items() if k!="url"}))
    return items


def obtener_desde_categorias(categoria,usados,limite,metodo=buscar_categoria):
    if categoria not in CATEGORIAS:
        return []
    fotos=[]
    for nombre in CATEGORIAS[categoria]:
        if len(fotos)>=limite or estado_commons()["bloqueado"]:
            break
        try:
            archivos=metodo(nombre,usados,max_fotos=limite-len(fotos))
            for imagen,meta in archivos:
                fotos.append((imagen,{**meta,"categoria_commons":nombre}))
        except (OSError,TimeoutError,ValueError) as e:
            print("AB-43.1: categoría",nombre,"no disponible:",
                  str(e)[:90],flush=True)
    return fotos
