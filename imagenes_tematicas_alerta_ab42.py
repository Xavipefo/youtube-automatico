#!/usr/bin/env python3
"""AB-42: fotografías Pexels relacionadas con riesgos digitales.

Fuentes y licencia: https://www.pexels.com/license/
Los resultados son fotografías ILUSTRATIVAS (no pruebas del fraude).
No se fabrican capturas de bancos ni se usa material de personas para
atribuirles delitos. Sin fotografías relevantes no se crea Short.
"""
import io
import json
import os
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

MIN_FOTOS=4
MAX_FOTOS=7
MAX_BUSQUEDAS=8
LICENCIA="Pexels License"
URL_LICENCIA="https://www.pexels.com/license/"

# Consultas específicas y evidencias visuales comprobables en alt.
# Una foto muestra un dispositivo o situación; NO valida el mensaje narrado.
PERFILES={
    "sms_banco": (
        ("person reading text message smartphone",("phone","mobile","smartphone","message")),
        ("online banking mobile phone",("bank","phone","mobile")),
        ("smartphone notification close up",("phone","notification","smartphone")),
        ("person holding cellphone close up",("phone","mobile","cell")),
        ("digital banking laptop smartphone",("phone","laptop","bank")),
    ),
    "sms": (
        ("person text messaging smartphone",("phone","message","mobile")),
        ("smartphone message close up",("phone","smartphone","message")),
        ("phone screen texting",("phone","mobile","texting")),
        ("smartphone notification person",("phone","smartphone")),
        ("person checking mobile phone",("phone","mobile")),
    ),
    "qr": (
        ("qr code smartphone scanning",("qr","code","phone","smartphone")),
        ("mobile phone scanning qr code",("qr","phone","mobile")),
        ("qr code payment phone",("qr","phone","code")),
        ("phone camera scanning barcode",("camera","barcode","phone")),
        ("qr code table restaurant",("qr","code")),
    ),
    "correo": (
        ("person checking email laptop",("email","laptop","computer")),
        ("email inbox computer screen",("email","computer","laptop")),
        ("laptop email writing desk",("email","laptop","computer")),
        ("person reading email on laptop",("email","laptop","computer")),
        ("computer keyboard email notification",("computer","keyboard","email")),
    ),
    "claves": (
        ("password login laptop",("password","login","laptop","computer")),
        ("password smartphone login",("password","phone","mobile","login")),
        ("computer security login",("security","computer","login")),
        ("person typing laptop keyboard",("laptop","keyboard","typing")),
        ("digital lock computer security",("lock","computer","security")),
    ),
    "wifi": (
        ("wireless wifi router close up",("wifi","router","wireless")),
        ("person using laptop cafe wifi",("laptop","cafe","computer")),
        ("wifi router internet connection",("wifi","router","wireless")),
        ("person using laptop public cafe",("laptop","cafe","computer")),
        ("wireless network router home",("router","wifi","network")),
    ),
    "tiendas": (
        ("person shopping online laptop",("shopping","laptop","computer")),
        ("online payment smartphone",("payment","phone","mobile")),
        ("credit card online shopping",("card","shopping","payment")),
        ("shopping website laptop",("shopping","laptop","computer")),
        ("person browsing online store phone",("shopping","phone","mobile")),
    ),
    "llamadas": (
        ("person answering phone call",("phone","call","mobile")),
        ("person talking smartphone",("phone","mobile","call")),
        ("person receiving call cellphone",("phone","call","cell")),
        ("person using smartphone headset",("phone","smartphone")),
        ("hand holding mobile phone",("phone","mobile")),
    ),
    "redes": (
        ("person using social media smartphone",("social","phone","smartphone")),
        ("social network phone screen",("social","phone","smartphone")),
        ("person scrolling mobile phone",("phone","mobile")),
        ("smartphone social media apps",("phone","social","apps")),
        ("person using smartphone laptop",("phone","laptop","smartphone")),
    ),
    "privacidad": (
        ("person checking smartphone app settings",("smartphone","phone","settings")),
        ("smartphone app permissions screen",("smartphone","permission","settings")),
        ("person using smartphone privacy settings",("smartphone","privacy","settings")),
        ("android phone permissions settings",("phone","permissions","settings")),
        ("modern smartphone application settings",("smartphone","apps","settings")),
    ),
    "enlaces": (
        ("person browsing website laptop",("website","laptop","computer")),
        ("person using internet smartphone",("phone","internet","mobile")),
        ("web browser computer screen",("computer","browser","laptop")),
        ("person clicking link laptop",("laptop","computer","link")),
        ("person typing laptop keyboard",("keyboard","computer","laptop")),
    ),
    "malware": (
        ("computer cybersecurity malware",("computer","security","cyber")),
        ("laptop cyber security",("laptop","security","cyber")),
        ("hacker computer keyboard dark",("computer","keyboard","laptop")),
        ("computer protection antivirus",("computer","security","protection")),
        ("laptop lock security",("laptop","security","computer")),
    ),
    "copias": (
        ("external hard drive computer",("drive","computer","hard")),
        ("cloud backup laptop",("cloud","computer","laptop")),
        ("person backing up laptop",("laptop","computer","drive")),
        ("usb drive laptop",("usb","laptop","drive")),
        ("data storage hard drives",("drive","hard","storage")),
    ),
    "empleo": (
        ("person job interview laptop",("job","interview","laptop")),
        ("person job searching computer",("job","computer","laptop")),
        ("person writing resume laptop",("resume","laptop","computer")),
        ("working from home laptop",("laptop","computer","working")),
        ("person phone job interview",("phone","interview","job")),
    ),
    "embarque": (
        ("boarding pass airplane ticket phone",("boarding","ticket","passport","phone")),
        ("boarding pass passport travel",("boarding","passport","ticket")),
        ("boarding pass mobile phone airport",("boarding","phone","airport")),
        ("airline boarding pass ticket",("boarding","ticket","airline")),
        ("passport airport boarding pass",("passport","boarding","airport")),
    ),
    "chats": (
        ("person messaging smartphone chat",("phone","message","chat","mobile")),
        ("phone texting chat screen",("phone","texting","message")),
        ("person using whatsapp smartphone",("phone","smartphone","chat")),
        ("person typing on phone",("phone","smartphone","mobile")),
        ("people messaging on smartphones",("phone","smartphone","mobile")),
    ),
    "camaras": (
        ("smart home security camera", ("camera","security")),
        ("surveillance camera installed on wall", ("surveillance","camera")),
        ("IP camera indoor home", ("camera","home")),
        ("CCTV security camera device", ("camera","security")),
    ),
    "juguetes": (
        ("electronic robot toy", ("toy","robot")),
        ("robotic toy in home", ("robot","toy")),
        ("remote controlled toy", ("toy","remote")),
        ("interactive electronic toy", ("toy","electronic")),
    ),
    "consolas": (
        ("video game console controller", ("game","console")),
        ("gaming console home setup", ("gaming","console")),
        ("console gamepad on table", ("game","controller")),
        ("nintendo switch console", ("console","switch")),
    ),
    "llaves": (
        ("FIDO security key USB", ("security","key")),
        ("hardware authentication key", ("authentication","key")),
        ("Yubikey USB security", ("yubikey","security")),
        ("two factor security key device", ("security","key")),
    ),
    "robots": (
        ("robot vacuum cleaner home", ("robot","vacuum")),
        ("robotic vacuum cleaner on floor", ("robot","vacuum")),
        ("home cleaning robot device", ("robot","cleaning")),
        ("domestic robot vacuum", ("robot","vacuum")),
    ),
    "relojes": (
        ("smartwatch on wrist", ("smartwatch","wrist")),
        ("smart watch display", ("watch","smart")),
        ("fitness smartwatch device", ("watch","smart")),
        ("digital smart wrist watch", ("smartwatch","wrist")),
    ),

}

ALIAS={
    "sms_banco":"sms_banco","llamada_claves":"llamadas",
    "llamada_voz":"llamadas","llamada_banco":"llamadas",
    "movil_robado":"privacidad","empleo_whatsapp":"chats",
    "chats_whatsapp":"chats","llamadas":"llamadas",
    "qr":"qr","copias":"copias","paqueteria":"sms",
    "tiendas":"tiendas","empleo":"empleo","sms":"sms",
    "correo":"correo","chats":"chats","wifi":"wifi",
    "malware":"malware","contrasenas":"claves","redes":"redes",
    "enlace":"enlaces","privacidad":"privacidad","embarque":"embarque",
}

def normal(texto):
    v=unicodedata.normalize("NFKD",str(texto).lower())
    return " ".join(re.findall("[a-z0-9]+","".join(
        c for c in v if not unicodedata.combining(c))))

def tema_categoria(tema):
    from generar_presentacion import ab_clasificar
    t=normal(tema)
    from clasificacion_visual_ab83 import clasificar
    nueva=clasificar(t)
    if nueva:
        return nueva
    # AB-107: priorizar el objeto concreto frente a palabras genéricas
    # como "cuenta", "datos personales" o "desconocido".
    if re.search(r"\b(?:videollamad\w*|video llamada\w*|videoconferenci\w*)\b", t):
        return "llamadas"
    if re.search(r"\b(?:videojuegos?|juegos? en linea)\b", t) and re.search(r"\b(?:conversacion|chat|datos personales)\b", t):
        return "chats"
    if re.search(r"\b(?:correo|email|e mail)\b", t) and re.search(r"\b(?:reenvio|reenviar|redireccion)\b", t):
        return "correo"
    if re.search(r"\b(?:contrasen\w*|password\w*)\b", t) and re.search(r"\b(?:reutiliz\w*|varias cuentas|misma)\b", t):
        return "claves"
    if re.search(r"\btransferencia\b", t) and re.search(r"\b(?:desconocid\w*|justificante|pago|abono|dinero)\b", t):
        return "tiendas"
    # AB-105: una web que suplanta al banco se representa con un navegador
    # y un ordenador, no con fotos genéricas de privacidad.
    # Prioridad antes del clasificador histórico, que puede devolver None.
    if re.search(r"\b(?:web|pagina|sitio|portal|url|dominio)\b", t) and (
        re.search(r"\b(?:banco|bancaria|bancario|login|acceso|phishing|imita|falsa|falso)\b", t)
    ):
        return "enlaces"
    if "tarjeta de embarque" in t or "pase de embarque" in t:
        return "embarque"
    # AB-81: sorteos/promociones en redes son una situación digital,
    # no una foto que pruebe un fraude ni un banco genérico.
    if re.search(r"\b(?:sorteos?|premios?|concursos?)\b",t) and re.search(r"\b(?:redes|instagram|facebook|tiktok|perfil)\b",t):
        return "redes"
    # AB-99: los temas de atención al cliente mediante redes se ilustran
    # con dispositivos y redes, NO mediante llamadas telefónicas.
    if ("atencion al cliente" in t or "servicio de atencion" in t) and (
        "redes" in t or "perfil" in t or "sociales" in t
    ):
        return "redes"
    if ("redes sociales" in t or "por redes" in t or "perfil falso" in t) and (
        "atencion al cliente" in t or "soporte" in t or "solicitud" in t
    ):
        return "redes"
    if re.search(r"\b(?:suplantacion|fraude del ceo|estafa telefonica)\b",t):
        return "llamadas" if "telefono" in t or "llamada" in t else "privacidad"
    if re.search(r"\b(?:sesion|cuenta|datos personales|privacidad|permiso)\b",t):
        return "privacidad"
    if re.search(r"\b(?:nube|cloud|disco duro|usb|copia de seguridad)\b",t):
        return "copias"
    if re.search(r"\b(?:sms|notificacion de mensaje|mensajeria)\b",t):
        return "sms_banco" if re.search(r"\b(?:banco|bancario|cuenta bancaria)\b",t) else "sms"
    if re.search(r"\b(?:correo|email|phishing|adjunto)\b",t):
        return "correo"
    if re.search(r"\b(?:apps|aplicacion|software|extension)\b",t):
        return "privacidad"
    categoria=ab_clasificar(tema)
    return ALIAS.get(categoria)

def consultas(tema):
    categoria=tema_categoria(tema)
    if not categoria or categoria not in PERFILES:
        raise RuntimeError(
            "AB-42: tema sin familia visual segura: "+str(tema)[:100]
        )
    t=normal(tema)
    from clasificacion_visual_ab83 import consultas_especificas
    plan=consultas_especificas(t,categoria)+list(PERFILES[categoria])
    if categoria=="llamadas" and re.search(r"\b(?:videollamad\w*|video llamada\w*|videoconferenci\w*)\b", t):
        plan.insert(0, ("person using smartphone video call", ("phone","smartphone","video","call")))
    elif categoria=="tiendas" and "transferencia" in t:
        plan.insert(0, ("mobile banking money transfer smartphone", ("payment","phone","mobile","bank")))
    elif categoria=="chats" and "videojuegos" in t:
        plan.insert(0, ("person messaging on smartphone while gaming", ("phone","smartphone","message","chat")))
    return categoria,plan

def _https_host(url, hosts):
    p=urllib.parse.urlsplit(str(url))
    return (p.scheme=="https" and p.hostname in hosts
            and not p.username and not p.password)

class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Pexels: redirección no autorizada")

def buscar_pexels(consulta,key,per_page=12):
    params=urllib.parse.urlencode({
        "query":consulta,"per_page":per_page,"orientation":"portrait"
    })
    url="https://api.pexels.com/v1/search?"+params
    req=urllib.request.Request(
        url,headers={"Authorization":key,"Accept":"application/json",
                     "User-Agent":"AlertaBinaria/42.0 (https://github.com/Xavipefo/youtube-automatico)"}
    )
    from descarga_resiliente_bv124 import leer
    payload=leer("pexels",urllib.request.build_opener(SinRedirecciones()),req,1_500_000,timeout=15)
    datos=json.loads(payload)
    if not isinstance(datos,dict) or not isinstance(datos.get("photos"),list):
        raise ValueError("Pexels: respuesta inválida")
    return datos["photos"]

def descargar(imagen_url):
    if not _https_host(imagen_url,{"images.pexels.com"}):
        raise ValueError("URL de imagen no pertenece a Pexels")
    req=urllib.request.Request(
        imagen_url,headers={"User-Agent":"AlertaBinaria/42.0"}
    )
    from descarga_resiliente_bv124 import leer
    datos=leer("pexels",urllib.request.build_opener(SinRedirecciones()),req,9_000_000,timeout=22)
    with Image.open(io.BytesIO(datos)) as im:
        if im.width*im.height>20_000_000:
            raise ValueError("Fotografía de dimensiones excesivas")
        im.load()
        if min(im.size)<500:
            raise ValueError("Fotografía de baja resolución")
        return ImageOps.exif_transpose(im).convert("RGB")

def seleccionar(tema,key=None,search=None,download=None,minimo=MIN_FOTOS):
    if key is None:
        key=os.environ.get("PEXELS_API_KEY","").strip()
    # AB-43: Pexels no es obligatorio. GitHub no dispone de esa clave;
    # Commons ofrece fotografías reales gratuitas y metadatos auditables.
    # Si el usuario instala Pexels en el futuro, sigue siendo preferido.
    if not key and search is None:
        from imagenes_commons_alerta_ab43 import obtener
        return obtener(tema,tema_categoria(tema),minimo=minimo)
    usar_pexels_real = search is None
    search=search or buscar_pexels
    download=download or descargar
    categoria,plan=consultas(tema)
    elegidos=[]
    huellas=set()
    from reutilizar_visual_bv120 import huella_exacta, distintas
    ids=set()
    errores=[]
    from descarga_resiliente_bv124 import Enfriamiento
    proveedor_limitado=False
    for consulta,pistas in plan[:MAX_BUSQUEDAS]:
        if proveedor_limitado:break
        if len(elegidos)>=MAX_FOTOS:
            break
        try:
            resultados=search(consulta,key)
        except Enfriamiento as e:
            errores.append("Pexels en enfriamiento; completar con Commons")
            break
        except (OSError,ValueError,urllib.error.HTTPError) as e:
            errores.append("Pexels: "+str(e)[:120])
            continue
        for item in resultados:
            if len(elegidos)>=MAX_FOTOS:break
            try:
                ident=int(item["id"])
                alt=str(item.get("alt") or "")
                url=str(item.get("url") or "")
                autor=str(item.get("photographer") or "")
                img_url=str(item.get("src",{}).get("large2x")
                            or item.get("src",{}).get("large") or "")
                if ident in ids or not autor or not _https_host(
                    url,{"www.pexels.com","pexels.com"}
                ):
                    continue
                # La descripción también debe presentar algún objeto de
                # la familia temática (teléfono, banco, ordenador, etc.).
                if not any((" "+normal(p)+" ") in (" "+normal(alt)+" ") for p in pistas):
                    continue
                # AB-77: Pexels debe cumplir las mismas exclusiones
                # semánticas que Commons. Nunca aprobar una foto porque
                # la búsqueda incluya una palabra ambigua del tema.
                from categorias_commons_alerta_ab43 import titulo_pertinente
                if not titulo_pertinente(categoria,alt):
                    continue
                img=download(img_url)
            except Enfriamiento:
                proveedor_limitado=True
                errores.append("Pexels en enfriamiento; completar con Commons")
                break
            except (KeyError,TypeError,ValueError,OSError,AttributeError) as e:
                errores.append(str(e)[:90])
                continue
            ids.add(ident)
            if usar_pexels_real:
                h=huella_exacta(img)
                if h in huellas:continue
                huellas.add(h)
            elegidos.append({
                "id":ident,"imagen":img,"titulo":alt,
                "autor":autor,"fuente":url,"consulta":consulta,
                "licencia":LICENCIA,"licencia_url":URL_LICENCIA,
                "proveedor":"pexels","categoria":categoria,
            })
    if len(elegidos)<minimo:
        if usar_pexels_real:
            # Completar con Commons sin descartar resultados válidos de Pexels.
            from imagenes_commons_alerta_ab43 import obtener
            try:
                extras,avisos=obtener(tema,categoria,minimo=max(1,minimo-len(elegidos)))
                combinado=distintas(elegidos+extras)[:MAX_FOTOS]
                if len({f["fuente"] for f in combinado})<minimo:
                    raise RuntimeError("No hay suficientes fuentes distintas")
                return combinado,errores+avisos
            except RuntimeError as commons_error:
                raise RuntimeError(
                    f"AB-43: Pexels aportó {len(elegidos)} fotografías; "
                    "Commons tampoco pudo completar un banco seguro: "
                    + str(commons_error)
                ) from commons_error
        raise RuntimeError(
            f"AB-42: {len(elegidos)} de {minimo} fotografías verificadas "
            f"para '{categoria}'; detener sin generar vídeo genérico. "
            +" | ".join(errores[-3:])
        )
    return elegidos,errores
