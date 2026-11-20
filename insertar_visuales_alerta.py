"""AB-34.2 — Escenas vinculadas a la frase narrada de Alerta Binaria.

Se ejecuta después de generar_video.py y antes de mejorar_short_alerta.py.

Solo genera tarjetas vectoriales locales; no añade imágenes externas.

No modifica Dato Nebular, el audio, el minijuego,
la descripción ni la privacidad.
"""

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
import unicodedata

from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


# =====================================================
# CONFIGURACIÓN
# =====================================================

RAIZ = Path(__file__).resolve().parent

VIDEO = RAIZ / "videos/short.mp4"

GUION = RAIZ / "guiones/guion.txt"

TEMA = RAIZ / "guiones/tema_actual.txt"

DESCRIPCION = RAIZ / "guiones/descripcion.txt"

CREDITOS = RAIZ / "videos/creditos.txt"

INFORME = RAIZ / "videos/informe_visuales_alerta.json"


ANCHO = 480
ALTO = 154

POS_X = 30
POS_Y = 70

FPS_TARJETA = 12

MAX_ESCENAS = 4


# =====================================================
# CIERRES PROMOCIONALES
# =====================================================

CIERRES = (
    "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital.",
    "Sigue a Alerta Binaria para proteger mejor tu privacidad.",
    "Descubre más consejos de ciberseguridad en Alerta Binaria.",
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
        r"\s+",
        " ",
        texto
    ).strip()


def tiene(texto, patron):

    return bool(
        re.search(
            patron,
            texto,
            flags=re.I
        )
    )


# =====================================================
# ELIMINAR DESPEDIDA
# =====================================================

def narracion_sin_cierre(guion):

    texto = " ".join(
        guion.split()
    ).strip()

    for cierre in CIERRES:

        if texto.casefold().endswith(
            cierre.casefold()
        ):

            return (
                texto[:-len(cierre)].strip(),
                cierre
            )

    return texto, ""


# =====================================================
# AB-34.2 — IDENTIFICAR CATEGORÍA
# =====================================================

def categoria_tematica(tema):

    t = normalizar(tema)

    llamada = tiene(
        t,
        r"\b(?:llamad\w*|vishing|telefono|telefonica)\b"
    )

    clave = tiene(
        t,
        r"\b(?:contrasen\w*|claves?|password\w*)\b"
    )

    # ======================================
    # PRIORIDAD: LLAMADAS QUE PIDEN CLAVES
    # ======================================

    if llamada and clave:
        return "llamada_claves"

    if llamada:
        return "llamadas"

    if tiene(
        t,
        r"\b(?:sms|smishing|mensaje de texto)\b"
    ):
        return "sms"

    if tiene(
        t,
        r"\b(?:qr|quishing)\b"
    ):
        return "qr"

    if tiene(
        t,
        r"\b(?:copias? de seguridad|backup|respaldo)\b"
    ):
        return "copias"

    if tiene(
        t,
        r"\b(?:whatsapp|chats?|mensajeria|desconocid\w*)\b"
    ):
        return "chats"

    if tiene(
        t,
        r"\b(?:tiendas?|comercio\w*|compras? online)\b"
    ):
        return "tiendas"

    if tiene(
        t,
        r"\b(?:correos?|email|phishing)\b"
    ):
        return "correo"

    if tiene(
        t,
        r"\b(?:contrasen\w*|password\w*|passkey\w*)\b"
    ):
        return "claves"

    if tiene(
        t,
        r"\b(?:wifi|wi fi|router)\b"
    ):
        return "wifi"

    if tiene(
        t,
        r"\b(?:enlaces?|links?|url)\b"
    ):
        return "enlaces"

    return "sin_categoria"


# =====================================================
# AB-34.2 — REGLAS DE COINCIDENCIA
# =====================================================

# Cada regla contiene:
#
# 1. Expresión que debe aparecer en la frase.
# 2. Mensaje que se mostrará.
# 3. Puntuación de confianza.
#
# No se muestra ninguna instrucción si la frase
# narrada no respalda su contenido.


REGLAS = {

    # ======================================
    # LLAMADAS QUE PIDEN CONTRASEÑAS
    # ======================================

    "llamada_claves": [

        (
            r"\b(?:cuelga|colgar|corta|cortar|finaliza)\b"
            r".{0,100}"
            r"\b(?:oficial|verific|comprueb|contact|llama|busca)\w*\b",

            "CUELGA Y VERIFICA",
            10
        ),

        (
            r"\b(?:no|nunca)\b"
            r".{0,40}"
            r"\b(?:dar|d[ea]s|compart\w*|revel\w*|"
            r"facilit\w*|dict\w*|proporcion\w*)\b"
            r".{0,75}"
            r"\b(?:clave\w*|contrasen\w*|password\w*|"
            r"datos|informacion)\b",

            "NO REVELES DATOS",
            9
        ),

        (
            r"\b(?:verific\w*|comprob\w*|contact\w*|"
            r"consult\w*)\b"
            r".{0,100}"
            r"\b(?:oficial|entidad|banco|empresa)\b",

            "VERIFICA EL ORIGEN",
            8
        ),

        (
            r"\b(?:llamad\w*|telefono|telefonica)\b"
            r".{0,80}"
            r"\b(?:pide|solicita|pregunta|exige)\b"
            r".{0,50}"
            r"\b(?:clave\w*|contrasen\w*|password\w*)\b",

            "TE PIDEN UNA CLAVE",
            7
        ),
    ],

    # ======================================
    # LLAMADAS
    # ======================================

    "llamadas": [

        (
            r"\b(?:cuelga|colgar|corta|cortar)\b"
            r".{0,100}"
            r"\b(?:oficial|llama|contact|verific)\w*\b",

            "CUELGA Y VERIFICA",
            9
        ),

        (
            r"\b(?:llama|contacta|verifica|consulta)\b"
            r".{0,80}"
            r"\b(?:oficial|banco|empresa|entidad)\b",

            "USA EL CANAL OFICIAL",
            8
        ),

        (
            r"\b(?:llamad\w*|telefono)\b"
            r".{0,75}"
            r"\b(?:suplant\w*|fing\w*|pide|solicita)\b",

            "LLAMADA SOSPECHOSA",
            6
        ),
    ],

    # ======================================
    # SMS
    # ======================================

    "sms": [

        (
            r"\b(?:no|nunca)\b"
            r".{0,25}"
            r"\b(?:abras?|pulses?|pinches?|sigas?)\b"
            r".{0,70}"
            r"\b(?:enlace|link|url)\b",

            "NO ABRAS EL ENLACE",
            9
        ),

        (
            r"\b(?:verific\w*|comprueb\w*|contact\w*)\b"
            r".{0,95}"
            r"\b(?:banco|oficial|empresa|remitente)\b",

            "VERIFICA EL REMITENTE",
            8
        ),

        (
            r"\b(?:sms|mensaje de texto|smishing)\b"
            r".{0,100}"
            r"\b(?:banco|enlace|paquete|pide|suplant\w*)\b",

            "SMS SOSPECHOSO",
            6
        ),
    ],

    # ======================================
    # CÓDIGOS QR
    # ======================================

    "qr": [

        (
            r"\b(?:revis\w*|comprueb\w*|verific\w*)\b"
            r".{0,65}"
            r"\b(?:url|direccion|enlace|web|destino)\b",

            "REVISA EL DESTINO",
            9
        ),

        (
            r"\b(?:qr|codigo)\b"
            r".{0,75}"
            r"\b(?:pegad\w*|encima|sustituid\w*|"
            r"fals\w*|fraud\w*)\b",

            "QR SOSPECHOSO",
            7
        ),
    ],

    # ======================================
    # COPIAS DE SEGURIDAD
    # ======================================

    "copias": [

        (
            r"\b(?:prueb\w*|comprueb\w*|verific\w*)\b"
            r".{0,95}"
            r"\b(?:restaur\w*|recuper\w*|"
            r"copias?|backup|respaldo)\b",

            "COMPRUEBA TU COPIA",
            10
        ),

        (
            r"\b(?:guard\w*|almacen\w*|cifr\w*|"
            r"proteg\w*)\b"
            r".{0,100}"
            r"\b(?:copias?|backup|respaldo|"
            r"fotos?|archivos?)\b",

            "PROTEGE TU COPIA",
            9
        ),

        (
            r"\b(?:copias?|backup|respaldo)\b"
            r".{0,85}"
            r"\b(?:restaur\w*|recuper\w*|cifr\w*|"
            r"prote\w*|guard\w*)\b",

            "COPIA DE SEGURIDAD",
            7
        ),
    ],

    # ======================================
    # CHATS
    # ======================================

    "chats": [

        (
            r"\b(?:no|nunca)\b"
            r".{0,40}"
            r"\b(?:compart\w*|envies?|facilit\w*)\b"
            r".{0,80}"
            r"\b(?:codig\w*|clave\w*|datos|telefono)\b",

            "NO COMPARTAS DATOS",
            9
        ),

        (
            r"\b(?:bloque\w*|report\w*|denunci\w*)\b"
            r".{0,80}"
            r"\b(?:contacto|perfil|chat|desconocid\w*|"
            r"mensaje)\b",

            "BLOQUEA Y REPORTA",
            8
        ),

        (
            r"\b(?:chats?|whatsapp|mensaj\w*|"
            r"conversacion)\b"
            r".{0,90}"
            r"\b(?:desconocid\w*|sospechos\w*|"
            r"suplant\w*)\b",

            "REVISA QUIÉN ESCRIBE",
            7
        ),
    ],

    # ======================================
    # TIENDAS ONLINE
    # ======================================

    "tiendas": [

        (
            r"\b(?:verific\w*|comprueb\w*|revis\w*)\b"
            r".{0,80}"
            r"\b(?:dominio|web oficial|direccion|"
            r"contacto|comercio)\b",

            "REVISA EL COMERCIO",
            9
        ),

        (
            r"\b(?:tienda|comercio|compra)\b"
            r".{0,70}"
            r"\b(?:fals\w*|suplant\w*|estafa|"
            r"fraud\w*)\b",

            "TIENDA SOSPECHOSA",
            7
        ),
    ],

    # ======================================
    # CORREO ELECTRÓNICO
    # ======================================

    "correo": [

        (
            r"\b(?:no|nunca)\b"
            r".{0,35}"
            r"\b(?:puls\w*|abr\w*|sig\w*)\b"
            r".{0,60}"
            r"\b(?:enlace|link)\b",

            "EVITA EL ENLACE",
            9
        ),

        (
            r"\b(?:verific\w*|comprueb\w*|revis\w*)\b"
            r".{0,75}"
            r"\b(?:remitente|direccion|correo|empresa)\b",

            "REVISA EL REMITENTE",
            8
        ),

        (
            r"\b(?:correo|email|phishing)\b"
            r".{0,85}"
            r"\b(?:fals\w*|fraud\w*|suplant\w*|estafa)\b",

            "CORREO SOSPECHOSO",
            7
        ),
    ],

    # ======================================
    # CONTRASEÑAS
    # ======================================

    "claves": [

        (
            r"\b(?:no|nunca)\b"
            r".{0,35}"
            r"\b(?:reutilic\w*|repitas?|compart\w*)\b"
            r".{0,75}"
            r"\b(?:contrasen\w*|clave\w*)\b",

            "NO REUTILICES CLAVES",
            9
        ),

        (
            r"\b(?:activa|activar|habilita)\b"
            r".{0,60}"
            r"\b(?:doble factor|dos pasos|"
            r"autenticacion|2fa)\b",

            "ACTIVA DOBLE FACTOR",
            9
        ),

        (
            r"\b(?:usa|utiliza|elige)\b"
            r".{0,55}"
            r"\b(?:gestor de contrasenas|"
            r"gestor de claves)\b",

            "USA UN GESTOR",
            8
        ),
    ],

    # ======================================
    # WIFI
    # ======================================

    "wifi": [

        (
            r"\b(?:comprueb\w*|verific\w*|revis\w*)\b"
            r".{0,80}"
            r"\b(?:nombre|red|wifi|router)\b",

            "VERIFICA LA RED",
            8
        ),

        (
            r"\b(?:cambi\w*|actualiz\w*|proteg\w*)\b"
            r".{0,80}"
            r"\b(?:contrasena|router|firmware)\b",

            "PROTEGE EL ROUTER",
            8
        ),
    ],

    # ======================================
    # ENLACES
    # ======================================

    "enlaces": [

        (
            r"\b(?:revis\w*|comprob\w*|verific\w*)\b"
            r".{0,85}"
            r"\b(?:url|direccion|enlace|dominio|destino)\b",

            "COMPRUEBA EL ENLACE",
            9
        ),

        (
            r"\b(?:no|nunca)\b"
            r".{0,35}"
            r"\b(?:abr\w*|puls\w*|sig\w*)\b"
            r".{0,65}"
            r"\b(?:enlace|link)\b",

            "NO ABRAS EL ENLACE",
            9
        ),
    ],
}


# =====================================================
# TÍTULOS DE LAS ANIMACIONES
# =====================================================

TITULOS = {

    "llamada_claves": "LLAMADA Y CONTRASEÑA",

    "llamadas": "LLAMADA SOSPECHOSA",

    "sms": "MENSAJE SMS",

    "qr": "CÓDIGO QR",

    "copias": "COPIA DE SEGURIDAD",

    "chats": "CHAT Y MENSAJERÍA",

    "tiendas": "COMPRA ONLINE",

    "correo": "CORREO ELECTRÓNICO",

    "claves": "CONTRASEÑAS",

    "wifi": "CONEXIÓN WIFI",

    "enlaces": "ENLACE SOSPECHOSO",
}


# =====================================================
# CALCULAR TIEMPOS APROXIMADOS
# =====================================================

def partes_temporizadas(guion, duracion):

    narracion, cierre = narracion_sin_cierre(
        guion
    )

    frases = [
        x.strip()

        for x in re.split(
            r"(?<=[.!?;])\s+",
            narracion
        )

        if x.strip()
    ]

    if not frases:
        return [], bool(cierre)

    palabras_cuerpo = sum(
        len(f.split())
        for f in frases
    )

    palabras_cierre = len(
        cierre.split()
    )

    fraccion = (
        palabras_cuerpo
        / max(
            1,
            palabras_cuerpo + palabras_cierre
        )
    )

    fin_narracion = (
        duracion * fraccion
    )

    pesos = [
        max(
            1,
            len(f.split())
        )
        for f in frases
    ]

    suma = sum(
        pesos
    )

    acumulado = 0

    salida = []

    for frase, peso in zip(
        frases,
        pesos
    ):

        inicio = (
            fin_narracion
            * acumulado
            / suma
        )

        acumulado += peso

        final = (
            fin_narracion
            * acumulado
            / suma
        )

        salida.append(
            (
                inicio,
                final,
                frase
            )
        )

    return salida, bool(cierre)


# =====================================================
# AB-34.2 — PLANIFICAR ESCENAS
# =====================================================

def planificar(guion, tema, duracion):

    categoria = categoria_tematica(
        tema
    )

    frases, cierre_excluido = (
        partes_temporizadas(
            guion,
            duracion
        )
    )

    candidatos = []

    reglas = REGLAS.get(
        categoria,
        []
    )

    # ======================================
    # ANALIZAR CADA FRASE
    # ======================================

    for indice, (
        inicio,
        final,
        frase
    ) in enumerate(frases):

        texto = normalizar(
            frase
        )

        # Nunca incluir autopromoción.

        if tiene(
            texto,
            r"\b(?:suscribete|alerta binaria|"
            r"sigue nuestro canal)\b"
        ):
            continue

        # ==================================
        # BUSCAR UN MENSAJE COMPATIBLE
        # ==================================

        for patron, mensaje, puntos in reglas:

            if tiene(
                texto,
                patron
            ):

                instante = max(
                    2.65,
                    inicio + max(
                        0.2,
                        (final - inicio) * 0.16
                    )
                )

                dur_escena = min(
                    2.85,
                    duracion - instante - 0.35
                )

                if dur_escena < 1.8:
                    break

                candidatos.append({

                    "inicio": round(
                        instante,
                        3
                    ),

                    "duracion": round(
                        dur_escena,
                        3
                    ),

                    "concepto": categoria,

                    "titulo": TITULOS[categoria],

                    "mensaje": mensaje,

                    "fragmento": frase,

                    "indice": indice,

                    "confianza": puntos,

                    "coincidencia": "frase_narrada",

                    "tipo": "animacion",

                })

                break

    # ======================================
    # PRIORIZAR COINCIDENCIAS
    # ======================================

    candidatos.sort(
        key=lambda x: (
            -x["confianza"],
            x["inicio"]
        )
    )

    elegidos = []

    mensajes = set()

    # ======================================
    # EVITAR MENSAJES DUPLICADOS
    # ======================================

    for candidato in candidatos:

        if candidato["mensaje"] in mensajes:
            continue

        # Separar las escenas en el tiempo.

        if any(
            abs(
                candidato["inicio"]
                - otra["inicio"]
            ) < 3.35

            for otra in elegidos
        ):
            continue

        elegidos.append(
            candidato
        )

        mensajes.add(
            candidato["mensaje"]
        )

        if len(elegidos) == MAX_ESCENAS:
            break

    elegidos.sort(
        key=lambda x: x["inicio"]
    )

    # ======================================
    # EVITAR SUPERPOSICIONES
    # ======================================

    for i in range(
        len(elegidos) - 1
    ):

        actual = elegidos[i]

        siguiente = elegidos[i + 1]

        actual["duracion"] = round(
            min(
                actual["duracion"],

                siguiente["inicio"]
                - actual["inicio"]
                - 0.25
            ),
            3
        )

    elegidos = [
        x
        for x in elegidos
        if x["duracion"] >= 1.8
    ]

    return (
        elegidos,
        categoria,
        cierre_excluido
    )


# =====================================================
# TIPOGRAFÍA
# =====================================================

def fuente(tamano):

    rutas = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",

        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    )

    for ruta in rutas:

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# =====================================================
# AJUSTAR TEXTO
# =====================================================

def lineas_ajustadas(
    dibujo,
    texto,
    letra,
    limite
):

    palabras = texto.split()

    lineas = []

    linea = ""

    for palabra in palabras:

        prueba = (
            linea + " " + palabra
        ).strip()

        if (
            linea
            and dibujo.textbbox(
                (0, 0),
                prueba,
                font=letra
            )[2] > limite
        ):

            lineas.append(
                linea
            )

            linea = palabra

        else:

            linea = prueba

    if linea:
        lineas.append(linea)

    return lineas


# =====================================================
# AB-34.2 — DIBUJAR TARJETA ANIMADA
# =====================================================

def dibujar_tarjeta(
    escena,
    progreso
):

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO),
        (9, 27, 46)
    )

    d = ImageDraw.Draw(
        imagen
    )

    # ======================================
    # FONDO
    # ======================================

    d.rounded_rectangle(
        (
            4,
            5,
            ANCHO - 5,
            ALTO - 6
        ),

        radius=19,

        fill=(12, 42, 61),

        outline=(67, 210, 218),

        width=2
    )

    # ======================================
    # BARRA DE PROGRESO
    # ======================================

    x_fin = int(
        20
        + (ANCHO - 40)
        * max(
            0,
            min(1, progreso)
        )
    )

    d.rounded_rectangle(
        (
            20,
            ALTO - 17,
            ANCHO - 20,
            ALTO - 12
        ),

        radius=2,

        fill=(37, 78, 95)
    )

    if x_fin > 20:

        d.rounded_rectangle(
            (
                20,
                ALTO - 17,
                x_fin,
                ALTO - 12
            ),

            radius=2,

            fill=(240, 190, 89)
        )

    # ======================================
    # ICONO DE ADVERTENCIA
    # ======================================

    d.rounded_rectangle(
        (
            20,
            40,
            85,
            106
        ),

        radius=13,

        fill=(24, 79, 98),

        outline=(102, 220, 223),

        width=2
    )

    d.ellipse(
        (
            38,
            55,
            66,
            83
        ),

        outline=(255, 211, 120),

        width=3
    )

    d.line(
        (
            52,
            60,
            52,
            70
        ),

        fill=(255, 222, 143),

        width=3
    )

    d.ellipse(
        (
            50,
            75,
            54,
            79
        ),

        fill=(255, 222, 143)
    )

    # ======================================
    # TÍTULO TEMÁTICO
    # ======================================

    titulo = escena["titulo"]

    letra_titulo = fuente(16)

    while (
        titulo
        and d.textbbox(
            (0, 0),
            titulo,
            font=letra_titulo
        )[2] > 351
    ):

        titulo = titulo[:-1]

    d.text(
        (103, 32),

        titulo,

        font=letra_titulo,

        fill=(143, 226, 233)
    )

    # ======================================
    # MENSAJE PRINCIPAL
    # ======================================

    mensaje = escena["mensaje"]

    tamano = 23

    while tamano >= 16:

        letra_mensaje = fuente(
            tamano
        )

        lineas = lineas_ajustadas(
            d,
            mensaje,
            letra_mensaje,
            345
        )

        if len(lineas) <= 2:
            break

        tamano -= 1

    alt = (
        30
        if len(lineas) == 1
        else 26
    )

    inicio_y = (
        67
        if len(lineas) == 1
        else 60
    )

    for indice, linea in enumerate(
        lineas[:2]
    ):

        d.text(
            (
                103,
                inicio_y + indice * alt
            ),

            linea,

            font=letra_mensaje,

            fill=(255, 255, 255)
        )

    return imagen


# =====================================================
# EJECUTAR COMANDOS
# =====================================================

def ejecutar(
    comando,
    limite=180
):

    resultado = subprocess.run(
        comando,

        capture_output=True,

        text=True,

        timeout=limite,

        check=False
    )

    if resultado.returncode:

        raise RuntimeError(
            (
                resultado.stderr
                or "Error FFmpeg"
            )[-1100:]
        )

    return resultado.stdout


# =====================================================
# INSPECCIONAR VÍDEO
# =====================================================

def inspeccionar(ruta):

    datos = json.loads(
        ejecutar(
            [
                "ffprobe",

                "-v",
                "error",

                "-show_entries",
                "format=duration:stream=codec_type,width,height",

                "-of",
                "json",

                str(ruta)
            ],
            30
        )
    )

    flujos = datos.get(
        "streams",
        []
    )

    video = next(
        (
            x
            for x in flujos
            if x.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            x
            for x in flujos
            if x.get("codec_type") == "audio"
        ),
        None
    )

    if (
        not video
        or video.get("width") != 540
        or video.get("height") != 960
    ):

        raise ValueError(
            "Se esperaba un vídeo vertical 540x960"
        )

    if not audio:

        raise ValueError(
            "No se ha detectado audio en el Short"
        )

    return float(
        datos["format"]["duration"]
    )


# =====================================================
# GENERAR ANIMACIÓN LOCAL
# =====================================================

def render_tarjeta(
    escena,
    destino
):

    proceso = subprocess.Popen(
        [
            "ffmpeg",

            "-nostdin",
            "-y",

            "-loglevel",
            "error",

            "-f",
            "rawvideo",

            "-pix_fmt",
            "rgb24",

            "-s",
            f"{ANCHO}x{ALTO}",

            "-r",
            str(FPS_TARJETA),

            "-i",
            "-",

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "23",

            "-pix_fmt",
            "yuv420p",

            str(destino)
        ],

        stdin=subprocess.PIPE,

        stderr=subprocess.PIPE
    )

    try:

        total = max(
            1,
            math.ceil(
                escena["duracion"]
                * FPS_TARJETA
            )
        )

        for i in range(total):

            imagen = dibujar_tarjeta(
                escena,
                i / max(1, total - 1)
            )

            proceso.stdin.write(
                imagen.tobytes()
            )

        proceso.stdin.close()

        err = proceso.stderr.read().decode(
            "utf-8",
            "replace"
        )

        if proceso.wait(timeout=90):

            raise RuntimeError(
                "Fallo al renderizar tarjeta: "
                + err[-900:]
            )

    except Exception:

        if proceso.poll() is None:
            proceso.kill()

        proceso.wait()

        raise

    finally:

        if proceso.stderr:
            proceso.stderr.close()

    if (
        not destino.is_file()
        or destino.stat().st_size < 2000
    ):

        raise ValueError(
            "No se ha generado la animación"
        )


# =====================================================
# INSERTAR ANIMACIONES EN EL VÍDEO
# =====================================================

def combinar(
    entrada,
    escenas,
    destino,
    duracion
):

    comando = [
        "ffmpeg",

        "-nostdin",
        "-y",

        "-loglevel",
        "error",

        "-i",
        str(entrada)
    ]

    for escena in escenas:

        comando += [
            "-i",
            str(escena["archivo"])
        ]

    filtros = []

    previo = "[0:v]"

    for i, escena in enumerate(
        escenas,
        1
    ):

        inicio = escena["inicio"]

        final = (
            inicio
            + escena["duracion"]
        )

        filtros.append(
            f"[{i}:v]"
            f"setpts=PTS-STARTPTS+{inicio:.3f}/TB"
            f"[t{i}]"
        )

        filtros.append(
            f"{previo}[t{i}]"
            f"overlay=x={POS_X}:y={POS_Y}:"
            f"enable='between(t,{inicio:.3f},{final:.3f})':"
            "eof_action=pass:"
            "repeatlast=0"
            f"[v{i}]"
        )

        previo = (
            f"[v{i}]"
        )

    ejecutar(
        comando + [
            "-filter_complex",
            ";".join(filtros),

            "-map",
            previo,

            "-map",
            "0:a:0",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "22",

            "-pix_fmt",
            "yuv420p",

            "-c:a",
            "copy",

            "-t",
            f"{duracion:.3f}",

            "-movflags",
            "+faststart",

            str(destino)
        ],
        limite=420
    )

    duracion_final = inspeccionar(
        destino
    )

    if abs(
        duracion_final - duracion
    ) > 0.5:

        raise RuntimeError(
            "La duración varió "
            "al insertar las tarjetas"
        )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=["alerta_binaria"],
        required=True
    )

    args = parser.parse_args()

    # ======================================
    # PROTEGER OTROS CANALES
    # ======================================

    if os.getenv(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise RuntimeError(
            "Este archivo solo funciona "
            "para Alerta Binaria"
        )

    # ======================================
    # COMPROBAR ARCHIVOS
    # ======================================

    for ruta in (
        VIDEO,
        GUION,
        TEMA,
        DESCRIPCION
    ):

        if not ruta.is_file():

            raise FileNotFoundError(
                f"Falta el archivo "
                f"{ruta.relative_to(RAIZ)}"
            )

    # ======================================
    # LEER DATOS
    # ======================================

    duracion = inspeccionar(
        VIDEO
    )

    if not 8 <= duracion <= 180:

        raise ValueError(
            "Duración fuera de los "
            "límites esperados"
        )

    guion = GUION.read_text(
        encoding="utf-8"
    ).strip()

    tema = TEMA.read_text(
        encoding="utf-8"
    ).strip()

    if not guion or not tema:

        raise ValueError(
            "Faltan el tema o el guion"
        )

    # ======================================
    # PLANIFICAR VISUALES
    # ======================================

    (
        plan,
        categoria,
        cierre_excluido
    ) = planificar(
        guion,
        tema,
        duracion
    )

    # ======================================
    # INFORME
    # ======================================

    informe = {

        "canal": "alerta_binaria",

        "fase": "AB-34.2",

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "duracion": round(
            duracion,
            3
        ),

        "tema": tema,

        "categoria": categoria,

        "escenas": [],

        "clips": 0,

        "fotos": 0,

        "animaciones": 0,

        "avisos": [],

        "subtitulos_y_minijuego": "conservados",

        "sincronizacion": "estimada_por_guion",

        "zona_recursos": "x30..510,y70..224",

        "cierre_promocional_excluido": (
            cierre_excluido
        ),

        "recursos_externos_nuevos": 0,

        "politica_visuales": (
            "solo_frases_con_coincidencia_explicita"
        ),
    }

    if not cierre_excluido:

        informe["avisos"].append(
            "No se reconoció el cierre promocional; "
            "revisar guion"
        )

    # ======================================
    # SI NO HAY COINCIDENCIAS
    # ======================================

    if not plan:

        informe["avisos"].append(
            "No hay frases suficientemente "
            "relacionadas con reglas visuales; "
            "se conserva el vídeo original "
            "sin escenas añadidas"
        )

    # ======================================
    # GENERAR TARJETAS
    # ======================================

    else:

        with tempfile.TemporaryDirectory(
            prefix="ab34_2_",
            dir=VIDEO.parent
        ) as carpeta:

            temp = Path(
                carpeta
            )

            escenas = []

            for i, escena in enumerate(
                plan
            ):

                archivo = (
                    temp
                    / f"tarjeta_{i}.mp4"
                )

                render_tarjeta(
                    escena,
                    archivo
                )

                escenas.append({
                    **escena,
                    "archivo": archivo
                })

                # ==================================
                # REGISTRAR ESCENA
                # ==================================

                informe["escenas"].append({

                    "inicio": escena["inicio"],

                    "duracion": escena["duracion"],

                    "tipo": "animacion",

                    "concepto": escena["concepto"],

                    "frase": escena["fragmento"],

                    "coincidencia": "frase_narrada",

                    "mensaje": escena["mensaje"],

                    "confianza": escena["confianza"],

                    "fuente": "generado_localmente",
                })

                informe["animaciones"] += 1

            # ======================================
            # COMBINAR CON EL SHORT
            # ======================================

            salida = (
                temp
                / "short_mas_tarjetas.mp4"
            )

            combinar(
                VIDEO,
                escenas,
                salida,
                duracion
            )

            # Sustituir solo si se ha
            # generado el vídeo correctamente.

            os.replace(
                salida,
                VIDEO
            )

    # ======================================
    # CONSERVAR CRÉDITOS ANTERIORES
    # ======================================

    # Este motor no descarga imágenes.
    # No modifica los créditos ni la
    # descripción que ya existían.

    if not CREDITOS.is_file():

        CREDITOS.write_text(
            "Sin imágenes externas añadidas "
            "en AB-34.2.\n",

            encoding="utf-8"
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    INFORME.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",

        encoding="utf-8"
    )

    # ======================================
    # MOSTRAR RESULTADOS
    # ======================================

    print(
        f"AB-34.2: {informe['animaciones']} "
        "tarjetas relacionadas con la narración; "
        f"tema={categoria}. "
        "Audio y minijuego conservados.",

        flush=True
    )


if __name__ == "__main__":
    main()
