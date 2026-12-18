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
    "sms_banco": (
        "Smartphone in hands", "People holding smartphones",
        "People with smartphones", "Mobile phones"
    ),
    "sms": ("Smartphone in hands","People holding smartphones",
            "People with smartphones","Mobile phones"),
    "chats": ("Smartphone in hands","People holding smartphones",
              "People with smartphones"),
    "llamadas": ("People calling with smartphones","People with mobile telephones",
                 "Mobile phones"),
    "privacidad": ("Smartphones","Smartphone in hands", "People with smartphones"),
    "redes": ("People with smartphones","Mobile phones"),
    "qr": ("QR codes","QR code scanners"),
    "correo": ("Laptop computers","People using laptops","E-mail"),
    "claves": ("Computer keyboards","Laptop computers"),
    "wifi": ("Wireless routers","Wireless networking","Routers","Wireless access points","Wi-Fi routers","Home routers","Computer networking equipment"),
    "tiendas": ("Credit cards","Laptop computers"),
    "enlaces": ("Laptop computers","Computer keyboards"),
    "malware": ("Laptop computers","Computer keyboards"),
    "copias": ("External hard disk drives","Network-attached storage",
               "Computer data storage","Data backup"),
    "empleo": ("Laptop computers","People with smartphones"),
    "embarque": ("Boarding passes","Passports"),
    "camaras": ("Surveillance cameras","Security cameras","IP cameras"),
    "juguetes": ("Robot toys","Electronic toys","Toy robots"),
    "consolas": ("Video game consoles","Home video game consoles","Nintendo Switch","PlayStation 4","PlayStation 5","Xbox One","Game controllers","Handheld game consoles"),
    "llaves": ("Security tokens","Two-factor authentication","YubiKey"),
    "robots": ("Robotic vacuum cleaners","Domestic robots","Robot vacuum cleaners"),
    "relojes": ("Smartwatches","Wearable computers","Smart watches"),

}

# La pertenencia a una categoría de Commons es insuficiente:
# una cocina o una conferencia pueden estar categorizadas por un teléfono
# insignificante que aparezca al fondo. Verificar además el nombre.
PALABRAS_VISUALES={
    "sms_banco": ("smartphone","phone","mobile","iphone","cellphone",
                  "cell phone","telephone","telefono","sms","text message",
                  "texting","handset","messaging"),
    "sms": ("smartphone","phone","mobile","iphone","cellphone",
             "cell phone","telephone","telefono","sms","text message","texting"),
    "chats": ("smartphone","phone","mobile","iphone","cellphone",
               "cell phone","telephone","telefono","sms","text message","texting"),
    "llamadas": ("smartphone","phone","mobile","telephone","cellphone",
                  "cell phone","iphone","calling"),
    "privacidad": ("smartphone","iphone","android","mobile phone",
                   "cell phone","app settings","permissions","privacy"),
    "redes": ("smartphone","phone","mobile","laptop","computer",
               "social media"),
    "qr": ("qr code","qrcode","qr-code","qr_code","qr sticker","qr scanner"),
    "correo": ("email","e-mail","laptop","computer","keyboard"),
    "claves": ("password","keyboard","laptop","computer","login"),
    "wifi": ("router","wi-fi","wifi","wireless","access point"),
    "tiendas": ("shopping","payment","credit card","laptop",
                "computer","smartphone"),
    "enlaces": ("browser","internet","computer","laptop","keyboard"),
    "malware": ("computer","laptop","keyboard","antivirus"),
    "copias": ("disk","hard drive","usb","storage","ssd"),
    "empleo": ("laptop","computer","smartphone","phone","interview"),
    "embarque": ("boarding pass","passport","ticket","airport"),
    "camaras": ("security camera","surveillance camera","ip camera","cctv","webcam","camera"),
    "juguetes": ("robot toy","robotic toy","electronic toy","toy robot","remote control toy"),
    "consolas": ("game console","gaming console","video game console","playstation","nintendo switch","xbox"),
    "llaves": ("yubikey","fido","security key","authentication token","hardware token","usb security"),
    "robots": ("roomba","robot vacuum","robotic vacuum","vacuum robot","cleaning robot"),
    "relojes": ("smartwatch","smart watch","apple watch","fitness watch","wearable watch"),

}
# No contextualizar incidentes reales como ejemplos ficticios de fraude.
EXCLUIDOS_ADICIONALES=(
    "shooting","murder","victim","war crime","bombing","terrorist",
    "police report","political rally","president","politician",
    "kitchen","nook","breakfast","conference","presentation",
    "market share","album cover","misinformation",
)


def titulo_pertinente(categoria,titulo):
    import unicodedata
    t=unicodedata.normalize("NFKD",str(titulo).casefold())
    t="".join(c for c in t if not unicodedata.combining(c))
    if any(x in t for x in MALOS_TITULOS + EXCLUIDOS_ADICIONALES):
        return False
    # AB-53: el catálogo de permisos exige un smartphone contemporáneo,
    # no un portátil ni un teléfono de teclas etiquetado como "privacy".
    # AB-55: una imagen de orientación de pantalla puede mencionar
    # "smartphone" sin ser una fotografía útil para el vídeo.
    # AB-77: regresión de la muestra real del 23/11/2026.
    # "Telephone" también es el nombre de un barco, no un teléfono.
    # No son apropiados terminales históricos, disfraces ni colecciones
    # de aparatos para enseñar estafas actuales por llamada.
    if categoria in ("llamadas","sms_banco","sms","chats"):
        ajenos=(
            "sternwheeler","steamboat","paddleboat","riverboat",
            "telephone ship","telephone boat","telephone ferry",
            "mobile phone evolution","phone evolution","phone history",
            "vintage phone","antique phone","rotary phone","payphone",
            "landline","sagem my202","my202x","zombie phone",
            "zombie calling","cosplay","costume","toy phone","phone toy",
            "telephone sculpture","telephone museum","telephone model",
        )
        if any(x in t for x in ajenos):
            return False
    if categoria=="llamadas":
        # La palabra "telephone" sola no basta para identificar un móvil.
        # Admitimos fotos de uso real, llamadas, smartphones y videollamadas.
        actuales=("smartphone","mobile phone","cell phone","cellphone",
                  "iphone","android phone","phone call","calling",
                  "video call","videochat","mobile telephone")
        if not any(x in t for x in actuales):
            return False
    if categoria in ("privacidad","sms_banco","sms","chats","llamadas","redes"):
        diagramas=("portrait vs landscape","landscape orientation",
                   "portrait orientation","screen orientation",
                   "device orientation","mockup","phone outline",
                   "orientation icon","smartphone diagram")
        if any(x in t for x in diagramas):
            return False
    if categoria in ("sms_banco","sms","chats"):
        if any(p in t for p in
               ("keypad","feature phone","rotary","cordless phone",
                "telephone booth","telephone handset")):
            return False
    if categoria=="correo":
        # AB-60: un teclado o una máquina de escribir no explica cómo
        # comprobar el remitente de un correo electrónico.
        prohibidos=("typewriter","flexowriter","keyboard front",
                   "keyboard bottom","keyboard top","keyboards",
                   "computer keyboard","vintage keyboard","old keyboard")
        if any(p in t for p in prohibidos):
            return False
        if "keyboard" in t and not any(
            p in t for p in ("laptop","notebook","email","mail","inbox")
        ):
            return False
    # AB-61: una memoria USB antigua o un concentrador de puertos no
    # demuestra cómo crear, versionar o recuperar copias de seguridad.
    if categoria=="qr":
        # AB-68: los QR en pasteles y pinturas corporales y los lectores
        # de códigos de barras no muestran los riesgos de un QR en la web.
        no_aptos=("body painting","tattoo","cupcake","cup cake",
                  "birthday cake","cake topper","pastry","dessert",
                  "barcode scanner","ccd barcode","bar code scanner",
                  "qr code art","qr code tattoo","qr code dress")
        if any(x in t for x in no_aptos):
            return False
    if categoria=="copias":
        veto=("usb stick", "usb flash disk", "usb flash drive", "usb hub",
              "usb hubs", "pen drive", "thumb drive", "memory stick",
              "hub connected", "usb key")
        if any(x in t for x in veto):
            return False
    if categoria=="privacidad":
        no_aptos=("laptop","notebook computer","keypad","feature phone",
                   "computer keyboard","desktop computer","cordless phone")
        if any(p in t for p in no_aptos):
            return False
        return any(p in t for p in
                   ("smartphone","iphone","android","mobile phone",
                    "cell phone","mobile telephone"))
    opciones=PALABRAS_VISUALES.get(categoria,())
    return any(opcion in t for opcion in opciones)


# La categoría acredita el tipo de objeto, no una prueba de fraude.
MALOS_TITULOS=(
    "logo","poster","cartoon","drawing","diagram","screenshot",
    "advert","wallpaper","icon","illustration","vector","photomontage",
    "meme","infographic","movie","game","cover art",
)


def descargar_wikimedia(url,limite=9_000_000):
    """Descarga miniaturas desde los dos CDN oficiales verificando redirects."""
    urlpart=urllib.parse.urlsplit(str(url))
    permitidos={"upload.wikimedia.org","thumb.wikimedia.org"}
    if (urlpart.scheme!="https" or urlpart.hostname not in permitidos
            or urlpart.username or urlpart.password):
        raise ValueError("La fotografía debe proceder del CDN oficial de Commons")
    peticion=urllib.request.Request(
        url,headers={"User-Agent":AGENTE,"Accept":"image/jpeg,image/png"}
    )
    with abrir_commons(peticion,timeout=17) as respuesta:
        destino=urllib.parse.urlsplit(respuesta.geturl())
        if (destino.scheme!="https" or destino.hostname not in permitidos
                or destino.username or destino.password):
            raise ValueError("Redirección fotográfica fuera de Wikimedia")
        datos=respuesta.read(limite+1)
    if len(datos)>limite:
        raise ValueError("Imagen demasiado grande para el montaje")
    return datos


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
    if (p.scheme!="https" or
            p.hostname not in ("upload.wikimedia.org","thumb.wikimedia.org") or
            p.username or p.password):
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
                     descargar=None,categoria="sms_banco"):
    if max_fotos<1 or max_fotos>7:
        raise ValueError("Número de fotografías fuera de rango")
    if descargar is None:
        descargar=descargar_wikimedia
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
        if not meta or not titulo_pertinente(categoria,meta["titulo"]):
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


# Ficheros identificados por su propio título, con la licencia
# comprobada en cada descarga (nunca se presupone una licencia).
CURADAS_TELEFONO=(
    "File:Man using smartphone.jpg",
    "File:Smart phone device.jpg",
    "File:Woman on a mobile phone (37225642100).jpg",
    "File:Organizer with smartphone.jpg",
    "File:Editing on a phone.jpg",
    "File:Keypad mobile phone.jpg",
    "File:Wikipedia mobile on Android.jpg",
    "File:Persona con telefono.jpg",
    "File:A man using a cell phone to take a photo.jpg",
)


def buscar_curadas(categoria,usados,max_fotos=5,
                   abrir=abrir_commons,descargar=None):
    """Banco de imágenes de teléfonos sujeto a validación de metadatos."""
    if categoria not in {
        "sms_banco","sms","chats","llamadas","redes","privacidad"
    } or max_fotos<=0:
        return []
    if descargar is None:
        descargar=descargar_wikimedia
    params=urllib.parse.urlencode({
        "action":"query","titles":"|".join(CURADAS_TELEFONO),
        "prop":"imageinfo","iiprop":"url|mime|extmetadata",
        "iiurlwidth":1000,"format":"json","formatversion":2,
    })
    req=urllib.request.Request(
        "https://commons.wikimedia.org/w/api.php?"+params,
        headers={"User-Agent":AGENTE,"Accept":"application/json"}
    )
    with abrir(req,timeout=18) as response:
        data=json.loads(response.read(2_500_000))
    salida=[]
    descartes={"metadatos":0,"titulo":0,"descarga":0}
    paginas=data.get("query",{}).get("pages",[])
    print("AB-44: Wikimedia ficheros devueltos:",len(paginas),
          "ejemplos:",[
              (x.get("title","")[:45],x.get("missing",False),
               bool(x.get("imageinfo")))
              for x in paginas[:4]
          ],flush=True)
    for pos,pagina in enumerate(paginas):
        if pos<3:
            info=next(iter(pagina.get("imageinfo",[])),{})
            meta_debug=info.get("extmetadata",{}) or {}
            print("AB-44: diagnóstico Commons",str(pagina.get("title",""))[:55],
                  "mime",info.get("mime"),
                  "desc",urllib.parse.urlsplit(info.get("descriptionurl","")).hostname,
                  "thumb",urllib.parse.urlsplit(info.get("thumburl","")).hostname,
                  "source",urllib.parse.urlsplit(info.get("url","")).hostname,
                  "license",(meta_debug.get("LicenseShortName") or {}).get("value"),
                  "artist",bool(meta_debug.get("Artist")),
                  flush=True)
        if len(salida)>=max_fotos or estado_commons()["bloqueado"]:
            break
        meta=_metadatos(pagina,usados)
        if not meta:
            descartes["metadatos"]+=1
            continue
        if not titulo_pertinente(categoria,meta["titulo"]):
            descartes["titulo"]+=1
            continue
        try:
            with Image.open(io.BytesIO(descargar(meta["url"]))) as im:
                im.load()
                im=ImageOps.exif_transpose(im)
                if min(im.size)<400 or im.width*im.height>20_000_000:
                    continue
                foto=im.convert("RGB")
        except (OSError,ValueError,TimeoutError):
            descartes["descarga"]+=1
            continue
        usados.add(meta["fuente"])
        salida.append((foto,{
            **{k:v for k,v in meta.items() if k!="url"},
            "categoria_commons":"ficheros_curados",
        }))
    print("AB-44: fotos curadas válidas",len(salida),
          "descartes",descartes,flush=True)
    return salida


def obtener_desde_categorias(categoria,usados,limite,metodo=buscar_categoria):
    if categoria not in CATEGORIAS:
        return []
    fotos=[]
    if categoria in {"sms_banco","sms","chats","llamadas","redes","privacidad"}:
        try:
            fotos.extend(buscar_curadas(categoria,usados,max_fotos=limite))
        except (OSError,TimeoutError,ValueError) as error:
            print("AB-44: banco curado no disponible:",
                  str(error)[:90],flush=True)
    if len(fotos)>=limite:
        return fotos
    for nombre in CATEGORIAS[categoria]:
        if len(fotos)>=limite or estado_commons()["bloqueado"]:
            break
        try:
            archivos=metodo(nombre,usados,max_fotos=limite-len(fotos),
                            categoria=categoria)
            for imagen,meta in archivos:
                fotos.append((imagen,{**meta,"categoria_commons":nombre}))
        except (OSError,TimeoutError,ValueError) as e:
            print("AB-43.1: categoría",nombre,"no disponible:",
                  str(e)[:90],flush=True)
    return fotos
