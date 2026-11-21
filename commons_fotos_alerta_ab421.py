"""AB-42.1: fotos ilustrativas de Commons, sin claves externas.

Usa la búsqueda licenciada y el control de HTTP 429 de Dato Nebular DN-45.
No afirma que una persona fotografiada sea autora o víctima de un fraude.
"""
from commons_restricciones_dn42 import estado
from imagenes_tematicas_alerta_ab42 import tema_categoria, MIN_FOTOS, MAX_FOTOS

# Consulta de metadatos del archivo, no páginas genéricas ni fondos abstractos.
CONSULTAS={
    "sms_banco":(
        ("smartphone",("smartphone","phone")),
        ("mobile phone",("mobile phone","phone","mobile")),
        ("person using smartphone",("smartphone","phone")),
        ("cell phone",("cell phone","phone")),
        ("mobile telephone",("mobile","telephone","phone")),
        ("phone screen",("phone","smartphone")),
    ),
    "sms":(
        ("smartphone",("smartphone","phone")),
        ("mobile phone",("mobile phone","phone")),
        ("text messaging",("message","phone","sms")),
        ("cell phone",("cell phone","phone")),
        ("person using smartphone",("smartphone","phone")),
        ("phone screen",("phone","smartphone")),
    ),
    "llamadas":(
        ("mobile phone",("phone","mobile","telephone")),
        ("phone call",("phone","telephone","call")),
        ("smartphone",("smartphone","phone")),
        ("telephone",("telephone","phone")),
        ("cell phone",("cell phone","phone")),
    ),
    "qr":(
        ("QR code",("qr code","qr","code")),
        ("QR code smartphone",("qr","code","smartphone")),
        ("QR code poster",("qr","code")),
        ("QR code scanning",("qr","code")),
        ("QR code sign",("qr","code")),
    ),
    "correo":(
        ("laptop computer",("laptop","computer")),
        ("email on computer",("email","computer","laptop")),
        ("computer keyboard",("computer","keyboard")),
        ("laptop",("laptop","computer")),
        ("email",("email","mail")),
    ),
    "claves":(
        ("laptop computer",("laptop","computer")),
        ("computer keyboard",("keyboard","computer")),
        ("password",("password","login")),
        ("smartphone",("phone","smartphone")),
        ("computer security",("computer","security")),
    ),
    "wifi":(
        ("wireless router",("router","wireless")),
        ("wifi router",("wifi","router")),
        ("computer wireless",("wireless","computer")),
        ("internet router",("router","internet")),
        ("laptop computer",("laptop","computer")),
    ),
    "tiendas":(
        ("online shopping",("shopping","computer","laptop")),
        ("credit card payment",("credit card","payment","card")),
        ("laptop",("laptop","computer")),
        ("smartphone",("phone","smartphone")),
        ("payment terminal",("payment","terminal")),
    ),
    "redes":(
        ("smartphone",("phone","smartphone")),
        ("social media",("social","media")),
        ("mobile phone",("mobile phone","phone")),
        ("laptop computer",("laptop","computer")),
    ),
    "privacidad":(
        ("smartphone",("phone","smartphone")),
        ("laptop computer",("laptop","computer")),
        ("data security",("security","computer","data")),
        ("computer",("computer","laptop")),
        ("mobile phone",("phone","mobile")),
    ),
    "enlaces":(
        ("laptop computer",("laptop","computer")),
        ("smartphone",("phone","smartphone")),
        ("web browser",("browser","web")),
        ("computer keyboard",("computer","keyboard")),
    ),
    "malware":(
        ("laptop computer",("laptop","computer")),
        ("computer security",("computer","security")),
        ("computer keyboard",("computer","keyboard")),
        ("computer screen",("computer","screen")),
        ("smartphone",("phone","smartphone")),
    ),
    "copias":(
        ("hard disk drive",("disk","drive")),
        ("USB flash drive",("usb","flash","drive")),
        ("computer storage",("computer","storage")),
        ("laptop",("laptop","computer")),
        ("external hard drive",("drive","hard")),
    ),
    "empleo":(
        ("laptop computer",("laptop","computer")),
        ("job interview",("interview","job")),
        ("working on laptop",("laptop","computer")),
        ("office laptop",("laptop","office")),
    ),
    "embarque":(
        ("boarding pass",("boarding","pass")),
        ("airline ticket",("ticket","airline")),
        ("passport travel",("passport","travel")),
        ("airport boarding",("airport","boarding")),
    ),
    "chats":(
        ("smartphone",("smartphone","phone")),
        ("mobile phone",("phone","mobile")),
        ("text messaging",("message","phone")),
        ("cell phone",("cell phone","phone")),
    )
}


def buscar(tema,buscador=None,minimo=MIN_FOTOS):
    # La implementación original valida URL, origen, licencia, autor,
    # tipos de archivo y tamaño, y respeta enfriamiento de Commons.
    if buscador is None:
        from generar_video_nebular import buscar_foto as buscador
    categoria=tema_categoria(tema)
    plan=CONSULTAS.get(categoria,())
    if not plan:
        raise RuntimeError(
            "AB-42.1: tema sin consultas Commons verificables, "
            "no se generarán tarjetas genéricas"
        )
    fotos=[]
    usados=set()
    buenas=[]
    avisos=[]
    llamadas=0

    def intentar(consulta,pistas):
        nonlocal llamadas
        if estado()["bloqueado"] or llamadas>=15 or len(fotos)>=MAX_FOTOS:
            return False
        llamadas+=1
        try:
            resultado=buscador(consulta,pistas,usados)
        except (OSError,TimeoutError,ValueError) as e:
            avisos.append(str(e)[:150])
            return False
        if not resultado:
            avisos.append("Sin archivo válido: "+consulta)
            return False
        imagen,attr=resultado
        url=str(attr.get("fuente",""))
        if url in usados or not url.startswith("https://commons.wikimedia.org/wiki/File:"):
            return False
        licencia=str(attr.get("licencia",""))
        autor=str(attr.get("autor",""))
        if not licencia or not autor:
            return False
        usados.add(url)
        fotos.append({
            "id":"commons-"+str(len(fotos)+1),
            "imagen":imagen,
            "titulo":attr.get("titulo",""),
            "autor":autor,
            "fuente":url,
            "licencia":licencia,
            "licencia_url":attr.get("licencia_url",""),
            "proveedor":"commons",
            "consulta":consulta,
            "categoria":categoria,
        })
        return True

    for q,pistas in plan:
        if len(fotos)>=MAX_FOTOS or estado()["bloqueado"]:
            break
        if intentar(q,pistas):
            buenas.append((q,pistas))
    if len(fotos)<minimo and not estado()["bloqueado"]:
        for q,pistas in buenas:
            if len(fotos)>=minimo:
                break
            for _ in range(3):
                if len(fotos)>=minimo:
                    break
                if not intentar(q,pistas):
                    break
    if len(fotos)<minimo:
        raise RuntimeError(
            f"AB-42.1: solo {len(fotos)} de {minimo} fotografías "
            f"de Commons verificadas tras {llamadas} consultas. "
            "No se publica contenido genérico. "
            +" | ".join(avisos[-4:])
        )
    print("AB-42.1:",len(fotos),"fotografías reales de Commons,",
          llamadas,"consultas",flush=True)
    return fotos,avisos
