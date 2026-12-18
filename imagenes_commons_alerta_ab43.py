#!/usr/bin/env python3
"""AB-43: banco gratuito de fotografías verificadas en Wikimedia Commons.

Se usa cuando no existe PEXELS_API_KEY o Pexels devuelve resultados
insuficientes. Solo admite licencias revisadas por el buscador original de
Dato Nebular. Las fotografías ilustran dispositivos y prácticas, NUNCA
constituyen evidencia de delitos o capturas reales de mensajes fraudulentos.

Máximo 18 consultas por vídeo, espaciadas por Commons DN-42; respeta HTTP
429/503 sin reintentos que eludan restricciones.
"""
import hashlib
from urllib.parse import urlsplit

from PIL import Image

from commons_restricciones_dn42 import estado as estado_commons

MIN_FOTOS=4
MAX_FOTOS=7
MAX_INTENTOS=18

# Buscar un dispositivo/situación comprobable en el nombre del archivo.
# Se excluyen términos vagos como "hacker aesthetic" o "cybercrime" sin
# objetos reales que la fotografía pueda representar.
BUSQUEDAS={
    "sms_banco": (
        ("smartphone", ("smartphone",)),
        ("mobile phone", ("mobile phone","mobilephone","smartphone")),
        ("cell phone", ("cell phone","cellphone","mobile phone")),
        ("SMS", ("sms",)),
        ("text messaging", ("text", "messaging","smartphone")),
        ("phone display", ("phone","smartphone")),
        ("mobile banking", ("banking","smartphone")),
    ),
    "sms": (
        ("smartphone", ("smartphone",)),
        ("mobile phone", ("mobile phone","mobilephone","smartphone")),
        ("SMS", ("sms",)),
        ("text messaging", ("text","messaging")),
        ("cell phone", ("cell phone","cellphone","mobile phone")),
    ),
    "qr": (
        ("QR code", ("qr code","qrcode")),
        ("QR code smartphone", ("qr code","qrcode","smartphone")),
        ("barcode scanner", ("barcode","scanner")),
        ("phone camera QR code", ("qr code","qrcode")),
    ),
    "correo": (
        ("email", ("email","e-mail")),
        ("electronic mail", ("electronic mail","email")),
        ("computer keyboard", ("keyboard","computer")),
        ("laptop", ("laptop",)),
        ("mail inbox", ("mail","inbox")),
    ),
    "claves": (
        ("password", ("password",)),
        ("computer login", ("login","computer")),
        ("laptop", ("laptop",)),
        ("computer keyboard", ("keyboard","computer")),
        ("authentication", ("authentication",)),
    ),
    "wifi": (
        ("Wi-Fi router", ("router","wi-fi","wifi")),
        ("wireless router", ("router","wireless")),
        ("home router", ("router",)),
        ("internet router", ("router",)),
        ("TP-Link Wi-Fi router", ("router","tp-link")),
        ("wireless access point", ("access point","wireless")),
        ("network router", ("router","network")),
        ("Wi-Fi access point", ("access point","wi-fi")),
    ),
    "tiendas": (
        ("online shopping", ("shopping","online")),
        ("payment card", ("payment","card")),
        ("credit card", ("credit card","creditcard")),
        ("laptop", ("laptop",)),
        ("smartphone", ("smartphone",)),
    ),
    "llamadas": (
        ("smartphone", ("smartphone",)),
        ("mobile phone", ("mobile phone","cell phone")),
        ("telephone", ("telephone",)),
        ("cell phone", ("cell phone","cellphone")),
        ("phone call", ("phone","call")),
    ),
    "redes": (
        ("social media", ("social media","social network")),
        ("smartphone", ("smartphone",)),
        ("laptop", ("laptop",)),
        ("mobile phone", ("mobile phone","cell phone")),
    ),
    "privacidad": (
        ("smartphone", ("smartphone",)),
        ("computer keyboard", ("keyboard","computer")),
        ("laptop", ("laptop",)),
        ("padlock", ("padlock",)),
        ("mobile phone", ("mobile phone","cell phone")),
    ),
    "enlaces": (
        ("web browser", ("browser","web browser")),
        ("computer keyboard", ("keyboard","computer")),
        ("laptop", ("laptop",)),
        ("smartphone", ("smartphone",)),
    ),
    "malware": (
        ("computer keyboard", ("keyboard","computer")),
        ("laptop", ("laptop",)),
        ("computer motherboard", ("computer","motherboard")),
        ("antivirus software", ("antivirus",)),
        ("computer security", ("computer","security")),
    ),
    "copias": (
        ("hard disk", ("hard disk","hard drive")),
        ("external hard drive", ("hard drive","hard disk")),
        ("USB flash drive", ("usb","flash drive")),
        ("solid state drive", ("solid state","ssd")),
        ("computer storage", ("storage","computer")),
    ),
    "empleo": (
        ("laptop", ("laptop",)),
        ("job interview", ("interview","job")),
        ("curriculum vitae", ("curriculum vitae","resume")),
        ("smartphone", ("smartphone",)),
    ),
    "embarque": (
        ("boarding pass", ("boarding pass","boardingpass")),
        ("passport", ("passport",)),
        ("airport terminal", ("airport",)),
        ("airline ticket", ("ticket","airline")),
    ),
    "chats": (
        ("smartphone", ("smartphone",)),
        ("mobile phone", ("mobile phone","cellphone")),
        ("text messaging", ("messaging","text")),
        ("SMS", ("sms",)),
    ),
    "camaras": (
        ("surveillance camera", ("surveillance","camera")),
        ("security camera", ("security","camera")),
        ("IP camera", ("ip camera","camera")),
        ("CCTV camera", ("cctv","camera")),
    ),
    "juguetes": (
        ("robot toy", ("robot","toy")),
        ("electronic toy", ("toy","electronic")),
        ("robotic toy", ("robot","toy")),
        ("remote controlled toy", ("toy","remote")),
    ),
    "consolas": (
        ("Nintendo Switch console", ("switch","console")),
        ("PlayStation 5 console", ("playstation","console")),
        ("Xbox One console", ("xbox","console")),
        ("video game console", ("console","game")),
        ("Nintendo Switch handheld", ("switch","nintendo")),
        ("video game controller", ("game","controller")),
        ("PlayStation controller", ("playstation","controller")),
        ("Xbox gamepad", ("xbox","gamepad")),
    ),
    "llaves": (
        ("YubiKey", ("yubikey",)),
        ("FIDO security key", ("fido","security key")),
        ("USB security key", ("security key","usb")),
        ("hardware authentication token", ("token","authentication")),
    ),
    "robots": (
        ("robot vacuum cleaner", ("robot","vacuum")),
        ("Roomba vacuum", ("roomba","vacuum")),
        ("robotic vacuum", ("robotic","vacuum")),
        ("domestic cleaning robot", ("robot","cleaning")),
    ),
    "relojes": (
        ("smartwatch", ("smartwatch","smart watch")),
        ("smart watch", ("smart watch","smartwatch")),
        ("fitness smart watch", ("fitness","smartwatch")),
        ("wearable smart watch", ("smartwatch","wearable")),
    ),

}


def _host(url):
    p=urlsplit(str(url))
    return p.scheme=="https" and p.hostname=="commons.wikimedia.org" \
        and not p.username and not p.password


def obtener(tema,categoria,buscar=None,minimo=MIN_FOTOS):
    if categoria not in BUSQUEDAS:
        raise RuntimeError("AB-43: no hay categoría visual segura para el tema; categoría recibida: "+repr(categoria))
    produccion_real=buscar is None
    if buscar is None:
        from generar_video_nebular import buscar_foto
        buscar=buscar_foto
    usados=set()
    elegidos=[]
    huellas=set()
    from reutilizar_visual_bv120 import huella_exacta, distintas, candidatos as fichas_previas
    aciertos=[]
    avisos=[]
    intentos=0

    def intento(consulta,pistas):
        nonlocal intentos
        if intentos>=MAX_INTENTOS or len(elegidos)>=MAX_FOTOS:
            return False
        if estado_commons()["bloqueado"]:
            avisos.append("Wikimedia limitó las solicitudes; se respeta HTTP 429")
            return False
        intentos+=1
        try:
            hallazgo=buscar(consulta,pistas,usados)
        except (OSError,ValueError,TimeoutError) as e:
            avisos.append(str(e)[:120])
            return False
        if not hallazgo:
            avisos.append("Sin fotografía de Commons para "+consulta)
            return False
        foto,meta=hallazgo
        from categorias_commons_alerta_ab43 import titulo_pertinente
        if not titulo_pertinente(categoria,meta.get("titulo","")):
            avisos.append(
                "Fotografía descartada por contexto irrelevante: "
                + str(meta.get("titulo",""))[:65]
            )
            return False
        fuente=str(meta.get("fuente",""))
        licencia=str(meta.get("licencia",""))
        autor=str(meta.get("autor",""))
        titulo=str(meta.get("titulo",""))
        if (fuente in usados or not _host(fuente) or not licencia or
                not autor or not titulo):
            avisos.append("Metadatos rechazados para "+consulta)
            return False
        # El buscador base ya ha filtrado título, dominio y tipo de licencia.
        # La llamada inyectada se revisa también aquí.
        from comprobar_calidad_alerta import licencia_tipo
        tipo=licencia_tipo(licencia)
        if tipo not in ("atribucion","dominio_publico"):
            # Reconocer únicamente familias autorizadas por el auditor.
            # Esto evita aceptar una licencia inventada en una prueba.
            avisos.append("Licencia Wikimedia no reconocida: "+licencia[:60])
            return False
        if tipo=="atribucion" and not str(meta.get("licencia_url","")).startswith("https://"):
            avisos.append("Falta URL de licencia de atribución")
            return False
        if not isinstance(foto,Image.Image) or min(foto.size)<380:
            avisos.append("Fotografía de resolución insuficiente")
            return False
        usados.add(fuente)
        if produccion_real:
            h=huella_exacta(foto)
            if h in huellas:
                avisos.append("BV-120: duplicado exacto descartado")
                return False
            huellas.add(h)
        identificador=int.from_bytes(
            hashlib.sha256(fuente.encode("utf-8")).digest()[:8],"big"
        )
        elegidos.append({
            "id":identificador,
            "imagen":foto.convert("RGB"),
            "titulo":titulo,"autor":autor,
            "fuente":fuente,
            "consulta":consulta,
            "evidencia_semantica":str(meta.get("evidencia_semantica",""))[:2000],
            "licencia":licencia,
            "licencia_url":str(meta.get("licencia_url","")),
            "proveedor":"commons",
            "categoria":categoria,
        })
        return True

    from imagenes_tematicas_alerta_ab42 import normal
    texto=normal(tema)
    from clasificacion_visual_ab83 import consultas_especificas
    # Las familias AB-83 también se aplican sin clave Pexels.
    plan=consultas_especificas(texto,categoria)+list(BUSQUEDAS[categoria])
    if categoria=="llamadas" and ("videollamada" in texto or "video llamada" in texto or "videoconferencia" in texto):
        plan.insert(0, ("video call smartphone", ("video call","videochat","smartphone")))
    elif categoria=="tiendas" and "transferencia" in texto:
        plan.insert(0, ("mobile banking payment", ("banking","payment","smartphone")))
    elif categoria=="chats" and "videojuegos" in texto:
        plan.insert(0, ("smartphone text messaging", ("smartphone","messaging")))
    if produccion_real and not estado_commons()["bloqueado"]:
        from categorias_commons_alerta_ab43 import titulo_pertinente
        for consulta,pistas in fichas_previas("alerta_binaria",tema,plan,lambda t,p: titulo_pertinente(categoria,t)):
            if len(elegidos)>=minimo:break
            if intento(consulta,pistas):aciertos.append((consulta,pistas))
    for consulta,pistas in plan:
        if len(elegidos)>=MAX_FOTOS or estado_commons()["bloqueado"]:
            break
        if intento(consulta,pistas):
            aciertos.append((consulta,pistas))
    if len(elegidos)<minimo and aciertos and not estado_commons()["bloqueado"]:
        # Un mismo término ("smartphone") devuelve muchas fotografías:
        # solicitar la siguiente en vez de gastar consultas en temas vagos.
        for consulta,pistas in aciertos:
            for _ in range(4):
                if len(elegidos)>=minimo or intentos>=MAX_INTENTOS:
                    break
                if not intento(consulta,pistas):
                    break
            if len(elegidos)>=minimo:
                break
    if len(elegidos)<minimo and produccion_real and intentos<MAX_INTENTOS and not estado_commons()["bloqueado"]:
        # Openverse solo descubre títulos; licencia y fotografía se revalidan
        # en Commons mediante exactamente el mismo control que una búsqueda.
        from descubrimiento_openverse_bv118 import descubrir
        for consulta,pistas in plan[:2]:
            if len(elegidos)>=minimo or intentos>=MAX_INTENTOS or estado_commons()["bloqueado"]:break
            for titulo in descubrir(consulta)[:2]:
                if len(elegidos)>=minimo or intentos>=MAX_INTENTOS or estado_commons()["bloqueado"]:break
                intento(titulo,pistas)
    if len(elegidos)<minimo and not estado_commons()["bloqueado"]:
        # AB-43.1: categoría de objetos visuales, no búsqueda semántica
        # vaga. Usa metadatos de la licencia de cada fichero, mantiene
        # fuentes únicas y evita la fotografía repetida.
        from categorias_commons_alerta_ab43 import obtener_desde_categorias
        nuevos=obtener_desde_categorias(
            categoria,usados,min(MAX_FOTOS-len(elegidos),MAX_FOTOS)
        )
        for imagen,meta in nuevos:
            if len(elegidos)>=MAX_FOTOS:
                break
            fuente=meta["fuente"]
            identificador=int.from_bytes(
                hashlib.sha256(fuente.encode("utf-8")).digest()[:8],"big"
            )
            elegidos.append({
                "id":identificador,
                "imagen":imagen.convert("RGB"),
                "titulo":meta["titulo"],
                "autor":meta["autor"],
                "fuente":fuente,
                "consulta":"Category:"+meta["categoria_commons"],
                "licencia":meta["licencia"],
                "licencia_url":meta.get("licencia_url",""),
                "proveedor":"commons","categoria":categoria,
            })
    if produccion_real:
        elegidos=distintas(elegidos)
    if len(elegidos)<minimo:
        raise RuntimeError(
            f"AB-43: solo {len(elegidos)} de {minimo} fotografías Commons "
            f"válidas para {categoria}; la generación se detiene sin "
            "tarjetas genéricas. "+("; ".join(avisos[-3:]))
        )
    print("AB-43: Wikimedia Commons",len(elegidos),
          "fotografías verificadas en",intentos,"consultas.",flush=True)
    return elegidos,avisos
