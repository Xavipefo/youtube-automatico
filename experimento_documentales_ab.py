#!/usr/bin/env python3
"""AB-90: tres títulos editoriales y miniaturas para cada documental.

No realiza llamadas a IA ni a YouTube. Genera una propuesta revisable,
basada en el guion documental aprobado. No publica automáticamente.
"""
import hashlib
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

# Alternativas editoriales específicas. El primer título siempre es el del
# catálogo, ya validado por la generación del documental.
ALTERNATIVAS = {
    "finano-2026-estafas-2027": ("Estafas de fin de año: protege tus cuentas y tu dinero en 2027", "Fraudes digitales en 2027: señales de alerta y cómo protegerte",
                              "ESTAFAS DE FIN DE AÑO", "PROTEGE TU DINERO", "SEGURIDAD 2027"),
    "sms-bancarios": ("SMS del banco: 7 señales para detectar una suplantación", "¿Recibiste un SMS bancario sospechoso? Comprueba esto primero",
                      "¿ES TU BANCO?", "SMS SOSPECHOSO", "VERIFICA EL MENSAJE"),
    "codigos-qr": ("QR falsos: lo que debes comprobar antes de escanear", "Códigos QR y fraudes: cómo proteger tus datos y pagos",
                   "¿QR FALSO?", "MIRA EL DESTINO", "EVITA EL ENGAÑO"),
    "doble-factor": ("Autenticación en dos pasos: errores que pueden dejar tu cuenta expuesta", "2FA: cómo evitar códigos robados y proteger tus accesos",
                     "ACTIVA EL 2FA", "NO APRUEBES ESO", "PROTEGE TU CUENTA"),
    "gestores-contrasenas": ("Gestores de contraseñas: claves para usarlos con seguridad", "Tu contraseña maestra: cómo proteger el acceso a todas tus cuentas",
                              "GESTOR DE CLAVES", "CLAVE MAESTRA", "NO REPITAS CLAVES"),
    "copias-seguridad-321": ("Copias 3-2-1: qué guardar y cómo comprobar que puedes recuperarlo", "La copia de seguridad que podría fallar cuando más la necesitas",
                              "COPIAS 3-2-1", "¿LA RESTAURAS?", "PRUEBA TU COPIA"),
    "tienda-online-sospechosa": ("¿Pagaste en una tienda falsa? Qué revisar y a quién avisar", "Compras online: señales para detectar una tienda fraudulenta",
                                "¿TIENDA FALSA?", "YA HAS PAGADO", "PROTEGE TU DINERO"),
    "perfiles-falsos-redes": ("Perfiles falsos: cómo comprobar quién está detrás de una cuenta", "Suplantación en redes: señales que conviene verificar",
                             "¿PERFIL FALSO?", "TE SUPLANTAN", "COMPRUEBA LA CUENTA"),
    "privacidad-redes": ("Redes sociales: los datos privados que exponemos sin querer", "Fotos, ubicación y perfiles: cómo evitar revelar demasiado",
                       "¿QUÉ REVELAS?", "DATOS A LA VISTA", "PROTEGE TU PERFIL"),
    "whatsapp-cuenta-robada": ("WhatsApp robado: primeros pasos para recuperar tu seguridad", "Cómo evitar que suplanten tu WhatsApp y engañen a tus contactos",
                              "¿TE HAN ROBADO?", "TU WHATSAPP", "AVISA A TUS CONTACTOS"),
    "trabajo-falso": ("Ofertas de empleo fraudulentas: qué comprobar antes de aceptar", "Entrevistas falsas: señales de una estafa laboral",
                     "¿EMPLEO FALSO?", "NO PAGUES", "VERIFICA LA EMPRESA"),
    "voz-clonada": ("Voces clonadas con IA: cómo comprobar una llamada urgente", "¿Es realmente tu familiar? Cómo detectar una suplantación por voz",
                   "¿ES SU VOZ?", "LLAMADA CLONADA", "VERIFICA ANTES"),
    "phishing-correo": ("Phishing por correo: cómo identificar una página de acceso falsa", "Un correo urgente no confirma nada: aprende a verificarlo",
                       "¿CORREO FALSO?", "NO ABRAS EL LINK", "COMPRUEBA EL REMITENTE"),
    "bizum-estafas": ("Bizum: cómo distinguir recibir dinero de enviarlo", "Solicitudes de Bizum fraudulentas: qué comprobar antes de aceptar",
                      "¿COBRO O PAGO?", "BIZUM TRAMPA", "MIRA LO QUE ACEPTAS"),
    "alquiler-falso": ("Alquiler falso: cinco comprobaciones antes de reservar", "¿Te piden dinero por una vivienda que no has visto? Qué hacer",
                       "¿PISO FALSO?", "NO ADELANTES", "COMPRUEBA EL ANUNCIO"),
    "falso-soporte": ("Soporte técnico falso: cómo evitar dar acceso remoto a tu ordenador", "Una alerta en tu navegador no significa que tu equipo esté infectado",
                     "SOPORTE FALSO", "NO DES ACCESO", "ALERTA SOSPECHOSA"),
    "fraude-ceo": ("Fraude del CEO: cómo identificar órdenes de pago suplantadas", "Una factura urgente podría ser un fraude: cómo comprobarla",
                  "¿ORDEN FALSA?", "FRAUDE DEL CEO", "CONFIRMA EL PAGO"),
    "chantaje-digital": ("Chantaje digital: primeros pasos si amenazan con publicar tus datos", "Amenazas por internet: cómo guardar pruebas y pedir ayuda",
                        "¿TE AMENAZAN?", "NO CEDAS A PRISAS", "GUARDA LAS PRUEBAS"),
    "movil-perdido": ("Móvil robado: qué cuentas debes proteger primero", "Perdiste el móvil: medidas para bloquear accesos y datos",
                      "MÓVIL ROBADO", "ACTÚA PRIMERO", "BLOQUEA TUS CUENTAS"),
    "permisos-apps": ("Permisos de apps: qué accesos deberías revisar ahora", "Micrófono, contactos y ubicación: cuándo desconfiar de una app",
                     "¿QUÉ PERMITE?", "ACCESO EXCESIVO", "REVISA TU MÓVIL"),
    "wifi-publica": ("WiFi pública: cómo reconocer una red falsa", "Redes WiFi abiertas: los riesgos reales y cómo evitarlos",
                    "¿WIFI FALSA?", "RED ABIERTA", "CONECTA SEGURO"),
    "robo-identidad": ("Robo de identidad: señales de que alguien usa tus datos", "Suplantación digital: primeros pasos para proteger tu identidad",
                      "¿USAN TUS DATOS?", "TE SUPLANTAN", "PROTEGE TU IDENTIDAD"),
    "entradas-falsas": ("Entradas falsas: cómo identificar una web de reventa dudosa", "¿Compraste una entrada por internet? Comprueba estas señales",
                       "¿ENTRADA FALSA?", "WEB SOSPECHOSA", "COMPRA CON CUIDADO"),
    "compraventa-segunda-mano": ("Segunda mano: cómo detectar un pago o envío falso", "Compraventa online: por qué no deberías salir de la plataforma",
                                "¿VENTA FALSA?", "PAGO SOSPECHOSO", "NO SALGAS DE LA APP"),
    "verificacion-doble": ("2FA: qué método elegir y cómo guardar los códigos de recuperación", "Verificación en dos pasos: así puedes evitar accesos indebidos",
                           "ELIGE TU 2FA", "NO COMPARTAS CÓDIGOS", "CUENTA PROTEGIDA"),
    "seguridad-menores": ("Seguridad digital de menores: qué revisar en sus cuentas", "Chats y videojuegos: cómo proteger la privacidad de los menores",
                          "¿CUENTA SEGURA?", "RIESGOS EN CHATS", "PRIVACIDAD INFANTIL"),
    "reservas-vacaciones": ("Reservas de hotel falsas: cómo verificar un mensaje de pago", "Viajes online: señales de un alojamiento sospechoso",
                            "¿RESERVA FALSA?", "NO PAGUES FUERA", "REVISA EL ALOJAMIENTO"),
    "deepfake-video": ("Vídeos con IA: cómo comprobar si una declaración es auténtica", "Deepfakes virales: señales para no compartir un vídeo manipulado",
                       "¿VÍDEO FALSO?", "DEEPFAKE VIRAL", "VERIFICA EL CLIP"),
}

def opciones(tema):
    """Devuelve exactamente tres parejas (título, rótulo), sin duplicados."""
    base = re.sub(r"\s+", " ", tema["tema"]).strip()
    id_tema = tema.get("id", "")
    manual = ALTERNATIVAS.get(id_tema)
    if manual:
        titulos = [base, manual[0], manual[1]]
        rotulos = [manual[2], manual[3], manual[4]]
    else:
        # Temas futuros: propuestas seguras derivadas del propio título, sin
        # inventar una cifra ni una noticia que no esté en el documental.
        asunto = re.split(r"\s*:\s*", base, maxsplit=1)[0].strip()
        descripcion = re.split(r"\s*:\s*", base, maxsplit=1)[-1].strip()
        titulos = [
            base,
            f"{asunto}: qué señales conviene comprobar y cómo actuar",
            f"{asunto}: guía práctica para proteger tus datos y cuentas",
        ]
        rotulos = [asunto.upper()[:32], "¿CÓMO ACTUAR?", "GUÍA DE SEGURIDAD"]
        if len(descripcion) < 8:
            raise ValueError("El título requiere revisión editorial")
    titulos = [t.strip() for t in titulos]
    rotulos = [t.strip() for t in rotulos]
    if len(titulos) != 3 or len(set(t.casefold() for t in titulos)) != 3:
        raise ValueError("Los tres títulos deben ser distintos")
    if any(not 16 <= len(x) <= 100 for x in titulos):
        raise ValueError("Título de YouTube vacío o más largo que 100 caracteres")
    if len(set(rotulos)) != 3 or any(not 3 <= len(x) <= 34 for x in rotulos):
        raise ValueError("Rótulos de miniatura no aptos")
    return list(zip(titulos, rotulos))

def archivo_titulo(ruta, valor):
    Path(ruta).write_text(valor+"\n", encoding="utf-8")

def guardar_experimento(tema, rutas, carpeta):
    """Escribe tres títulos/parejas, una comparación y un manifiesto auditable."""
    carpeta = Path(carpeta)
    pares = opciones(tema)
    if len(rutas) != 3:
        raise RuntimeError("Faltan tres miniaturas")
    fotos = [Image.open(p).convert("RGB") for p in rutas]
    if any(i.size != (1280, 720) for i in fotos):
        raise RuntimeError("Las miniaturas deben ser 1280x720")
    hashes = [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in rutas]
    if len(set(hashes)) != 3:
        raise RuntimeError("Las tres miniaturas son idénticas")
    if any(Path(p).stat().st_size > 2_000_000 for p in rutas):
        raise RuntimeError("Miniatura supera 2 MB")
    for idx,(titulo,rotulo) in enumerate(pares):
        archivo_titulo(carpeta / ("titulo.txt" if idx == 0 else f"titulo_{idx+1}.txt"),titulo)
    archivo_titulo(carpeta/"titulos_alternativos.txt", "\n".join(
        f"{i+1}. {t}" for i,(t,_) in enumerate(pares)))
    manifest = {
        "canal":"alerta_binaria",
        "formato":"largo",
        "tema_id":tema["id"],
        "estado":"tres_opciones_para_revision",
        "experimento_automatico":False,
        "privacidad_requerida":"private",
        "variantes":[{
            "variante":i+1,
            "titulo":t,
            "rotulo":rotulo,
            "archivo_titulo":"titulo.txt" if i==0 else f"titulo_{i+1}.txt",
            "miniatura":Path(rutas[i]).name,
            "miniatura_sha256":hashes[i],
        }for i,(t,rotulo) in enumerate(pares)],
    }
    (carpeta/"experimento_titulos_miniaturas.json").write_text(
        json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"
    )
    mosaic = Image.new("RGB",(960,810),(12,20,29))
    draw=ImageDraw.Draw(mosaic)
    try:
        font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",18)
        big=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",23)
    except OSError:
        font=ImageFont.load_default()
        big=font
    for i,im in enumerate(fotos):
        cell=ImageOps.fit(im,(480,270))
        mosaic.paste(cell,(0,i*270))
        draw.text((495,i*270+30),f"OPCIÓN {i+1}",font=big,fill=(75,229,209))
        for j,linea in enumerate(_wrap(pares[i][0],36)):
            draw.text((495,i*270+80+j*28),linea,
                      font=font,fill=(245,248,250))
    mosaic.save(carpeta/"comparativa_3_miniaturas.jpg",quality=88,optimize=True)
    return manifest

def _wrap(text,n):
    words=text.split()
    lines=[];line=""
    for word in words:
        candidate=(line+" "+word).strip()
        if len(candidate)>n and line:
            lines.append(line);line=word
        else:
            line=candidate
    if line:lines.append(line)
    return lines

def validar_paquete(carpeta):
    """Bloquea la subida si falta una pareja o si se han modificado imágenes."""
    carpeta=Path(carpeta)
    path=carpeta/"experimento_titulos_miniaturas.json"
    if not path.is_file():
        raise RuntimeError("Falta el manifiesto de tres opciones de Alerta Binaria")
    manifest=json.loads(path.read_text(encoding="utf-8"))
    vs=manifest.get("variantes",[])
    if (manifest.get("canal")!="alerta_binaria" or manifest.get("formato")!="largo"
            or manifest.get("privacidad_requerida")!="private"
            or len(vs)!=3):
        raise RuntimeError("Paquete editorial incompleto o privacidad incorrecta")
    titles=[]
    hashes=[]
    for i,item in enumerate(vs,1):
        if item.get("variante")!=i:
            raise RuntimeError("Variantes no ordenadas")
        name=("titulo.txt" if i==1 else f"titulo_{i}.txt")
        foto=("miniatura.jpg" if i==1 else f"miniatura_{i}.jpg")
        if item.get("archivo_titulo")!=name or item.get("miniatura")!=foto:
            raise RuntimeError("No coincide el archivo de título o portada")
        title=(carpeta/name).read_text(encoding="utf-8").strip()
        img=carpeta/foto
        digest=hashlib.sha256(img.read_bytes()).hexdigest()
        with Image.open(img) as picture:
            if picture.size!=(1280,720) or picture.format!="JPEG":
                raise RuntimeError("Miniatura no válida 1280x720 JPEG")
        if not title or title!=item.get("titulo") or not 16<=len(title)<=100:
            raise RuntimeError("Título incorrecto, truncado o no coincide")
        if img.stat().st_size>2_000_000 or digest!=item.get("miniatura_sha256"):
            raise RuntimeError("La miniatura no coincide con el manifiesto")
        titles.append(title.casefold())
        hashes.append(digest)
    if len(set(titles))!=3 or len(set(hashes))!=3:
        raise RuntimeError("Títulos o miniaturas repetidos")
    if not (carpeta/"titulos_alternativos.txt").is_file():
        raise RuntimeError("Falta lista de títulos")
    if not (carpeta/"comparativa_3_miniaturas.jpg").is_file():
        raise RuntimeError("Falta comparativa de miniaturas")
    return manifest

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--validar",action="store_true")
    parser.add_argument("--carpeta",default="videos_largos_alerta/trabajo")
    args=parser.parse_args()
    if args.validar:
        manifest=validar_paquete(args.carpeta)
        print("AB-90: tres títulos y tres miniaturas verificadas:",manifest["tema_id"])
    else:
        parser.error("Usa --validar; la generación se realiza al crear el documental")

if __name__=="__main__":
    main()
