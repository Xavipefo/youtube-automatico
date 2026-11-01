"""
ALERTA BINARIA — FASE AB-9
Selección inteligente de imágenes, clips y animaciones.

Compatible con las fases AB-4 y AB-8.

Se ejecuta después de generar_video.py
y antes de mejorar_short_alerta.py.

No publica vídeos.
No modifica la privacidad.
No afecta a Dato Nebular.
"""

import argparse
import html
import io
import json
import math
import os
import re
import subprocess
import tempfile
import unicodedata
import urllib.parse
import urllib.request

from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parent

VIDEO = ROOT / "videos/short.mp4"
GUION = ROOT / "guiones/guion.txt"
TEMA = ROOT / "guiones/tema_actual.txt"
DESCRIPCION = ROOT / "guiones/descripcion.txt"

CREDITOS = ROOT / "videos/creditos.txt"

INFORME = ROOT / "videos/informe_visuales_alerta.json"

ANCHO = 480
ALTO = 154

POS_X = 30
POS_Y = 70

AGENTE = os.getenv(
    "COMMONS_USER_AGENT",
    "AlertaBinaria/9.0 (educacion digital; Wikimedia Commons)"
)


# =====================================================
# CATEGORÍAS VISUALES
# =====================================================

# Cada categoría incluye:
# - Identificador.
# - Palabras reconocibles.
# - Consulta Wikimedia.
# - Palabras de comprobación del archivo.
# - Consulta Pexels.
# - Título del esquema.
# - Tres etapas explicativas.

TEMAS = [

    (
        "phishing",

        (
            "phishing",
            "correo falso",
            "correo fraudulento",
            "email sospechoso",
            "correo sospechoso"
        ),

        "email laptop computer",

        (
            "email",
            "laptop",
            "mail"
        ),

        "checking email laptop",

        "CORREO SOSPECHOSO",

        (
            "COMPRUEBA ORIGEN",
            "EVITA EL ENLACE",
            "ENTRA POR LA WEB OFICIAL"
        )
    ),

    (
        "sms",

        (
            "smishing",
            "sms",
            "mensaje falso",
            "mensaje de texto",
            "paqueteria",
            "mensaje fraudulento"
        ),

        "smartphone text message",

        (
            "phone",
            "message",
            "sms"
        ),

        "text message smartphone",

        "SMS SOSPECHOSO",

        (
            "LEE CON CALMA",
            "NO ABRAS ENLACES",
            "VERIFICA POR OTRO CANAL"
        )
    ),

    (
        "qr",

        (
            "codigo qr",
            "codigos qr",
            "quishing",
            "qr fraudulento"
        ),

        "qr code smartphone",

        (
            "qr code",
            "qrcode"
        ),

        "scanning qr code phone",

        "CÓDIGO QR",

        (
            "REVISA EL CÓDIGO",
            "COMPRUEBA LA URL",
            "EVITA DAR TUS DATOS"
        )
    ),

    (
        "2fa",

        (
            "2fa",
            "mfa",
            "dos factores",
            "doble factor",
            "codigo de verificacion",
            "codigos de verificacion",
            "autenticacion"
        ),

        "smartphone authenticator",

        (
            "smartphone",
            "authentication",
            "phone"
        ),

        "two factor authentication phone",

        "DOBLE FACTOR",

        (
            "ACTIVA EL MÉTODO",
            "PROTEGE EL CÓDIGO",
            "VERIFICA EL ACCESO"
        )
    ),

    (
        "password",

        (
            "contrasena",
            "contrasenas",
            "password",
            "gestor de contrasenas",
            "clave de acceso",
            "claves de acceso"
        ),

        "computer keyboard login",

        (
            "keyboard",
            "computer",
            "login"
        ),

        "typing password computer",

        "CONTRASEÑAS",

        (
            "UTILIZA UNA CLAVE ÚNICA",
            "USA UN GESTOR",
            "ACTIVA DOBLE FACTOR"
        )
    ),

    (
        "wifi",

        (
            "wifi",
            "wi fi",
            "router",
            "red publica",
            "red inalambrica"
        ),

        "wifi wireless router",

        (
            "wifi",
            "router",
            "wireless"
        ),

        "wifi router laptop",

        "REDES WIFI",

        (
            "VERIFICA LA RED",
            "REVISA EL ROUTER",
            "PROTEGE LA CONEXIÓN"
        )
    ),

    (
        "ransomware",

        (
            "ransomware",
            "secuestro de archivos",
            "cifrado malicioso"
        ),

        "computer hard drive",

        (
            "computer",
            "hard drive",
            "laptop"
        ),

        "computer data backup",

        "RANSOMWARE",

        (
            "DETECTA EL INCIDENTE",
            "AISLA EL EQUIPO",
            "USA COPIAS SEGURAS"
        )
    ),

    (
        "malware",

        (
            "malware",
            "troyano",
            "virus informatico",
            "software malicioso",
            "spyware"
        ),

        "computer laptop security",

        (
            "laptop",
            "computer",
            "security"
        ),

        "laptop cybersecurity",

        "MALWARE",

        (
            "DESCARGA CON CUIDADO",
            "MANTÉN ACTUALIZADO",
            "REVISA EL DISPOSITIVO"
        )
    ),

    (
        "fraud",

        (
            "estafa",
            "estafas",
            "fraude",
            "suplantacion",
            "ingenieria social",
            "falso banco",
            "vishing",
            "llamada sospechosa"
        ),

        "smartphone phone call",

        (
            "phone",
            "smartphone",
            "call"
        ),

        "phone call smartphone",

        "POSIBLE ESTAFA",

        (
            "DETECTA LA PRESIÓN",
            "VERIFICA LA IDENTIDAD",
            "USA CANALES OFICIALES"
        )
    ),

    (
        "backup",

        (
            "backup",
            "copia de seguridad",
            "copias de seguridad",
            "respaldo de datos"
        ),

        "external hard drive",

        (
            "hard drive",
            "storage",
            "disk"
        ),

        "external hard drive laptop",

        "COPIA DE SEGURIDAD",

        (
            "GUARDA UNA COPIA",
            "PROTEGE EL RESPALDO",
            "PRUEBA RECUPERARLA"
        )
    ),

    (
        "privacy",

        (
            "privacidad",
            "datos personales",
            "permisos",
            "rastreadores",
            "ubicacion",
            "datos privados"
        ),

        "smartphone settings",

        (
            "smartphone",
            "settings",
            "mobile phone"
        ),

        "mobile phone settings",

        "PRIVACIDAD DIGITAL",

        (
            "REVISA LOS PERMISOS",
            "LIMITA EL ACCESO",
            "COMPRUEBA AJUSTES"
        )
    ),

    (
        "updates",

        (
            "actualizacion",
            "actualizaciones",
            "actualizar",
            "parche de seguridad",
            "vulnerabilidad"
        ),

        "computer laptop update",

        (
            "computer",
            "laptop"
        ),

        "software update laptop",

        "ACTUALIZACIONES",

        (
            "BUSCA ACTUALIZACIONES",
            "INSTALA LOS PARCHES",
            "REINICIA SI ES NECESARIO"
        )
    ),

    (
        "calls",

        (
            "videollamada",
            "videoconferencia",
            "reunion virtual",
            "zoom",
            "teams"
        ),

        "video conferencing laptop",

        (
            "conference",
            "laptop",
            "webcam"
        ),

        "video conference laptop",

        "VIDEOLLAMADAS",

        (
            "VERIFICA EL ENLACE",
            "CONTROLA LA CÁMARA",
            "REVISA LOS PERMISOS"
        )
    ),

    (
        "mobile",

        (
            "movil",
            "telefono movil",
            "smartphone",
            "aplicacion",
            "aplicaciones",
            "app"
        ),

        "smartphone mobile phone",

        (
            "smartphone",
            "mobile phone"
        ),

        "using smartphone",

        "SEGURIDAD MÓVIL",

        (
            "REVISA LA APLICACIÓN",
            "ACTUALIZA EL MÓVIL",
            "CUIDA TUS DATOS"
        )
    )
]


# Categoría de respaldo.
# Nunca se buscan imágenes externas usando
# esta categoría genérica.

GENERAL = (
    "general",
    (),
    "",
    (),
    "",
    "SEGURIDAD DIGITAL",

    (
        "IDENTIFICA LA SEÑAL",
        "VERIFICA LA FUENTE",
        "ACTÚA CON CALMA"
    )
)


# =====================================================
# NORMALIZAR TEXTO
# =====================================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        texto
    ).strip()


def contiene(texto, palabra):

    return (
        " " + normalizar(palabra) + " "
        in " " + normalizar(texto) + " "
    )


# =====================================================
# IDENTIFICAR TEMA
# =====================================================

def encontrar_tema(texto):

    opciones = [

        (
            len(expresion),
            -indice,
            tema
        )

        for indice, tema in enumerate(TEMAS)

        for expresion in tema[1]

        if contiene(texto, expresion)
    ]

    if not opciones:
        return None

    return max(
        opciones
    )[2]


# =====================================================
# TIPOGRAFÍA
# =====================================================

def fuente(tamano):

    rutas = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
    )

    for ruta in rutas:

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# =====================================================
# EJECUTAR FFMPEG
# =====================================================

def ejecutar(comando, limite=180):

    resultado = subprocess.run(
        comando,

        capture_output=True,

        text=True,

        timeout=limite
    )

    if resultado.returncode:

        raise RuntimeError(
            (
                resultado.stderr
                or "Fallo de FFmpeg"
            )[-650:]
        )

    return resultado.stdout


# =====================================================
# COMPROBAR EL MP4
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

    pistas = datos.get(
        "streams",
        []
    )

    if not any(
        pista.get("codec_type") == "audio"
        for pista in pistas
    ):

        raise ValueError(
            "El Short no contiene audio"
        )

    if not any(
        pista.get("codec_type") == "video"
        and pista.get("width") == 540
        and pista.get("height") == 960
        for pista in pistas
    ):

        raise ValueError(
            "El Short debe ser 540x960"
        )

    return float(
        datos["format"]["duration"]
    )


# =====================================================
# ESTIMAR TIEMPOS DE LAS FRASES
# =====================================================

def frases_tiempo(texto, duracion):

    frases = [
        frase.strip()

        for frase in re.split(
            r"(?<=[.!?;:])\s+",
            re.sub(
                r"\s+",
                " ",
                texto
            )
        )

        if frase.strip()
    ]

    if not frases:

        raise ValueError(
            "El guion está vacío"
        )

    pesos = [

        max(
            1,
            sum(
                1 + 0.08 * min(12, len(palabra))

                for palabra in frase.split()
            )
        )

        for frase in frases
    ]

    total = sum(
        pesos
    )

    acumulado = 0

    salida = []

    for frase, peso in zip(
        frases,
        pesos
    ):

        inicio = (
            duracion * acumulado / total
        )

        acumulado += peso

        final = (
            duracion * acumulado / total
        )

        salida.append(
            (
                inicio,
                final,
                frase
            )
        )

    return salida


# =====================================================
# PLANIFICAR ESCENAS INTELIGENTES
# =====================================================

def planificar(
    guion,
    texto_tema,
    duracion
):

    frases = frases_tiempo(
        guion,
        duracion
    )

    # Número de escenas según la duración.

    if duracion < 12:

        proporciones = (0.44,)

    elif duracion < 20:

        proporciones = (
            0.30,
            0.70
        )

    elif duracion < 29:

        proporciones = (
            0.25,
            0.53,
            0.80
        )

    else:

        proporciones = (
            0.20,
            0.43,
            0.66,
            0.85
        )

    # Buscar el tema general.
    # No se inventa una categoría externa
    # cuando no hay coincidencia.

    general = (
        encontrar_tema(guion)
        or encontrar_tema(texto_tema)
        or GENERAL
    )

    plan = []

    for indice, proporcion in enumerate(
        proporciones
    ):

        # Las escenas nuevas comienzan después
        # de la apertura visual de AB-4.

        instante = max(
            2.85,
            duracion * proporcion
        )

        if instante >= duracion - 1.1:
            continue

        # Elegir la frase narrada más cercana.

        _, _, frase = min(
            frases,

            key=lambda item: abs(
                (item[0] + item[1]) / 2
                - instante
            )
        )

        concreto = encontrar_tema(
            frase
        )

        elegido = (
            concreto
            or general
        )

        # Separar escenas para evitar
        # superposiciones innecesarias.

        siguiente = (
            duracion * proporciones[indice + 1]

            if indice + 1 < len(proporciones)

            else duracion - 0.35
        )

        longitud = min(
            3.6,
            siguiente - instante - 0.35,
            duracion - instante - 0.35
        )

        if longitud < 1.8:
            continue

        # Los recursos externos necesitan
        # una coincidencia explícita
        # con el fragmento narrado.

        modo = "animacion"

        if (
            concreto is not None
            and indice % 3 == 1
        ):

            modo = "clip"

        elif (
            concreto is not None
            and indice % 3 == 2
        ):

            modo = "foto"

        plan.append({
            "inicio": round(
                instante,
                3
            ),

            "duracion": round(
                longitud,
                3
            ),

            "tema": elegido,

            "fragmento": frase[:220],

            "modo": modo,

            "coincidencia": (
                "frase"
                if concreto
                else "guion_general"
            ),

            "indice": indice
        })

    return plan


# =====================================================
# AJUSTAR TEXTO A LAS TARJETAS
# =====================================================

def envolver(
    dibujo,
    texto,
    letra,
    ancho,
    max_filas=2
):

    filas = []

    actual = ""

    for palabra in texto.split():

        prueba = (
            actual + " " + palabra
        ).strip()

        if (
            actual
            and dibujo.textbbox(
                (0, 0),
                prueba,
                font=letra
            )[2] > ancho
        ):

            filas.append(
                actual
            )

            actual = palabra

        else:

            actual = prueba

    if actual:

        filas.append(
            actual
        )

    if len(filas) > max_filas:

        filas = filas[:max_filas]

        final = filas[-1]

        while (
            final
            and dibujo.textbbox(
                (0, 0),
                final + "…",
                font=letra
            )[2] > ancho
        ):

            final = (
                final.rsplit(" ", 1)[0]

                if " " in final

                else final[:-1]
            )

        filas[-1] = (
            final.rstrip(" .")
            + "…"
        )

    return filas


# =====================================================
# DIBUJAR ESCENAS EDUCATIVAS
# =====================================================

def dibujar_escena(
    segmento,
    progreso
):

    tema = segmento["tema"]

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO),
        "#081b32"
    )

    dibujo = ImageDraw.Draw(
        imagen
    )

    dibujo.rounded_rectangle(
        (
            4,
            4,
            ANCHO - 5,
            ALTO - 5
        ),

        radius=17,

        fill="#103047",

        outline="#53CAD5",

        width=2
    )

    dibujo.text(
        (
            ANCHO // 2,
            23
        ),

        tema[5],

        font=fuente(18),

        fill="white",

        anchor="mm"
    )

    pasos = tema[6]

    activo = min(
        2,

        int(
            min(
                0.999,
                max(0, progreso)
            ) * 3
        )
    )

    # Cambiar el paso destacado cuando
    # se repite un tema en otra escena.

    activo = (
        activo + segmento["indice"]
    ) % 3

    for i, paso in enumerate(pasos):

        x0 = 18 + i * 156

        dibujo.rounded_rectangle(
            (
                x0,
                44,
                x0 + 142,
                116
            ),

            radius=10,

            fill=(
                "#1c5261"
                if i == activo
                else "#17364C"
            ),

            outline=(
                "#FFD082"
                if i == activo
                else "#5596A8"
            ),

            width=(
                3
                if i == activo
                else 1
            )
        )

        lineas = envolver(
            dibujo,
            paso,
            fuente(12),
            130,
            3
        )

        for j, linea in enumerate(
            lineas
        ):

            dibujo.text(
                (
                    x0 + 71,
                    69 + j * 14
                ),

                linea,

                font=fuente(12),

                fill="white",

                anchor="mm"
            )

    dibujo.text(
        (
            ANCHO // 2,
            135
        ),

        "ILUSTRACIÓN EDUCATIVA",

        font=fuente(11),

        fill="#B1DDE6",

        anchor="mm"
    )

    return imagen


# =====================================================
# GENERAR ANIMACIÓN
# =====================================================

def animacion(segmento, salida):

    fps = 12

    comando = [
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
        str(fps),

        "-i",
        "-",

        "-an",

        "-c:v",
        "libx264",

        "-preset",
        "veryfast",

        "-crf",
        "24",

        "-pix_fmt",
        "yuv420p",

        str(salida)
    ]

    proceso = subprocess.Popen(
        comando,

        stdin=subprocess.PIPE,

        stderr=subprocess.PIPE
    )

    try:

        total = math.ceil(
            segmento["duracion"] * fps
        )

        for n in range(total):

            imagen = dibujar_escena(
                segmento,

                n / max(
                    1,
                    total - 1
                )
            )

            proceso.stdin.write(
                imagen.tobytes()
            )

        proceso.stdin.close()

        error = proceso.stderr.read().decode(
            "utf-8",
            "replace"
        )

        if proceso.wait(timeout=60):

            raise RuntimeError(
                "FFmpeg animaciones: "
                + error[-450:]
            )

    except Exception:

        if proceso.poll() is None:
            proceso.kill()

        proceso.wait()

        raise

    finally:

        proceso.stderr.close()

    if (
        not salida.is_file()
        or salida.stat().st_size < 2000
    ):

        raise ValueError(
            "No se generó la animación"
        )


# =====================================================
# LICENCIAS PERMITIDAS
# =====================================================

def licencia_tipo(texto):

    clave = normalizar(
        texto
    ).replace(
        " ",
        ""
    )

    if (
        clave.startswith("cc0")

        or clave in {
            "publicdomain",
            "pd",
            "pdold",
            "pdus",
            "pdusgov",
            "pdusgovnasa",
            "pdnasa",
            "pdself",
            "pdart",
            "pdukgov"
        }
    ):

        return "publico"

    if (
        clave.startswith("ccby")

        and not any(
            s in clave
            for s in (
                "nc",
                "nd",
                "sa"
            )
        )
    ):

        return "atribucion"

    return None


# =====================================================
# LIMPIAR METADATOS
# =====================================================

def limpiar_html(texto):

    return re.sub(
        r"\s+",
        " ",

        html.unescape(
            re.sub(
                r"<[^>]+>",
                " ",
                texto or ""
            )
        )
    ).strip()


# =====================================================
# CONSULTAR APIs
# =====================================================

def leer_json_web(
    url,
    headers=None
):

    cabeceras = {
        "User-Agent": AGENTE,
        "Accept": "application/json"
    }

    cabeceras.update(
        headers or {}
    )

    peticion = urllib.request.Request(
        url,
        headers=cabeceras
    )

    with urllib.request.urlopen(
        peticion,
        timeout=11
    ) as respuesta:

        return json.loads(
            respuesta.read(
                1_500_000
            )
        )


# =====================================================
# BUSCAR WIKIMEDIA COMMONS
# =====================================================

def buscar_commons(
    tema,
    tipo,
    usadas
):

    parametros = urllib.parse.urlencode({
        "action": "query",

        "generator": "search",

        "gsrnamespace": 6,

        "gsrsearch": (
            (
                "filetype:video "
                if tipo == "clip"
                else "filetype:bitmap "
            )
            + tema[2]
        ),

        "gsrlimit": 20,

        "prop": "imageinfo",

        "iiprop": "url|mime|size|extmetadata",

        "iiurlwidth": 900,

        "format": "json",

        "formatversion": 2
    })

    datos = leer_json_web(
        "https://commons.wikimedia.org/w/api.php?"
        + parametros
    )

    for pagina in datos.get(
        "query",
        {}
    ).get(
        "pages",
        []
    ):

        info = next(
            iter(
                pagina.get(
                    "imageinfo",
                    []
                )
            ),
            None
        )

        if not info:
            continue

        mime = info.get(
            "mime"
        )

        if (
            tipo == "foto"
            and mime not in (
                "image/png",
                "image/jpeg"
            )
        ):

            continue

        if (
            tipo == "clip"
            and mime not in (
                "video/webm",
                "video/ogg",
                "video/mp4"
            )
        ):

            continue

        titulo = pagina.get(
            "title",
            ""
        )

        nombre = normalizar(
            titulo
        )

        prohibidas = (
            "logo",
            "icon",
            "flag",
            "poster",
            "screenshot",
            "cartoon",
            "advertisement"
        )

        if any(
            contiene(nombre, palabra)
            for palabra in prohibidas
        ):

            continue

        # Comprobar relación del nombre
        # de archivo con la categoría.

        if not any(
            contiene(nombre, pista)
            for pista in tema[3]
        ):

            continue

        metadatos = info.get(
            "extmetadata",
            {}
        )

        def campo(llave):

            return limpiar_html(
                metadatos.get(
                    llave,
                    {}
                ).get(
                    "value",
                    ""
                )
            )

        licencia = campo(
            "LicenseShortName"
        )

        clase = licencia_tipo(
            licencia
        )

        autor = campo(
            "Artist"
        )

        licencia_url = campo(
            "LicenseUrl"
        )

        fuente_url = info.get(
            "descriptionurl",
            ""
        )

        if tipo == "clip":

            archivo_url = info.get(
                "url"
            )

        else:

            archivo_url = (
                info.get("thumburl")
                or info.get("url")
            )

        archivo_url = (
            archivo_url or ""
        )

        if not clase:
            continue

        if not fuente_url.startswith(
            "https://commons.wikimedia.org/"
        ):
            continue

        if not archivo_url.startswith(
            "https://upload.wikimedia.org/"
        ):
            continue

        if fuente_url in usadas:
            continue

        if (
            clase == "atribucion"
            and (
                not autor
                or not licencia_url.startswith(
                    "https://"
                )
            )
        ):

            continue

        if (
            tipo == "clip"
            and int(
                info.get("size")
                or 99_999_999
            ) > 18_000_000
        ):

            continue

        return {
            "origen": "commons",

            "titulo": titulo,

            "autor": (
                autor
                or "Wikimedia Commons"
            ),

            "licencia": licencia,

            "licencia_url": licencia_url,

            "fuente": fuente_url,

            "url_archivo": archivo_url,

            "hosts": {
                "upload.wikimedia.org"
            }
        }

    return None


# =====================================================
# BUSCAR CLIPS EN PEXELS
# =====================================================

def buscar_pexels(
    tema,
    usadas
):

    clave = os.getenv(
        "PEXELS_API_KEY",
        ""
    ).strip()

    if not clave:
        return None

    url = (
        "https://api.pexels.com/v1/videos/search?"
        + urllib.parse.urlencode({
            "query": tema[4],
            "per_page": 8
        })
    )

    datos = leer_json_web(
        url,

        {
            "Authorization": clave
        }
    )

    for video in datos.get(
        "videos",
        []
    ):

        duracion = float(
            video.get(
                "duration"
            ) or 0
        )

        if not 4 <= duracion <= 180:
            continue

        fuente = video.get(
            "url",
            ""
        )

        if not fuente.startswith(
            "https://www.pexels.com/video/"
        ):
            continue

        if fuente in usadas:
            continue

        formatos = [

            archivo

            for archivo in video.get(
                "video_files",
                []
            )

            if (
                archivo.get("file_type") == "video/mp4"

                and 360 <= int(
                    archivo.get("height")
                    or 0
                ) <= 1080

                and str(
                    archivo.get("link", "")
                ).startswith(
                    "https://videos.pexels.com/"
                )
            )
        ]

        if not formatos:
            continue

        elegido = min(
            formatos,

            key=lambda archivo: abs(
                int(
                    archivo.get("height")
                    or 0
                ) - 720
            )
        )

        return {
            "origen": "pexels",

            "titulo": tema[5],

            "autor": (
                video.get("user")
                or {}
            ).get(
                "name"
            ) or "Pexels",

            "licencia": "Pexels License",

            "licencia_url": (
                "https://www.pexels.com/license/"
            ),

            "fuente": fuente,

            "url_archivo": elegido["link"],

            "hosts": {
                "videos.pexels.com"
            }
        }

    return None


# =====================================================
# DESCARGAR ARCHIVOS
# =====================================================

def descargar(
    url,
    destino,
    hosts,
    limite=18_000_000
):

    parsed = urllib.parse.urlsplit(
        url
    )

    if (
        parsed.scheme != "https"
        or parsed.hostname not in hosts
    ):

        raise ValueError(
            "Dominio de descarga no autorizado"
        )

    peticion = urllib.request.Request(
        url,

        headers={
            "User-Agent": AGENTE
        }
    )

    with urllib.request.urlopen(
        peticion,
        timeout=25
    ) as respuesta:

        final = urllib.parse.urlsplit(
            respuesta.geturl()
        )

        if (
            final.scheme != "https"
            or final.hostname not in hosts
        ):

            raise ValueError(
                "Redirección no autorizada"
            )

        with destino.open(
            "wb"
        ) as archivo:

            total = 0

            while True:

                bloque = respuesta.read(
                    262144
                )

                if not bloque:
                    break

                total += len(
                    bloque
                )

                if total > limite:

                    raise ValueError(
                        "Recurso demasiado grande"
                    )

                archivo.write(
                    bloque
                )

    if total < 3000:

        raise ValueError(
            "Descarga incompleta"
        )


# =====================================================
# PREPARAR FOTOGRAFÍA
# =====================================================

def preparar_foto(
    asset,
    salida,
    carpeta,
    tiempo
):

    bruto = (
        carpeta / "descarga_foto.bin"
    )

    jpg = (
        carpeta / "foto_lista.jpg"
    )

    descargar(
        asset["url_archivo"],
        bruto,
        asset["hosts"],
        8_000_000
    )

    with Image.open(
        io.BytesIO(
            bruto.read_bytes()
        )
    ) as imagen:

        formato_original = imagen.format

        imagen = ImageOps.exif_transpose(
            imagen
        )

        if (
            formato_original not in (
                "PNG",
                "JPEG"
            )
            or min(imagen.size) < 260
            or imagen.width * imagen.height
            > 20_000_000
        ):

            raise ValueError(
                "Fotografía no válida"
            )

        foto = ImageOps.fit(
            imagen.convert("RGB"),

            (
                ANCHO,
                ALTO
            ),

            Image.Resampling.LANCZOS
        )

        foto.save(
            jpg,
            quality=88
        )

    ejecutar(
        [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-loglevel",
            "error",

            "-loop",
            "1",

            "-framerate",
            "24",

            "-i",
            str(jpg),

            "-t",
            str(tiempo),

            "-vf",
            (
                "zoompan="
                "z='min(zoom+0.0008,1.08)':"
                f"d=1:s={ANCHO}x{ALTO}:fps=24,"
                "format=yuv420p"
            ),

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "24",

            str(salida)
        ],

        120
    )


# =====================================================
# PREPARAR CLIP
# =====================================================

def preparar_clip(
    asset,
    salida,
    carpeta,
    tiempo
):

    bruto = (
        carpeta / "descarga_clip.bin"
    )

    descargar(
        asset["url_archivo"],
        bruto,
        asset["hosts"]
    )

    datos = json.loads(
        ejecutar(
            [
                "ffprobe",
                "-v",
                "error",

                "-show_entries",
                "format=duration",

                "-of",
                "json",

                str(bruto)
            ],

            25
        )
    )

    duracion = float(
        datos.get(
            "format",
            {}
        ).get(
            "duration"
        ) or 0
    )

    if duracion < tiempo + 0.1:

        raise ValueError(
            "El clip disponible es demasiado corto"
        )

    ejecutar(
        [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-loglevel",
            "error",

            "-i",
            str(bruto),

            "-t",
            str(tiempo),

            "-vf",
            (
                f"fps=24,"
                f"scale={ANCHO}:{ALTO}:"
                "force_original_aspect_ratio=increase,"
                f"crop={ANCHO}:{ALTO},"
                "setsar=1,"
                "format=yuv420p"
            ),

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "24",

            str(salida)
        ],

        140
    )


# =====================================================
# GENERAR LÍNEA DE CRÉDITO
# =====================================================

def linea_credito(asset):

    if asset["origen"] == "pexels":

        return (
            f"Pexels — {asset['autor']}: "
            f"{asset['fuente']}"
        )

    claves = (
        "titulo",
        "autor",
        "licencia",
        "licencia_url",
        "fuente"
    )

    return (
        "Wikimedia Commons: "
        + " — ".join(
            str(
                asset[clave]
            ).replace(
                " — ",
                " - "
            ).replace(
                "\n",
                " "
            )

            for clave in claves
        )
    )


# =====================================================
# CONSERVAR Y COMPLETAR CRÉDITOS
# =====================================================

def preparar_creditos(
    descripcion,
    creditos,
    assets
):

    previo = creditos.strip()

    cabecera_sin = previo.casefold().startswith(
        (
            "sin imágenes externas",
            "sin imagenes externas"
        )
    )

    existente = (
        ""
        if cabecera_sin
        else previo
    )

    nuevos = [
        linea_credito(asset)

        for asset in assets

        if asset
    ]

    nuevos = list(
        dict.fromkeys(nuevos)
    )

    # ======================================
    # COMPROBAR CRÉDITOS ANTERIORES
    # ======================================

    lineas_originales = []

    if existente:

        entradas = re.split(
            r"(?m)(?=^Archivo:\s*)",
            existente
        )

        for entrada in entradas:

            if (
                not entrada.strip()
                or not entrada.lstrip().startswith(
                    "Archivo:"
                )
            ):

                continue

            campos = dict(
                (
                    clave.strip().casefold(),
                    valor.strip()
                )

                for linea in entrada.splitlines()

                for clave, separador, valor in [
                    linea.partition(":")
                ]

                if separador
            )

            fuente = campos.get(
                "fuente",
                ""
            )

            licencia = campos.get(
                "licencia",
                ""
            )

            clase = licencia_tipo(
                licencia
            )

            if (
                not fuente.startswith(
                    "https://commons.wikimedia.org/"
                )
                or not clase
            ):

                raise ValueError(
                    "Crédito original sin fuente "
                    "o licencia permitida"
                )

            if (
                clase == "atribucion"
                and (
                    not campos.get("autor")
                    or not campos.get(
                        "licencia url",
                        ""
                    ).startswith("https://")
                )
            ):

                raise ValueError(
                    "Crédito CC BY original incompleto"
                )

            if fuente not in descripcion:

                lineas_originales.append(
                    f"{campos.get('archivo', 'Imagen')}"
                    f" | Autor: "
                    f"{campos.get('autor') or 'Wikimedia Commons'}"
                    f" | Licencia: {licencia}"
                    f" | {campos.get('licencia url', '')}"
                    f" | Fuente: {fuente}"
                )

    # ======================================
    # EVITAR CRÉDITOS REPETIDOS
    # ======================================

    pendientes = [

        linea

        for linea in nuevos

        if linea.rsplit(
            " — ",
            1
        )[-1].split(": ")[-1] not in descripcion
    ]

    bloque = (
        lineas_originales
        + pendientes
    )

    nueva_descripcion = (
        descripcion.rstrip()

        + (
            "\n\nCréditos de imágenes y clips:\n"
            + "\n".join(bloque)

            if bloque

            else ""
        )
    )

    if len(nueva_descripcion) > 4800:

        raise ValueError(
            "Los créditos de los recursos "
            "no caben en la descripción"
        )

    # ======================================
    # CONSERVAR ARCHIVO ORIGINAL
    # ======================================

    if existente or nuevos:

        contenido_creditos = "\n".join(
            [existente] + nuevos
        ).strip()

    else:

        contenido_creditos = (
            "Sin imágenes externas."
        )

    return (
        nueva_descripcion.rstrip() + "\n",
        contenido_creditos.rstrip() + "\n"
    )


# =====================================================
# COMBINAR CON EL SHORT ORIGINAL
# =====================================================

def combinar(
    entrada,
    escenas,
    salida,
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
            str(
                escena["archivo"]
            )
        ]

    filtros = []

    anterior = "[0:v]"

    for n, escena in enumerate(
        escenas,
        1
    ):

        inicio = escena[
            "inicio"
        ]

        final = (
            inicio
            + escena["duracion"]
        )

        filtros.append(
            f"[{n}:v]"
            f"setpts=PTS-STARTPTS+{inicio:.3f}/TB"
            f"[r{n}]"
        )

        filtros.append(
            f"{anterior}[r{n}]"
            f"overlay=x={POS_X}:y={POS_Y}:"
            f"enable='between(t,{inicio:.3f},{final:.3f})':"
            "eof_action=pass:"
            "repeatlast=0"
            f"[v{n}]"
        )

        anterior = (
            f"[v{n}]"
        )

    ejecutar(
        comando + [
            "-filter_complex",
            ";".join(filtros),

            "-map",
            anterior,

            "-map",
            "0:a:0",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "23",

            "-pix_fmt",
            "yuv420p",

            "-c:a",
            "copy",

            "-t",
            f"{duracion:.3f}",

            "-movflags",
            "+faststart",

            str(salida)
        ],

        420
    )

    duracion_final = inspeccionar(
        salida
    )

    if abs(
        duracion_final - duracion
    ) > 0.5:

        raise RuntimeError(
            "La duración cambió "
            "al insertar escenas"
        )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",

        choices=(
            "alerta_binaria",
        ),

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
            "Este motor solo funciona "
            "para Alerta Binaria"
        )

    # ======================================
    # ARCHIVOS OBLIGATORIOS
    # ======================================

    for archivo in (
        VIDEO,
        GUION,
        DESCRIPCION
    ):

        if not archivo.is_file():

            raise FileNotFoundError(
                f"Falta {archivo.relative_to(ROOT)}"
            )

    duracion = inspeccionar(
        VIDEO
    )

    if not 8 <= duracion <= 180:

        raise ValueError(
            "Duración no admitida"
        )

    texto = GUION.read_text(
        encoding="utf-8"
    ).strip()

    descripcion_actual = DESCRIPCION.read_text(
        encoding="utf-8"
    ).strip()

    tema = (
        TEMA.read_text(
            encoding="utf-8"
        ).strip()

        if TEMA.is_file()

        else ""
    )

    creditos_anteriores = (
        CREDITOS.read_text(
            encoding="utf-8"
        )

        if CREDITOS.is_file()

        else ""
    )

    if not texto or not descripcion_actual:

        raise ValueError(
            "Guion o descripción vacíos"
        )

    # ======================================
    # PLANIFICAR ESCENAS
    # ======================================

    plan = planificar(
        texto,
        tema,
        duracion
    )

    reporte = {
        "canal": "alerta_binaria",

        "fase": "AB-9",

        "duracion": round(
            duracion,
            2
        ),

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "escenas": [],

        "clips": 0,

        "fotos": 0,

        "animaciones": 0,

        "avisos": [],

        "subtitulos_y_minijuego": "conservados",

        "sincronizacion": "estimada_por_guion",

        "zona_recursos": "x30..510,y70..224"
    }

    VIDEO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # PREPARAR RECURSOS
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="ab9_",
        dir=VIDEO.parent
    ) as temporal:

        carpeta = Path(
            temporal
        )

        escenas = []

        assets = []

        # No reutilizar fotografías que
        # aparezcan en los créditos iniciales.

        usadas = set(
            re.findall(
                (
                    r"https://"
                    r"(?:commons\.wikimedia\.org|"
                    r"www\.pexels\.com)/"
                    r"[^\s]+"
                ),

                creditos_anteriores
            )
        )

        for indice, segmento in enumerate(
            plan
        ):

            salida = (
                carpeta
                / f"escena_{indice}.mp4"
            )

            modo = segmento[
                "modo"
            ]

            recurso = None

            # ==================================
            # BUSCAR RECURSOS EXTERNOS
            # ==================================

            if modo in (
                "clip",
                "foto"
            ):

                try:

                    if modo == "clip":

                        recurso = (
                            buscar_pexels(
                                segmento["tema"],
                                usadas
                            )

                            or buscar_commons(
                                segmento["tema"],
                                "clip",
                                usadas
                            )
                        )

                    else:

                        recurso = buscar_commons(
                            segmento["tema"],
                            "foto",
                            usadas
                        )

                    if recurso:

                        if modo == "clip":

                            preparar_clip(
                                recurso,
                                salida,
                                carpeta,
                                segmento["duracion"]
                            )

                        else:

                            preparar_foto(
                                recurso,
                                salida,
                                carpeta,
                                segmento["duracion"]
                            )

                except (
                    OSError,
                    ValueError,
                    RuntimeError,
                    subprocess.TimeoutExpired
                ) as error:

                    reporte["avisos"].append(
                        "Recurso externo descartado: "
                        + str(error)[:110]
                    )

                    recurso = None

            # ==================================
            # ANIMACIÓN DE RESPALDO
            # ==================================

            if recurso is None:

                animacion(
                    segmento,
                    salida
                )

                modo = "animacion"

            else:

                usadas.add(
                    recurso["fuente"]
                )

            escenas.append({
                **segmento,

                "archivo": salida,

                "tipo_final": modo
            })

            assets.append(
                recurso
            )

            campo = {
                "clip": "clips",

                "foto": "fotos",

                "animacion": "animaciones"
            }[modo]

            reporte[campo] += 1

            # ==================================
            # REGISTRAR ESCENA REAL
            # ==================================

            reporte["escenas"].append({
                "inicio": segmento["inicio"],

                "duracion": segmento["duracion"],

                "tipo": modo,

                "concepto": segmento["tema"][0],

                "frase": segmento["fragmento"],

                "coincidencia": segmento[
                    "coincidencia"
                ],

                "fuente": (
                    recurso["fuente"]

                    if recurso

                    else "generado_localmente"
                )
            })

        # ======================================
        # CRÉDITOS DE TODOS LOS RECURSOS
        # ======================================

        (
            nueva_descripcion,
            nuevos_creditos
        ) = preparar_creditos(
            descripcion_actual,
            creditos_anteriores,
            assets
        )

        # ======================================
        # GENERAR MP4 FINAL
        # ======================================

        resultado = (
            carpeta
            / "short_con_visuales.mp4"
        )

        if escenas:

            combinar(
                VIDEO,
                escenas,
                resultado,
                duracion
            )

        else:

            reporte["avisos"].append(
                "No se añadieron escenas; "
                "se conserva el montaje original"
            )

        # ======================================
        # SUSTITUIR SOLO TRAS VALIDAR
        # ======================================

        if escenas:

            os.replace(
                resultado,
                VIDEO
            )

        DESCRIPCION.write_text(
            nueva_descripcion,
            encoding="utf-8"
        )

        CREDITOS.write_text(
            nuevos_creditos,
            encoding="utf-8"
        )

    # ======================================
    # GUARDAR INFORME DE RECURSOS
    # ======================================

    INFORME.write_text(
        json.dumps(
            reporte,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        f"AB-9: {reporte['clips']} clips, "
        f"{reporte['fotos']} fotografías, "
        f"{reporte['animaciones']} animaciones. "
        "Audio y minijuego intactos.",
        flush=True
    )


if __name__ == "__main__":
    main()
