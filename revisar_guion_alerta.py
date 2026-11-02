"""AB-32.1 — Auditoría editorial de Alerta Binaria.

Uso:
    python revisar_guion_alerta.py --canal alerta_binaria

Integración:
    from revisar_guion_alerta import revisar

Mantiene compatibilidad con AB-30.1.
No verifica automáticamente toda la exactitud factual.
"""

import argparse
import json
import os
import re
import unicodedata

from datetime import datetime, timezone
from pathlib import Path


# =====================================================
# CONFIGURACIÓN
# =====================================================

RAIZ = Path(__file__).resolve().parent

GUION = RAIZ / "guiones/guion.txt"
TEMA = RAIZ / "guiones/tema_actual.txt"

REPORTE = (
    RAIZ / "guiones/informe_editorial_alerta.json"
)


# =====================================================
# CIERRES PROMOCIONALES
# =====================================================

CIERRES = (
    "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital.",
    "Sigue a Alerta Binaria para proteger mejor tu privacidad.",
    "Descubre más consejos de ciberseguridad en Alerta Binaria.",
)


# =====================================================
# PALABRAS GENÉRICAS
# =====================================================

STOP = set("""
a al algo alguien alguna algunas alguno algunos
ante antes aprender abusando abusar abuso
configuracion configura configuraciones
revela revelar protegerte protegerse protege
datos compartida compartido compartidas
compartidos importante importancia claves
recomendaciones actuar ayuda ayudar caso casos
causas como con consejo consejos contra cual
cuando cuales de deber debemos debes debe
deben del despues desde detectar deteccion
es en entre error errores esta estas este estos
estar estan forma formas frecuente frecuentes
hacer hacia identificar intento intentos
informacion internet las les lo los la mas
mediante mejor mejores muy no nos nuestras
nuestros nueva nuevas nuevo nuevos o otro
otra otros otras para pasos persona personas
poder porque por practica practicas prevenir
prevencion primeras primeros principiante
principiantes proteger proteccion que quien
quienes reconocer revisar riesgo riesgos
saber se seguridad senal senales si sin
sistema sistemas sobre sus tambien tener
tiene tienen tipos toda todas todo todos
tras tu tus un una unas uno unos usar uso
utiliza utilizar utilizados varios varias
ver verificar y ya online digital digitales
falsa falso falsas falsos fraudulenta
fraudulentas fraudulento fraudulentos
sospechosa sospechoso sospechosas sospechosos
alternativa alternativas relacionado
relacionados relacionada relacionadas
""".split())


# =====================================================
# DOMINIOS TEMÁTICOS
# =====================================================

# Cada dominio contiene:
#
# 1. Expresión que identifica el tema.
# 2. Expresiones admitidas en el guion.
# 3. Palabras cubiertas por el dominio.


DOMINIOS = {

    "tarjetas_de_embarque": (
        r"\b(?:tarjetas?|pases?)\s+de\s+embarque\b|"
        r"\bboarding\s+passes?\b",

        r"\b(?:tarjetas?|pases?)\s+de\s+embarque\b|"
        r"\bboarding\s+passes?\b|"
        r"\bpase\s+para\s+(?:abordar|subir\s+al\s+avion)\b",

        (
            "tarjeta", "tarjetas", "pase", "pases",
            "embarque", "boarding", "pass"
        ),
    ),

    "enlace_pulsado": (
        r"\b(?:pulsaste|pinchaste|abriste|clicaste)"
        r"\s+(?:un|el)\s+enlace\b|"
        r"\b(?:tras|despues\s+de)\s+"
        r"(?:pulsar|abrir)\s+(?:un|el)\s+enlace\b",

        r"\b(?:pulsaste|pinchaste|abriste|clicaste)"
        r"\s+(?:un|el)\s+enlace\b|"
        r"\b(?:has|haber)\s+(?:abierto|pulsado)"
        r"\s+(?:un|el)\s+enlace\b|"
        r"\b(?:tras|despues\s+de)\s+"
        r"(?:pulsar|abrir)\s+(?:un|el)\s+enlace\b",

        (
            "pulsaste", "pinchaste", "abriste",
            "clicaste", "pulsar", "abrir"
        ),
    ),

    "altavoces_inteligentes": (
        r"\baltavoces?\s+inteligentes?\b|"
        r"\basistentes?\s+de\s+voz\b",

        r"\baltavoces?\s+inteligentes?\b|"
        r"\basistentes?\s+de\s+voz\b|"
        r"\b(?:altavoz|altavoces|asistente\s+virtual)\b",

        (
            "altavoz", "altavoces",
            "inteligente", "inteligentes",
            "asistente", "voz"
        ),
    ),

    "tarjetas_virtuales": (
        r"\btarjetas?\s+virtuales?\b",

        r"\btarjetas?\s+virtuales?\b|"
        r"\btarjeta\s+digital\b|"
        r"\bvirtual\s+card\b",

        (
            "tarjeta", "tarjetas", "virtual", "virtuales"
        ),
    ),

    "transferencias_inmediatas": (
        r"\btransferencias?\s+inmediatas?\b",

        r"\btransferencias?\s+inmediatas?\b|"
        r"\benvio\s+instantaneo\s+de\s+dinero\b",

        (
            "transferencia", "transferencias",
            "inmediata", "inmediatas"
        ),
    ),

    "cajeros_automaticos": (
        r"\bcajeros?\s+automaticos?\b|"
        r"\b(?:atm|cajero)\b",

        r"\bcajeros?\s+automaticos?\b|"
        r"\b(?:atm|cajero)\b|"
        r"\bmaquina\s+de\s+sacar\s+dinero\b",

        (
            "cajero", "cajeros",
            "automatico", "automaticos", "atm"
        ),
    ),

    "paqueteria": (
        r"\bpaqueteria\b|"
        r"\b(?:reparto|entrega)\s+de\s+paquet\w*\b|"
        r"\bpaquetes?\b",

        r"\bpaqueteria\b|"
        r"\bpaquetes?\b|"
        r"\b(?:reparto|entrega|envio)\s+de\s+paquet\w*\b",

        (
            "paqueteria", "paquete", "paquetes",
            "reparto", "entrega"
        ),
    ),

    "cuentas_online": (
        r"\bcuentas?\s+(?:de|en)\s+"
        r"(?:steam|google|instagram|tiktok|facebook)\b|"
        r"\bsesiones?\s+de\s+cuenta\b",

        r"\bcuentas?\s+(?:de|en)\s+"
        r"(?:steam|google|instagram|tiktok|facebook)\b|"
        r"\bcuentas?\b|"
        r"\bperfil\s+de\s+usuario\b",

        (
            "cuenta", "cuentas"
        ),
    ),

    "chats": (
        r"\bchats?\b|"
        r"\bconversacion(?:es)?\b|"
        r"\bmensajeria\b",

        r"\bchats?\b|"
        r"\bconversacion(?:es)?\b|"
        r"\bmensajeria\b|"
        r"\bmensaj(?:e|es)\s+privad\w*\b|"
        r"\bte\s+escrib\w*\b|"
        r"\bte\s+contact\w*\b",

        (
            "chat", "chats", "conversacion",
            "conversaciones", "mensajeria"
        ),
    ),

    "desconocidos": (
        r"\bdesconocid\w*\b|"
        r"\bpersona\w*\s+que\s+no\s+conoc\w*\b",

        r"\bdesconocid\w*\b|"
        r"\b(?:persona\w*|alguien)\s+"
        r"que\s+no\s+conoc\w*\b|"
        r"\bno\s+conoc\w*\b|"
        r"\bquien\s+te\s+escrib\w*\b|"
        r"\bperfil\s+no\s+identificado\b",

        (
            "desconocido", "desconocidos",
            "desconocida", "desconocidas"
        ),
    ),

    "sms": (
        r"\bsms\b|"
        r"\bsmishing\b|"
        r"\bmensaje\s+de\s+texto\b",

        r"\bsms\b|"
        r"\bsmishing\b|"
        r"\bmensaje\s+de\s+texto\b",

        (
            "sms", "smishing", "mensaje",
            "mensajes", "texto"
        ),
    ),

    "correo": (
        r"\bcorreo\b|"
        r"\bemail\b|"
        r"\be\s*mail\b|"
        r"\bphishing\b",

        r"\bcorreos?\b|"
        r"\bemail\b|"
        r"\be\s*mail\b|"
        r"\bphishing\b|"
        r"\bremitente\b|"
        r"\bbandeja\s+de\s+entrada\b",

        (
            "correo", "correos",
            "email", "phishing", "electronico"
        ),
    ),

    "codigos_de_verificacion": (
        r"\bcodig\w*\s+de\s+"
        r"(?:verificacion|confirmacion|acceso)\b|"
        r"\b(?:2fa|mfa|otp)\b|"
        r"\bdoble\s+factor\b|"
        r"\bdos\s+pasos\b|"
        r"\bautenticacion\b",

        r"\bcodig\w*\s+(?:de\s+)?"
        r"(?:verificacion|confirmacion|acceso|temporal\w*)\b|"
        r"\b(?:2fa|mfa|otp)\b|"
        r"\bdoble\s+factor\b|"
        r"\bdos\s+pasos\b|"
        r"\bautenticacion\b|"
        r"\bcodig\w*\b.{0,35}"
        r"\b(?:cuenta|sesion|compartir|compartas)\b",

        (
            "codigo", "codigos",
            "verificacion", "confirmacion",
            "acceso", "doble", "factor",
            "pasos", "autenticacion",
            "otp", "2fa", "mfa"
        ),
    ),

    "qr": (
        r"\bqr\b|"
        r"\bquishing\b",

        r"\bqr\b|"
        r"\bquishing\b|"
        r"\bcodigo\s+cuadrado\b",

        (
            "qr", "quishing"
        ),
    ),

    "suplantacion": (
        r"\bsuplant\w*\b|"
        r"\bhacerse\s+pasar\b|"
        r"\bidentidad\s+falsa\b",

        r"\bsuplant\w*\b|"
        r"\b(?:se\s+hace|se\s+hacen|hacerse|fing\w*)"
        r"\s+pasar\b|"
        r"\bimit\w*\s+(?:a\s+)?(?:una?\s+)?"
        r"(?:entidad|empresa|persona|marca|comercio|tienda)\b|"
        r"\bidentidad\s+falsa\b",

        (
            "suplantacion", "suplantar",
            "suplanta", "suplantan", "identidad"
        ),
    ),

    "tiendas": (
        r"\btiendas?\b|"
        r"\bcomercio\w*\b|"
        r"\bcompras?\s+(?:en\s+linea|online)\b",

        r"\btiendas?\b|"
        r"\bcomercio\w*\b|"
        r"\b(?:web|pagina|sitio)\s+(?:de\s+)?compras\b|"
        r"\bcompras?\s+(?:en\s+linea|online)\b",

        (
            "tienda", "tiendas",
            "comercio", "comercios",
            "compras", "compra"
        ),
    ),

    "banco": (
        r"\bbanc\w*\b|"
        r"\bentidad\s+financiera\b",

        r"\bbanc\w*\b|"
        r"\bentidad\s+financiera\b|"
        r"\bcuenta\s+bancaria\b",

        (
            "banco", "bancos", "bancaria",
            "bancario", "entidad", "financiera"
        ),
    ),

    "enlaces": (
        r"\benlaces?\b|"
        r"\blinks?\b|"
        r"\burl\b",

        r"\benlaces?\b|"
        r"\blinks?\b|"
        r"\burl\b|"
        r"\bdireccion\s+web\b|"
        r"\bhipervinculo\b",

        (
            "enlace", "enlaces",
            "link", "links", "url"
        ),
    ),

    "empleo": (
        r"\bempleo\b|"
        r"\boferta\s+de\s+trabajo\b|"
        r"\btrabajo\s+falso\b",

        r"\bempleo\b|"
        r"\boferta\s+de\s+trabajo\b|"
        r"\bpuesto\s+de\s+trabajo\b|"
        r"\banuncio\s+laboral\b",

        (
            "empleo", "oferta", "ofertas",
            "trabajo", "laboral"
        ),
    ),

    "contrasenas": (
        r"\bcontrasen\w*\b|"
        r"\bpassword\b|"
        r"\bpasskeys?\b|"
        r"\bgestores?\s+de\s+(?:claves|contrasenas)\b",

        r"\bcontrasen\w*\b|"
        r"\bpassword\b|"
        r"\bpasskeys?\b|"
        r"\bgestores?\s+de\s+(?:claves|contrasenas)\b|"
        r"\bclave\s+de\s+acceso\b",

        (
            "contrasena", "contrasenas",
            "password", "passkey",
            "gestor", "claves", "clave"
        ),
    ),

    "wifi": (
        r"\bwi\s*fi\b|"
        r"\brouter\b|"
        r"\bred\s+(?:publica|inalambrica)\b",

        r"\bwi\s*fi\b|"
        r"\brouter\b|"
        r"\bred\s+(?:publica|inalambrica)\b|"
        r"\bpunto\s+de\s+acceso\b",

        (
            "wifi", "wi", "fi",
            "router", "red",
            "publica", "inalambrica"
        ),
    ),

    "llamadas": (
        r"\bllamadas?\b|"
        r"\bvishing\b",

        r"\bllamadas?\b|"
        r"\bvishing\b|"
        r"\bte\s+llama\w*\b|"
        r"\b(?:por|al)\s+telefono\b",

        (
            "llamada", "llamadas", "vishing"
        ),
    ),

    "malware": (
        r"\bmalware\b|"
        r"\bransomware\b|"
        r"\btroyano\b|"
        r"\bvirus\b|"
        r"\bsoftware\s+malicioso\b",

        r"\bmalware\b|"
        r"\bransomware\b|"
        r"\btroyano\b|"
        r"\bvirus\b|"
        r"\bsoftware\s+malicioso\b|"
        r"\bprograma\s+malicioso\b",

        (
            "malware", "ransomware",
            "troyano", "virus",
            "software", "malicioso"
        ),
    ),

    "copias": (
        r"\bcopias?\s+de\s+seguridad\b|"
        r"\bbackup\b|"
        r"\brespaldo\s+de\s+datos\b",

        r"\bcopias?\s+de\s+seguridad\b|"
        r"\bbackup\b|"
        r"\brespaldo\s+de\s+datos\b",

        (
            "copia", "copias",
            "backup", "respaldo"
        ),
    ),

    "redes_sociales": (
        r"\bredes?\s+sociales?\b|"
        r"\binstagram\b|"
        r"\btiktok\b|"
        r"\bfacebook\b|"
        r"\bwhatsapp\b|"
        r"\btelegram\b",

        r"\bredes?\s+sociales?\b|"
        r"\binstagram\b|"
        r"\btiktok\b|"
        r"\bfacebook\b|"
        r"\bwhatsapp\b|"
        r"\btelegram\b",

        (
            "red", "redes",
            "social", "sociales",
            "instagram", "tiktok",
            "facebook", "whatsapp",
            "telegram"
        ),
    ),

    "privacidad": (
        r"\bprivacidad\b|"
        r"\bdatos\s+personales\b|"
        r"\binformacion\s+privada\b",

        r"\bprivacidad\b|"
        r"\bdatos\s+personales\b|"
        r"\binformacion\s+privada\b|"
        r"\bdatos\s+privados\b",

        (
            "privacidad", "datos",
            "personales", "informacion",
            "privada", "privados"
        ),
    ),

    "aplicaciones": (
        r"\baplicaciones?\b|"
        r"\bapps?\b",

        r"\baplicaciones?\b|"
        r"\bapps?\b|"
        r"\bprogramas?\s+instalados?\b",

        (
            "aplicacion", "aplicaciones",
            "app", "apps"
        ),
    ),

    "fotografia": (
        r"\bfotografias?\b|"
        r"\bfotos?\b|"
        r"\bimagen\w*\s+compartid\w*\b",

        r"\bfotografias?\b|"
        r"\bfotos?\b|"
        r"\bimagen\w*\b",

        (
            "fotografia", "fotografias",
            "foto", "fotos", "imagen",
            "imagenes", "compartida"
        ),
    ),

    "telefono": (
        r"\btelefonos?\b|"
        r"\bmoviles?\b|"
        r"\bsmartphones?\b",

        r"\btelefonos?\b|"
        r"\bmoviles?\b|"
        r"\bsmartphones?\b|"
        r"\bdispositivo\s+movil\b",

        (
            "telefono", "telefonos",
            "movil", "moviles", "smartphone"
        ),
    ),

    "robo": (
        r"\b(?:roban|robado|robo|"
        r"sustraido|sustraccion)\b",

        r"\b(?:roban|robado|robo|"
        r"sustraido|sustraccion|"
        r"han\s+quitado|han\s+robado)\b",

        (
            "roban", "robado",
            "robo", "sustraido"
        ),
    ),

    "filtracion": (
        r"\bfiltracion\w*\b|"
        r"\bbrecha\s+de\s+datos\b",

        r"\bfiltracion\w*\b|"
        r"\bbrecha\s+de\s+datos\b|"
        r"\bdatos\s+expuestos\b",

        (
            "filtracion", "filtraciones", "brecha"
        ),
    ),

    "navegador": (
        r"\bnavegador\w*\b|"
        r"\bextension\w*\b",

        r"\bnavegador\w*\b|"
        r"\bextension\w*\b|"
        r"\bcomplemento\s+del\s+navegador\b",

        (
            "navegador", "navegadores",
            "extension", "extensiones"
        ),
    ),

    "videollamadas": (
        r"\bvideollamadas?\b|"
        r"\bvideoconferencia\w*\b|"
        r"\breunion\s+virtual\b",

        r"\bvideollamadas?\b|"
        r"\bvideoconferencia\w*\b|"
        r"\breunion\s+virtual\b",

        (
            "videollamada", "videollamadas",
            "videoconferencia", "reunion", "virtual"
        ),
    ),
}


# =====================================================
# AB-32.1 — ACCIONES DE PROTECCIÓN
# =====================================================

ACCIONES = (

    r"\b(?:comprueba|verifica|revisa|"
    r"contrasta|confirma|compara)\b",

    r"\b(?:bloquea|denuncia|reporta|"
    r"silencia|elimina)\b",

    r"\b(?:no|nunca)\s+"
    r"(?:(?:se|te|lo|la|los|las)\s+){0,2}"
    r"(?:compartas|facilites|entregues|envies|"
    r"pulses|abras|introduzcas|respondas|"
    r"descargues|instales|reenvies)\b",

    r"\b(?:activa|actualiza|cambia|"
    r"configura|desactiva|revoca|"
    r"guarda|cifra|restaura)\b",

    r"\b(?:contacta|consulta|llama)\b"
    r".{0,65}"
    r"\b(?:oficial|entidad|banco|servicio|"
    r"empresa|aerolinea)\b",

    r"\b(?:accede|entra|abre)\b"
    r".{0,55}"
    r"\b(?:oficial|por\s+tu\s+cuenta|"
    r"directamente)\b",

    r"\b(?:usa|utiliza)\b"
    r".{0,55}"
    r"\b(?:gestor|doble\s+factor|"
    r"autenticacion|aplicacion\s+oficial|"
    r"almacenamiento\s+seguro)\b",

    # No abrir = No abras.

    r"\b(?:no|nunca)\s+"
    r"(?:debes\s+|conviene\s+)?"
    r"(?:abrir|pulsar|compartir|entregar|"
    r"introducir|facilitar|seguir|descargar|"
    r"instalar|enviar|responder|reenviar)\b",

    # La primera medida es verificar...

    r"\b(?:primera|segunda|tercera)\s+"
    r"(?:medida|recomendacion|accion)\s+es\s+"
    r"(?:no\s+)?"
    r"(?:verificar|comprobar|revisar|eliminar|"
    r"bloquear|contactar|guardar|cifrar|"
    r"restaurar|activar|cambiar|abrir|compartir)\b",

    # La segunda es verificar...

    r"\b(?:la\s+)?"
    r"(?:primera|segunda|tercera)\s+es\s+"
    r"(?:no\s+)?"
    r"(?:verificar|comprobar|revisar|eliminar|"
    r"bloquear|contactar|guardar|cifrar|"
    r"restaurar|activar|cambiar|abrir|compartir)\b",

    # Debes verificar / conviene revisar.

    r"\b(?:conviene|debes|deberias|"
    r"es\s+recomendable|es\s+mejor|recomendamos)"
    r"\s+(?:no\s+)?"
    r"(?:verificar|comprobar|revisar|eliminar|"
    r"bloquear|contactar|guardar|cifrar|"
    r"restaurar|activar|cambiar|abrir|"
    r"compartir|configurar)\b",
)


# =====================================================
# AB-32.1 — MEDIDAS PARA COPIAS DE SEGURIDAD
# =====================================================

ACCIONES_PARA_COPIAS = (

    r"\b(?:copias?|backup|respaldo)\b"
    r".{0,90}"
    r"\b(?:restaur\w*|recuper\w*|guard\w*|"
    r"cifr\w*|verific\w*|comprob\w*|"
    r"prob\w*|almacen\w*|proteg\w*|activ\w*)\b",

    r"\b(?:guard\w*|cifr\w*|restaur\w*|"
    r"recuper\w*|verific\w*|comprob\w*|"
    r"prob\w*|activ\w*|almacen\w*)\b"
    r".{0,90}"
    r"\b(?:copias?|backup|respaldo)\b",

    r"\b(?:guarda|guardar|cifra|cifrar|"
    r"almacena|almacenar|restaura|restaurar)\b"
    r".{0,85}"
    r"\b(?:fotos?|archivos?|imagenes?)\b",
)


# =====================================================
# ALERTAS DE PRECISIÓN
# =====================================================

ALERTAS = (

    (
        "codigo_falso",

        r"\bcodig\w*\s+"
        r"(?:de\s+verificacion\s+)?fals\w*\b",

        "Un código auténtico también puede "
        "ser utilizado en una estafa.",
    ),

    (
        "https_no_demuestra",

        r"\b(?:https|candado|logotipo)\b"
        r".{0,65}"
        r"\b(?:demuestra|garantiza)\b"
        r".{0,35}"
        r"\b(?:seguro|legitimo|autentico)\b",

        "El candado, HTTPS o un logotipo "
        "no prueban por sí solos legitimidad.",
    ),

    (
        "garantias_absolutas",

        r"\b(?:infalible|100\s*%\s*segur\w*|"
        r"proteccion\s+garantizada)\b",

        "Evita promesas de seguridad absoluta.",
    ),

    (
        "cambio_de_trato",

        r"\b(?:usted|compruebe\s+usted|"
        r"no\s+comparta|revise\s+usted)\b",

        "Mantén el tuteo en la narración.",
    ),

    (
        "frase_vaga",

        r"\b(?:juego\s+de\s+palabras|"
        r"si\s+no\s+sabes\s+que\s+hacer)\b",

        "Sustituye frases vagas por "
        "recomendaciones aplicables.",
    ),
)


# =====================================================
# INSTRUCCIONES INSEGURAS
# =====================================================

INSEGURAS = (

    (
        "compartir_codigo",

        r"(?:^|[.!?;]\s+)"
        r"(?:comparte|envia|facilita|entrega|reenvia)"
        r"\s+(?:tu\s+|el\s+|los\s+)?codig\w*"
        r".{0,60}"
        r"\b(?:agente|soporte|operador|"
        r"asesor|desconocido|tercero)\b",

        "El guion aconseja compartir "
        "códigos con terceros.",
    ),

    (
        "introducir_codigo",

        r"(?:^|[.!?;]\s+)"
        r"(?:introduce|escribe|pega)"
        r"\s+(?:tu\s+|el\s+)?codig\w*"
        r".{0,60}"
        r"\b(?:enlace|pagina|web|sitio)"
        r"\s+(?:sospechoso|desconocido|recibido)\b",

        "El guion aconseja introducir "
        "códigos en un sitio sospechoso.",
    ),

    (
        "idioma_como_prueba",

        r"\b(?:comprueba|verifica|fijate|asegurate)"
        r"\s+si\s+(?:el\s+|un\s+)?"
        r"(?:chat|mensaje|correo)"
        r".{0,50}"
        r"\b(?:esta|es|escribe)\s+en\s+espanol\b",

        "El idioma del mensaje no demuestra "
        "su autenticidad.",
    ),
)


# =====================================================
# NORMALIZACIÓN
# =====================================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    texto = "".join(
        c
        for c in texto
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9%]+",
        " ",
        texto
    ).strip()


# =====================================================
# RETIRAR CIERRE PROMOCIONAL
# =====================================================

def quitar_cierre(guion):

    guion = " ".join(
        str(guion).split()
    ).strip()

    for cierre in CIERRES:

        if guion.casefold().endswith(
            cierre.casefold()
        ):

            return (
                guion[:-len(cierre)].strip(),
                cierre
            )

    return guion, ""


# =====================================================
# DIVIDIR FRASES
# =====================================================

def frases_de(texto):

    return [
        frase.strip()

        for frase in re.split(
            r"(?<=[.!?;])\s+",
            texto
        )

        if frase.strip()
    ]


# =====================================================
# RAÍCES DE PALABRAS
# =====================================================

def raiz(token):

    if (
        len(token) >= 7
        and token.endswith("es")
        and not token.endswith("aes")
    ):
        return token[:-2]

    if (
        len(token) >= 6
        and token.endswith("s")
    ):
        return token[:-1]

    return token


# =====================================================
# EXTRAER PALABRAS DEL TEMA
# =====================================================

def claves_importantes(tema):

    siglas = {
        "ssh", "wps", "nfc", "apk",
        "vpn", "usb", "pin", "dns",
        "ia", "ceo", "nft", "voz"
    }

    return list(
        dict.fromkeys(

            raiz(p)

            for p in normalizar(tema).split()

            if (
                len(p) >= 4
                or p in siglas
            )

            and p not in STOP
        )
    )


# =====================================================
# RELACIÓN ENTRE TEMA Y GUION
# =====================================================

def relacion_tema(tema, narracion):

    t = normalizar(
        tema
    )

    g = normalizar(
        narracion
    )

    # ======================================
    # CONCEPTOS DEL TEMA
    # ======================================

    dominios_tema = [

        nombre

        for nombre, (
            patron_t,
            _,
            _
        ) in DOMINIOS.items()

        if re.search(
            patron_t,
            t
        )
    ]

    # ======================================
    # CONCEPTOS PRESENTES
    # ======================================

    dominios_guion = [

        nombre

        for nombre in dominios_tema

        if re.search(
            DOMINIOS[nombre][1],
            g
        )
    ]

    ausentes = [

        nombre

        for nombre in dominios_tema

        if nombre not in dominios_guion
    ]

    conceptos_necesarios = len(
        dominios_tema
    )

    conceptos_cubiertos = len(
        dominios_guion
    )

    # ======================================
    # VOCABULARIO ESPECÍFICO
    # ======================================

    palabras_tema = claves_importantes(
        tema
    )

    palabras_guion = {
        raiz(p)
        for p in g.split()
    }

    coincidencias = [
        p
        for p in palabras_tema
        if p in palabras_guion
    ]

    cubiertas = {

        raiz(x)

        for nombre in dominios_tema

        for x in DOMINIOS[nombre][2]
    }

    residuales = [

        p

        for p in palabras_tema

        if p not in cubiertas
    ]

    presentes_residuales = [

        p

        for p in residuales

        if p in palabras_guion
    ]

    faltantes_residuales = [

        p

        for p in residuales

        if p not in palabras_guion
    ]

    # ======================================
    # REQUISITOS
    # ======================================

    if dominios_tema:

        residuales_necesarios = min(
            1,
            len(residuales)
        )

    else:

        residuales_necesarios = min(
            2,
            len(residuales)
        )

    coherente = (

        conceptos_cubiertos == conceptos_necesarios

        and len(
            presentes_residuales
        ) >= residuales_necesarios

        and (
            conceptos_necesarios > 0
            or residuales_necesarios > 0
        )
    )

    return {

        "coherente": bool(
            coherente
        ),

        "dominios_tema": dominios_tema,

        "dominios_guion": dominios_guion,

        "dominios_ausentes": ausentes,

        "dominios_necesarios": conceptos_necesarios,

        "palabras_clave_tema": palabras_tema,

        "coincidencias_tema": coincidencias,

        "conceptos_especificos_adicionales": (
            residuales
        ),

        "conceptos_adicionales_presentes": (
            presentes_residuales
        ),

        "conceptos_adicionales_ausentes": (
            faltantes_residuales
        ),

        "conceptos_adicionales_necesarios": (
            residuales_necesarios
        ),

        "metodo": (
            "dominios_obligatorios_y_"
            "palabras_especificas"
        ),
    }


# =====================================================
# AB-32.1 — AUDITORÍA PRINCIPAL
# =====================================================

def revisar(tema, guion):

    errores = []
    avisos = []
    alertas = []

    cuerpo, cierre = quitar_cierre(
        guion
    )

    frases = frases_de(
        cuerpo
    )

    texto = normalizar(
        cuerpo
    )

    total = len(
        guion.split()
    )

    palabras_cuerpo = len(
        cuerpo.split()
    )

    primera = (
        frases[0]
        if frases
        else ""
    )

    longitud_gancho = len(
        primera.split()
    )

    relacion = relacion_tema(
        tema,
        cuerpo
    )

    # ======================================
    # TEMA Y NARRACIÓN
    # ======================================

    if not tema.strip():

        errores.append(
            "El tema está vacío."
        )

    if not cuerpo:

        errores.append(
            "La narración principal está vacía."
        )

    # ======================================
    # LONGITUD TOTAL
    # ======================================

    if not 40 <= total <= 160:

        errores.append(
            f"Longitud total incompatible "
            f"con AB-8: {total} palabras (40-160)."
        )

    # ======================================
    # LONGITUD SIN DESPEDIDA
    # ======================================

    if not 70 <= palabras_cuerpo <= 100:

        errores.append(
            f"Narración de {palabras_cuerpo} "
            "palabras: exige entre 70 y 100, "
            "sin despedida."
        )

    elif palabras_cuerpo > 90:

        avisos.append(
            "La narración supera el objetivo "
            "recomendado de 70-90 palabras."
        )

    # ======================================
    # CIERRE
    # ======================================

    if not cierre:

        avisos.append(
            "No se reconoce el cierre "
            "promocional automático del canal."
        )

    # ======================================
    # ESTRUCTURA
    # ======================================

    if len(frases) < 3:

        errores.append(
            "El guion necesita al menos "
            "tres frases completas."
        )

    elif not 5 <= len(frases) <= 9:

        avisos.append(
            "Se recomiendan 5-7 frases "
            "para un Short."
        )

    # ======================================
    # ETIQUETAS INTERNAS
    # ======================================

    if re.search(
        r"<\s*/?think\b|"
        r"<\|im_(?:start|end)\|>|"
        r"```|loading model|"
        r"tokens predicted|prompt eval|"
        r"truncated|tema obligatorio|"
        r"reglas obligatorias|tu tarea es|"
        r"formato de salida|"
        r"como modelo de lenguaje",

        guion,
        re.I
    ):

        errores.append(
            "El guion contiene etiquetas "
            "o instrucciones internas de Qwen3."
        )

    # ======================================
    # FRASES REPETIDAS
    # ======================================

    repetidas = [
        normalizar(frase)

        for frase in frases

        if len(frase.split()) >= 4
    ]

    if len(repetidas) != len(
        set(repetidas)
    ):

        errores.append(
            "Se repite literalmente una "
            "frase de la narración."
        )

    # ======================================
    # COHERENCIA TEMÁTICA
    # ======================================

    if not relacion["coherente"]:

        motivo = []

        if relacion[
            "dominios_ausentes"
        ]:

            motivo.append(
                "conceptos ausentes: "
                + ", ".join(
                    relacion[
                        "dominios_ausentes"
                    ]
                )
            )

        if (
            len(
                relacion[
                    "conceptos_adicionales_presentes"
                ]
            )

            < relacion[
                "conceptos_adicionales_necesarios"
            ]
        ):

            motivo.append(
                "vocabulario específico insuficiente; "
                "faltan: "
                + ", ".join(
                    relacion[
                        "conceptos_adicionales_ausentes"
                    ][:5]
                )
            )

        if not motivo:

            motivo.append(
                "no se identifican conceptos "
                "evaluables del tema"
            )

        errores.append(
            "El guion no desarrolla el tema "
            "seleccionado ("
            + "; ".join(motivo)
            + "). Menciona y explica el objeto "
            "o mecanismo concreto del tema."
        )

    # ======================================
    # GANCHO
    # ======================================

    if (
        primera
        and not 6 <= longitud_gancho <= 14
    ):

        avisos.append(
            f"Gancho de {longitud_gancho} palabras; "
            "se recomiendan 6-14."
        )

    if normalizar(primera).startswith(
        (
            "sabias que",
            "hoy vamos a",
            "en este video",
            "te voy a explicar",
            "quedate hasta el final"
        )
    ):

        avisos.append(
            "El gancho inicial es genérico."
        )

    # ======================================
    # FRASES EXTENSAS
    # ======================================

    if any(
        len(frase.split()) > 32
        for frase in frases
    ):

        avisos.append(
            "Hay frases de más de 32 palabras; "
            "conviene dividirlas."
        )

    # ======================================
    # AB-32.1 — DETECTAR CONSEJOS
    # ======================================

    acciones = [

        i

        for i, patron in enumerate(
            ACCIONES,
            1
        )

        if re.search(
            patron,
            texto
        )
    ]

    if not acciones:

        errores.append(
            "No se detecta una medida de "
            "protección concreta y aplicable."
        )

    # ======================================
    # AB-32.1 — PROTEGER COPIAS
    # ======================================

    accion_especifica_copias = None

    if "copias" in relacion[
        "dominios_tema"
    ]:

        accion_especifica_copias = any(

            any(
                re.search(
                    patron,
                    normalizar(frase)
                )

                for patron in ACCIONES_PARA_COPIAS
            )

            and any(
                re.search(
                    patron,
                    normalizar(frase)
                )

                for patron in ACCIONES
            )

            for frase in frases
        )

        if not accion_especifica_copias:

            errores.append(
                "El tema trata de copias de seguridad, "
                "pero no hay una medida específica "
                "para guardarlas, protegerlas, "
                "verificarlas o restaurarlas."
            )

    # ======================================
    # ALERTAS DE PRECISIÓN
    # ======================================

    for (
        codigo,
        patron,
        explicacion
    ) in ALERTAS:

        if re.search(
            patron,
            texto
        ):

            avisos.append(
                explicacion
            )

            alertas.append(
                {
                    "codigo": codigo,
                    "nivel": "revision",
                    "explicacion": explicacion
                }
            )

    # ======================================
    # INSTRUCCIONES INSEGURAS
    # ======================================

    texto_con_puntuacion = (
        unicodedata.normalize(
            "NFD",
            cuerpo.casefold()
        )
    )

    texto_con_puntuacion = "".join(

        caracter

        for caracter in texto_con_puntuacion

        if unicodedata.category(
            caracter
        ) != "Mn"
    )

    for (
        codigo,
        patron,
        explicacion
    ) in INSEGURAS:

        if re.search(
            patron,
            texto_con_puntuacion,
            re.I | re.S
        ):

            errores.append(
                explicacion
            )

            alertas.append(
                {
                    "codigo": codigo,
                    "nivel": "bloqueo",
                    "explicacion": explicacion
                }
            )

    # ======================================
    # CIFRAS
    # ======================================

    if re.search(
        r"\b\d+(?:[.,]\d+)?\s*%",
        cuerpo
    ):

        avisos.append(
            "Se incluye un porcentaje "
            "que requiere una fuente verificable."
        )

    # ======================================
    # INFORME FINAL
    # ======================================

    return {

        "canal": "alerta_binaria",

        "fase": "AB-32.1",

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "estado": (
            "bloqueado"
            if errores
            else "apto_editorialmente"
        ),

        "tema": tema,

        "palabras_total": total,

        "palabras_cuerpo": palabras_cuerpo,

        "numero_frases": len(
            frases
        ),

        "palabras_primera_frase": longitud_gancho,

        "cierre_automatico_identificado": (
            bool(cierre)
        ),

        **relacion,

        "acciones_detectadas": len(
            acciones
        ),

        "accion_especifica_copias": (
            accion_especifica_copias
        ),

        "alertas_de_precision": alertas,

        "errores": list(
            dict.fromkeys(errores)
        ),

        "avisos": list(
            dict.fromkeys(avisos)
        ),

        "requiere_revision_humana": True,

        "verificacion_factual_automatica": False,
    }


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        required=True,
        choices=["alerta_binaria"]
    )

    args = parser.parse_args()

    # ======================================
    # PROTEGER OTROS CANALES
    # ======================================

    if os.environ.get(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise SystemExit(
            "Este revisor solo funciona "
            "con Alerta Binaria."
        )

    # ======================================
    # LEER ARCHIVOS
    # ======================================

    errores_lectura = []

    def leer(ruta):

        try:

            return ruta.read_text(
                encoding="utf-8"
            ).strip()

        except (
            OSError,
            UnicodeError
        ) as error:

            errores_lectura.append(
                f"No se pudo leer {ruta.name}: {error}"
            )

            return ""

    tema = leer(
        TEMA
    )

    guion = leer(
        GUION
    )

    # ======================================
    # EJECUTAR REVISIÓN
    # ======================================

    informe = revisar(
        tema,
        guion
    )

    if errores_lectura:

        informe["errores"] = (
            errores_lectura
            + informe["errores"]
        )

        informe["estado"] = (
            "bloqueado"
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    REPORTE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORTE.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ),
        flush=True
    )

    # ======================================
    # BLOQUEAR GUIONES INCORRECTOS
    # ======================================

    if informe["errores"]:

        raise SystemExit(
            "AB-32.1: guion bloqueado. "
            "Revisa informe_editorial_alerta.json"
        )

    print(
        "AB-32.1: controles automáticos superados; "
        "revisar avisos antes de publicar.",
        flush=True
    )


if __name__ == "__main__":
    main()
