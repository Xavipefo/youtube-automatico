# generar_video.py — FASE AB-15
# Dato Nebular: conserva su montaje original.
# Alerta Binaria: fondos visuales sin títulos superpuestos.
# Uso: CANAL=alerta_binaria python generar_video.py

import io
import json
import math
import os
import random
import re
import subprocess
import time
import html
import unicodedata
import urllib.parse
import urllib.request
import urllib.error
import wave
import sys

from array import array
from bisect import bisect_right
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from minijuego import Minijuego


# =====================================================
# CONFIGURACIÓN
# =====================================================

ANCHO = 540
ALTO = 960
FPS = 60
ALTO_IMAGEN = 480

MAX_IMAGENES = 12
MAX_RESULTADOS = 50

CANAL = os.environ.get(
    "CANAL", "dato_nebular"
).strip()

if CANAL not in ("dato_nebular", "alerta_binaria"):
    raise ValueError(f"Canal no válido: {CANAL}")

CAMBIO_IMAGEN = 3 if CANAL == "dato_nebular" else 4
TRANSICION_IMAGEN = 0.25

NOMBRE_CANAL = {
    "dato_nebular": "DATO NEBULAR",
    "alerta_binaria": "ALERTA BINARIA"
}[CANAL]

GUION = Path("guiones/guion.txt")
TEMA = Path("guiones/tema_actual.txt")
AUDIO = Path("audio/narracion.wav")

SALIDA = Path("videos/short.mp4")
CREDITOS = Path("videos/creditos.txt")

SALIDA.parent.mkdir(parents=True, exist_ok=True)

for archivo in (GUION, TEMA, AUDIO):
    if not archivo.is_file():
        raise FileNotFoundError(f"Falta el archivo: {archivo}")

texto = GUION.read_text(encoding="utf-8").strip()
tema = TEMA.read_text(encoding="utf-8").strip()

if not texto or not tema:
    raise ValueError("El guion o el tema están vacíos")

with wave.open(str(AUDIO), "rb") as wav:
    duracion = wav.getnframes() / wav.getframerate()

if duracion <= 0:
    raise ValueError("La narración está vacía")


# =====================================================
# UTILIDADES
# =====================================================

def normalizar(valor):
    valor = unicodedata.normalize("NFD", str(valor).lower())
    valor = "".join(
        c for c in valor
        if unicodedata.category(c) != "Mn"
    )
    return re.sub("[^a-z0-9]+", " ", valor).strip()


def contiene_frase(texto, frase):
    return (
        " " + normalizar(frase) + " "
        in " " + normalizar(texto) + " "
    )


def limpiar_html(valor):
    return html.unescape(
        re.sub("<[^>]+>", " ", valor or "")
    ).strip()


def categoria(claves, busquedas, evidencias):
    return {
        "claves": claves.split("|"),
        "busquedas": busquedas.split("|"),
        "evidencias": evidencias.split("|")
    }


# =====================================================
# CATEGORÍAS DE IMÁGENES
# =====================================================

CATEGORIAS = [
    categoria(
        "reunion virtual|reuniones virtuales|videollamada|videoconferencia|video llamada|video conferencia|zoom meeting|microsoft teams|google meet",
        "video conference webcam|video conferencing|video call computer",
        "video conference|videoconference|video conferencing|video call|videocall|videollamada|webcam meeting"
    ),

    categoria(
        "phishing|correo falso|correo fraudulento|correo sospechoso",
        "phishing email|phishing attack",
        "phishing|fraudulent email"
    ),

    categoria(
        "smishing|sms falso|sms fraudulento",
        "smishing|sms phishing",
        "smishing|sms phishing"
    ),

    categoria(
        "codigo qr|quishing|qr fraudulento",
        "QR code|QR code scanning",
        "qr code|qr-code|qrcode"
    ),

    categoria(
        "contrasena|contrasenas|password|gestor de claves",
        "password manager|password login",
        "password manager|password login|password authentication"
    ),

    categoria(
        "doble factor|dos factores|autenticacion|verificacion en dos pasos|2fa|mfa",
        "two factor authentication|authenticator app",
        "two factor authentication|two-factor authentication|authenticator app|multi-factor authentication"
    ),

    categoria(
        "wifi|wi fi|router|red inalambrica",
        "wifi router|wireless router",
        "wifi router|wireless router|wireless access point"
    ),

    categoria(
        "ransomware",
        "ransomware",
        "ransomware"
    ),

    categoria(
        "malware|virus informatico|software malicioso",
        "computer malware|malware",
        "malware|computer virus"
    ),

    categoria(
        "vpn|red privada virtual",
        "virtual private network",
        "virtual private network|vpn"
    ),

    categoria(
        "robo de identidad|suplantacion de identidad",
        "identity theft",
        "identity theft"
    ),

    categoria(
        "copia de seguridad|backup",
        "data backup|backup hard drive",
        "data backup|backup drive|backup storage"
    ),

    categoria(
        "telefono movil|smartphone|aplicacion movil",
        "smartphone mobile phone",
        "smartphone|mobile phone|cell phone"
    ),

    categoria(
        "agujero negro|agujeros negros",
        "black hole astronomy|black hole M87",
        "black hole|m87"
    ),

    categoria(
        "galaxia|galaxias|via lactea|andromeda",
        "spiral galaxy|Milky Way galaxy",
        "galaxy|milky way|andromeda"
    ),

    categoria(
        "luna|lunar",
        "moon lunar surface",
        "moon|lunar surface"
    ),

    categoria(
        "sol|superficie solar",
        "sun solar surface",
        "sun|solar surface|solar photosphere"
    ),

    categoria(
        "cerebro",
        "human brain anatomy",
        "human brain|brain anatomy"
    ),

    categoria(
        "corazon",
        "human heart anatomy",
        "human heart|heart anatomy"
    ),

    categoria(
        "pupila|iris|ojo humano",
        "human eye iris",
        "human eye|eye iris|eye pupil"
    ),

    categoria(
        "adn|dna",
        "DNA double helix",
        "dna|double helix"
    ),

    categoria(
        "pulpo|pulpos",
        "octopus underwater",
        "octopus"
    ),

    categoria(
        "escorpion|escorpiones|alacran",
        "scorpion arachnid",
        "scorpion"
    ),

    categoria(
        "volcan|volcanes|lava",
        "volcano lava",
        "volcano|volcanic lava"
    ),

    categoria(
        "terremoto|terremotos",
        "earthquake damage",
        "earthquake"
    ),

    categoria(
        "tornado|tornados",
        "tornado weather",
        "tornado"
    ),

    categoria(
        "aurora boreal|auroras polares",
        "aurora borealis",
        "aurora borealis|northern lights"
    ),

    categoria(
        "telescopio|telescopios",
        "astronomical telescope",
        "astronomical telescope|space telescope|telescope observatory"
    ),

    categoria(
        "robot industrial|robots industriales",
        "industrial robot arm",
        "industrial robot|robot arm"
    ),

    categoria(
        "microprocesador|microprocesadores",
        "microprocessor chip",
        "microprocessor|computer chip"
    )
]

BLOQUEOS = [
    "logo", "logotipo", "icon", "coat of arms",
    "heraldry", "football", "soccer", "flag",
    "bandera", "mascot", "escudo", "badge",
    "emblem", "advertisement", "poster",
    "book cover", "album cover", "meme", "cartoon"
]


# =====================================================
# DETECTAR CATEGORÍA
# =====================================================

def detectar_categoria(asunto):
    coincidencias = []

    for cat in CATEGORIAS:
        claves = [
            clave
            for clave in cat["claves"]
            if contiene_frase(asunto, clave)
        ]

        if claves:
            puntuacion = max(
                len(normalizar(clave))
                for clave in claves
            )
            coincidencias.append((puntuacion, cat))

    if not coincidencias:
        print(
            "AVISO: Tema sin categoría visual reconocida.",
            flush=True
        )
        return None

    coincidencias.sort(
        key=lambda x: x[0],
        reverse=True
    )

    cat = coincidencias[0][1]

    print(
        "Categoría detectada:",
        cat["busquedas"],
        flush=True
    )

    return cat


# =====================================================
# DESCARGAR URL
# =====================================================

def descargar_url(
    url,
    headers,
    timeout=25,
    max_bytes=8000000
):
    ultimo_error = None

    for intento in range(3):
        try:
            req = urllib.request.Request(
                url,
                headers=headers
            )

            with urllib.request.urlopen(
                req,
                timeout=timeout
            ) as respuesta:
                contenido = respuesta.read(max_bytes + 1)

            if len(contenido) > max_bytes:
                raise ValueError("Archivo demasiado grande")

            return contenido

        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError
        ) as error:
            ultimo_error = error

            if (
                isinstance(error, urllib.error.HTTPError)
                and error.code not in (429, 500, 502, 503, 504)
            ):
                raise

            if intento < 2:
                time.sleep(2 * (intento + 1))

    raise RuntimeError(
        f"Error de descarga: {ultimo_error}"
    )


# =====================================================
# VALIDAR LICENCIAS — AB-12
# =====================================================

def licencia_valida(metadata):
    licencia = limpiar_html(
        metadata.get(
            "LicenseShortName", {}
        ).get("value", "")
    )

    clave = normalizar(licencia).replace(" ", "")

    # Mantener comportamiento original de Dato Nebular.

    if CANAL != "alerta_binaria":
        permitida = (
            clave.startswith("cc0")
            or clave.startswith("ccby")
            or clave.startswith("publicdomain")
            or clave.startswith("pdold")
            or clave.startswith("pdus")
            or clave == "pd"
        )
        return licencia if permitida else None

    # Restricciones de Alerta Binaria.

    dominios_publicos = {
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

    if clave.startswith("cc0") or clave in dominios_publicos:
        return licencia

    versiones_by = {
        "ccby10": "1.0",
        "ccby20": "2.0",
        "ccby25": "2.5",
        "ccby30": "3.0",
        "ccby40": "4.0"
    }

    version = versiones_by.get(clave)

    if not version:
        return None

    autor = limpiar_html(
        metadata.get("Artist", {}).get("value", "")
    )

    licencia_url = limpiar_html(
        metadata.get("LicenseUrl", {}).get("value", "")
    )

    if not autor or not licencia_url:
        return None

    parsed = urllib.parse.urlsplit(licencia_url)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in {
            "creativecommons.org",
            "www.creativecommons.org"
        }
        or parsed.path.rstrip("/") != f"/licenses/by/{version}"
        or parsed.username
        or parsed.password
    ):
        return None

    return licencia


# =====================================================
# VALIDAR RELEVANCIA DE IMÁGENES
# =====================================================

def imagen_relevante(titulo, metadata, cat):
    nombre = urllib.parse.unquote(
        titulo.replace("File:", "").replace("Archivo:", "")
    ).replace("_", " ")

    descripcion = limpiar_html(
        metadata.get(
            "ImageDescription", {}
        ).get("value", "")
    )

    if any(
        contiene_frase(nombre, bloqueo)
        for bloqueo in BLOQUEOS
    ):
        return False

    if not any(
        contiene_frase(nombre, evidencia)
        for evidencia in cat["evidencias"]
    ):
        return False

    if any(
        contiene_frase(descripcion, bloqueo)
        for bloqueo in (
            "coat of arms",
            "football club",
            "company logo",
            "national flag"
        )
    ):
        return False

    return True


# =====================================================
# BUSCAR IMÁGENES EN WIKIMEDIA
# =====================================================

def buscar_imagenes(cat):
    if cat is None:
        CREDITOS.write_text(
            "Sin imágenes externas.",
            encoding="utf-8"
        )
        return []

    api = "https://commons.wikimedia.org/w/api.php"

    headers = {
        "User-Agent": (
            "DatoNebularAlertaBinaria/3.0 "
            "(educational video project)"
        ),
        "Accept": "application/json,image/*"
    }

    candidatas = []
    vistos = set()

    print(
        "Búsquedas principales:",
        cat["busquedas"],
        flush=True
    )

    for busqueda in cat["busquedas"]:
        parametros = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {busqueda}",
            "gsrnamespace": 6,
            "gsrlimit": MAX_RESULTADOS,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|mime",
            "iiurlwidth": 900,
            "format": "json",
            "formatversion": 2
        }

        url = api + "?" + urllib.parse.urlencode(parametros)

        try:
            respuesta = descargar_url(
                url,
                headers,
                max_bytes=5000000
            )

            datos = json.loads(
                respuesta.decode("utf-8")
            )

            paginas = datos.get(
                "query", {}
            ).get("pages", [])

            aceptadas = 0

            for pagina in paginas:
                infos = pagina.get("imageinfo", [])

                if not infos:
                    continue

                info = infos[0]

                if info.get("mime") not in (
                    "image/jpeg",
                    "image/png",
                    "image/webp"
                ):
                    continue

                titulo = pagina.get("title", "")

                if not titulo or titulo in vistos:
                    continue

                metadata = info.get("extmetadata", {})
                licencia = licencia_valida(metadata)

                if not licencia:
                    continue

                if not imagen_relevante(
                    titulo,
                    metadata,
                    cat
                ):
                    continue

                url_imagen = (
                    info.get("thumburl")
                    or info.get("url")
                )

                if not url_imagen:
                    continue

                if CANAL == "alerta_binaria":
                    pagina_fuente = info.get("descriptionurl", "")

                    if (
                        not isinstance(pagina_fuente, str)
                        or not pagina_fuente.startswith(
                            "https://commons.wikimedia.org/wiki/File:"
                        )
                    ):
                        continue

                vistos.add(titulo)

                candidatas.append({
                    "titulo": titulo,
                    "url": url_imagen,
                    "autor": limpiar_html(
                        metadata.get(
                            "Artist", {}
                        ).get("value", "")
                    ),
                    "licencia": licencia,
                    "licencia_url": limpiar_html(
                        metadata.get(
                            "LicenseUrl", {}
                        ).get("value", "")
                    ),
                    "fuente": info.get("descriptionurl", "")
                })

                aceptadas += 1

            print(
                f"Búsqueda: {busqueda} | "
                f"Revisadas: {len(paginas)} | "
                f"Candidatas: {aceptadas}",
                flush=True
            )

        except Exception as error:
            print(
                f"Error buscando '{busqueda}': {error}",
                flush=True
            )

        if len(candidatas) >= MAX_IMAGENES * 3:
            break

        time.sleep(0.5)

    print(
        "Total de candidatos:",
        len(candidatas),
        flush=True
    )

    random.shuffle(candidatas)

    imagenes = []
    creditos = []

    for candidata in candidatas:
        if len(imagenes) >= MAX_IMAGENES:
            break

        try:
            contenido = descargar_url(
                candidata["url"],
                headers
            )

            imagen = Image.open(io.BytesIO(contenido))
            imagen.load()

            if min(imagen.size) < 250:
                continue

            imagenes.append(imagen.convert("RGB"))

            creditos.append(
                f"Archivo: {candidata['titulo']}\n"
                f"Autor: {candidata['autor']}\n"
                f"Licencia: {candidata['licencia']}\n"
                f"Licencia URL: {candidata['licencia_url']}\n"
                f"Fuente: {candidata['fuente']}\n"
            )

            print(
                f"Imagen {len(imagenes)} descargada: "
                f"{candidata['titulo']}",
                flush=True
            )

        except Exception as error:
            print(
                "Imagen descartada:",
                str(error),
                flush=True
            )

        time.sleep(0.3)

    CREDITOS.write_text(
        "\n".join(creditos)
        if creditos
        else "Sin imágenes externas.",
        encoding="utf-8"
    )

    print(
        "TOTAL DE IMÁGENES DESCARGADAS:",
        len(imagenes),
        flush=True
    )

    return imagenes


# =====================================================
# FUENTES Y TEXTO
# =====================================================

def fuente(tamano):
    rutas = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
    ]

    for ruta in rutas:
        if Path(ruta).is_file():
            return ImageFont.truetype(ruta, tamano)

    return ImageFont.load_default()


def dividir_lineas(texto, dibujo, font, ancho):
    lineas = []
    actual = ""

    for palabra in texto.split():
        prueba = (actual + " " + palabra).strip()

        medida = dibujo.textbbox(
            (0, 0),
            prueba,
            font=font
        )[2]

        if medida > ancho and actual:
            lineas.append(actual)
            actual = palabra
        else:
            actual = prueba

    if actual:
        lineas.append(actual)

    return lineas


# =====================================================
# RECORTAR IMAGEN
# =====================================================

def recortar(imagen, ancho, alto):
    iw, ih = imagen.size

    escala = max(
        ancho / iw,
        alto / ih
    )

    nw = math.ceil(iw * escala)
    nh = math.ceil(ih * escala)

    imagen = imagen.resize(
        (nw, nh),
        Image.Resampling.LANCZOS
    )

    izquierda = (nw - ancho) // 2
    arriba = (nh - alto) // 2

    return imagen.crop((
        izquierda,
        arriba,
        izquierda + ancho,
        arriba + alto
    ))


# =====================================================
# AB-15 — FONDOS NUEVOS DE ALERTA BINARIA
# =====================================================

def crear_fondo_alternativo(asunto, variante=0):
    """
    Fondos de ciberseguridad sin títulos fijos.

    La tarjeta AB-14 y el gancho AB-4 se superponen
    a esta zona.

    No dibujamos el tema como texto para evitar
    solapamientos y frases cortadas.

    No se modifica el minijuego.
    """

    texto = normalizar(asunto)

    grupos = [
        (
            "qr",
            ("codigo qr", "quishing", "qr fraudulento")
        ),
        (
            "mensaje",
            ("sms", "smishing", "mensaje", "whatsapp", "paqueteria")
        ),
        (
            "correo",
            ("phishing", "correo", "email", "remitente")
        ),
        (
            "clave",
            ("contrasena", "password", "clave", "credenciales", "2fa")
        ),
        (
            "red",
            ("wifi", "router", "vpn", "red publica", "conexion")
        ),
        (
            "alerta",
            (
                "proveedor falso",
                "proveedores falsos",
                "fraude",
                "estafa",
                "suplantacion",
                "falso",
                "engano"
            )
        ),
        (
            "proteccion",
            (
                "privacidad",
                "datos personales",
                "permisos",
                "ciberseguridad",
                "seguridad"
            )
        )
    ]

    tipo = next(
        (
            clave
            for clave, palabras in grupos
            if any(
                contiene_frase(texto, p)
                for p in palabras
            )
        ),
        "proteccion"
    )

    rotaciones = {
        "qr": (
            "qr", "alerta", "proteccion",
            "clave", "qr", "proteccion"
        ),
        "mensaje": (
            "mensaje", "alerta", "proteccion",
            "mensaje", "clave", "proteccion"
        ),
        "correo": (
            "correo", "alerta", "proteccion",
            "correo", "clave", "proteccion"
        ),
        "clave": (
            "clave", "proteccion", "alerta",
            "clave", "red", "proteccion"
        ),
        "red": (
            "red", "alerta", "proteccion",
            "red", "clave", "proteccion"
        ),
        "alerta": (
            "alerta", "mensaje", "proteccion",
            "alerta", "clave", "proteccion"
        ),
        "proteccion": (
            "proteccion", "alerta", "clave",
            "red", "mensaje", "proteccion"
        )
    }

    motivo = rotaciones[tipo][variante % 6]

    paletas = (
        ((7, 22, 40), (35, 215, 231)),
        ((9, 27, 43), (104, 237, 190)),
        ((10, 20, 45), (147, 181, 245)),
        ((7, 29, 41), (70, 207, 242)),
        ((16, 24, 42), (239, 186, 112)),
        ((7, 25, 40), (95, 225, 198))
    )

    oscuro, acento = paletas[
        variante % len(paletas)
    ]

    azar = random.Random(
        f"alerta15-{texto}-{variante}"
    )

    fondo = Image.new(
        "RGB",
        (ANCHO, ALTO_IMAGEN),
        oscuro
    )

    d = ImageDraw.Draw(fondo)

    # ======================================
    # DEGRADADO
    # ======================================

    for y in range(ALTO_IMAGEN):
        p = y / max(1, ALTO_IMAGEN - 1)

        color = tuple(
            int(
                oscuro[c] * (1 - 0.14 * p)
                + acento[c] * 0.14 * p
            )
            for c in range(3)
        )

        d.line(
            (0, y, ANCHO, y),
            fill=color
        )

    # ======================================
    # REJILLA DIGITAL
    # ======================================

    for x in range(20, ANCHO, 44):
        d.line(
            (x, 60, x, ALTO_IMAGEN - 8),
            fill=(21, 55, 74),
            width=1
        )

    for y in range(65, ALTO_IMAGEN, 44):
        d.line(
            (15, y, ANCHO - 15, y),
            fill=(21, 55, 74),
            width=1
        )

    # ======================================
    # PUNTOS DECORATIVOS
    # ======================================

    for _ in range(26):
        x = azar.randint(25, ANCHO - 25)
        y = azar.randint(65, ALTO_IMAGEN - 30)
        r = azar.choice((1, 2))

        d.ellipse(
            (x-r, y-r, x+r, y+r),
            fill=(60, 111, 133)
        )

    cx = (
        ANCHO // 2
        + (-12, 14, 0, -8, 10, 0)[variante % 6]
    )

    cy = 187

    # ======================================
    # MARCO CENTRAL
    # ======================================

    d.rounded_rectangle(
        (
            cx - 130,
            cy - 110,
            cx + 130,
            cy + 110
        ),
        radius=28,
        fill=(11, 35, 53),
        outline=acento,
        width=3
    )

    d.rounded_rectangle(
        (
            cx - 110,
            cy - 90,
            cx + 110,
            cy + 90
        ),
        radius=22,
        outline=(38, 88, 110),
        width=2
    )

    # ======================================
    # ICONO DE MENSAJE
    # ======================================

    if motivo == "mensaje":
        d.rounded_rectangle(
            (
                cx - 59, cy - 80,
                cx + 59, cy + 80
            ),
            radius=16,
            fill=(20, 58, 77),
            outline=(165, 220, 230),
            width=3
        )

        d.rounded_rectangle(
            (
                cx - 42, cy - 36,
                cx + 43, cy + 19
            ),
            radius=10,
            fill=(33, 91, 108),
            outline=acento,
            width=2
        )

        for k in range(3):
            d.line(
                (
                    cx - 27,
                    cy - 22 + k * 12,
                    cx + 19 - (k % 2) * 9,
                    cy - 22 + k * 12
                ),
                fill=(201, 243, 247),
                width=3
            )

        d.ellipse(
            (
                cx + 31, cy - 70,
                cx + 63, cy - 38
            ),
            fill=(241, 178, 103)
        )

        d.text(
            (cx + 47, cy - 54),
            "!",
            font=fuente(22),
            fill=(7, 27, 38),
            anchor="mm"
        )

        d.ellipse(
            (
                cx - 5, cy + 61,
                cx + 5, cy + 71
            ),
            fill=acento
        )

    # ======================================
    # ICONO DE CORREO
    # ======================================

    elif motivo == "correo":
        d.rounded_rectangle(
            (
                cx - 90, cy - 48,
                cx + 90, cy + 52
            ),
            radius=13,
            fill=(23, 65, 88),
            outline=acento,
            width=4
        )

        d.line(
            (
                cx - 84, cy - 41,
                cx, cy + 12,
                cx + 84, cy - 41
            ),
            fill=(204, 245, 246),
            width=5,
            joint="curve"
        )

        d.ellipse(
            (
                cx + 56, cy - 72,
                cx + 99, cy - 29
            ),
            fill=(242, 183, 112)
        )

        d.text(
            (cx + 77, cy - 50),
            "!",
            font=fuente(26),
            fill=(12, 34, 46),
            anchor="mm"
        )

    # ======================================
    # ICONO DE CONTRASEÑA
    # ======================================

    elif motivo == "clave":
        d.arc(
            (
                cx - 49, cy - 75,
                cx + 49, cy + 29
            ),
            180,
            360,
            fill=acento,
            width=10
        )

        d.rounded_rectangle(
            (
                cx - 70, cy - 4,
                cx + 70, cy + 80
            ),
            radius=17,
            fill=(34, 82, 103),
            outline=(197, 244, 246),
            width=3
        )

        d.ellipse(
            (
                cx - 12, cy + 19,
                cx + 12, cy + 43
            ),
            fill=(213, 247, 247)
        )

        d.rectangle(
            (
                cx - 5, cy + 35,
                cx + 5, cy + 61
            ),
            fill=(213, 247, 247)
        )

    # ======================================
    # ICONO QR
    # ======================================

    elif motivo == "qr":
        d.rounded_rectangle(
            (
                cx - 74, cy - 75,
                cx + 74, cy + 75
            ),
            radius=10,
            fill=(211, 243, 241),
            outline=acento,
            width=4
        )

        for sx, sy in (
            (-55, -55),
            (30, -55),
            (-55, 30)
        ):
            d.rectangle(
                (
                    cx + sx,
                    cy + sy,
                    cx + sx + 32,
                    cy + sy + 32
                ),
                outline=(12, 56, 69),
                width=5
            )

            d.rectangle(
                (
                    cx + sx + 10,
                    cy + sy + 10,
                    cx + sx + 22,
                    cy + sy + 22
                ),
                fill=(12, 56, 69)
            )

        for xx, yy in (
            (5, 5),
            (28, 5),
            (5, 28),
            (28, 28),
            (-7, 40),
            (42, 28)
        ):
            d.rectangle(
                (
                    cx + xx,
                    cy + yy,
                    cx + xx + 9,
                    cy + yy + 9
                ),
                fill=(12, 56, 69)
            )

    # ======================================
    # ICONO DE WIFI
    # ======================================

    elif motivo == "red":
        for radio in (48, 77, 105):
            d.arc(
                (
                    cx - radio,
                    cy - radio,
                    cx + radio,
                    cy + radio
                ),
                208,
                332,
                fill=acento,
                width=6
            )

        d.ellipse(
            (
                cx - 10, cy + 43,
                cx + 10, cy + 63
            ),
            fill=acento
        )

        d.line(
            (
                cx - 75, cy + 75,
                cx + 75, cy + 75
            ),
            fill=(63, 131, 148),
            width=2
        )

    # ======================================
    # ICONO DE ALERTA
    # ======================================

    elif motivo == "alerta":
        d.polygon(
            (
                (cx, cy - 87),
                (cx + 91, cy + 76),
                (cx - 91, cy + 76)
            ),
            fill=(68, 69, 66)
        )

        d.line(
            (
                cx, cy - 77,
                cx + 82, cy + 68,
                cx - 82, cy + 68,
                cx, cy - 77
            ),
            fill=acento,
            width=7,
            joint="curve"
        )

        d.rounded_rectangle(
            (
                cx - 7, cy - 33,
                cx + 7, cy + 24
            ),
            radius=5,
            fill=(239, 203, 120)
        )

        d.ellipse(
            (
                cx - 8, cy + 42,
                cx + 8, cy + 58
            ),
            fill=(239, 203, 120)
        )

    # ======================================
    # ICONO DE ESCUDO
    # ======================================

    else:
        d.polygon(
            (
                (cx, cy - 91),
                (cx + 83, cy - 61),
                (cx + 67, cy + 41),
                (cx, cy + 87),
                (cx - 67, cy + 41),
                (cx - 83, cy - 61)
            ),
            fill=(29, 82, 90)
        )

        d.line(
            (
                (cx, cy - 80),
                (cx + 68, cy - 55),
                (cx + 55, cy + 34),
                (cx, cy + 72),
                (cx - 55, cy + 34),
                (cx - 68, cy - 55),
                (cx, cy - 80)
            ),
            fill=acento,
            width=5,
            joint="curve"
        )

        d.line(
            (
                cx - 32, cy - 1,
                cx - 7, cy + 25,
                cx + 41, cy - 26
            ),
            fill=(224, 248, 240),
            width=11,
            joint="curve"
        )

    # ======================================
    # CIRCUITOS LATERALES
    # ======================================

    for lado in (-1, 1):
        x = cx + lado * 171

        d.line(
            (
                x, cy - 39,
                x, cy + 36
            ),
            fill=(42, 112, 125),
            width=2
        )

        for dy in (-26, 0, 26):
            d.ellipse(
                (
                    x - 4,
                    cy + dy - 4,
                    x + 4,
                    cy + dy + 4
                ),
                fill=acento
            )

    return fondo


# =====================================================
# FONDOS DE DATO NEBULAR
# =====================================================

def crear_fondo_nebular(asunto, variante=0):
    t = normalizar(asunto)

    grupos = [
        (
            "ESPACIO",
            (
                "galax", "estrell", "planet", "nebul",
                "univers", "luna", "solar", "telescop",
                "orbita", "saturn", "jupiter", "neptuno",
                "urano", "pluton", "venus", "exoplan",
                "astro", "meteor", "comet", "agujero negro"
            )
        ),
        (
            "CUERPO HUMANO",
            (
                "cerebro", "corazon", "pulmon", "hues",
                "muscul", "neurona", "sangre", "piel",
                "diente", "oido", "memoria", "sueno",
                "hormon", "rinon", "higado"
            )
        ),
        (
            "NATURALEZA",
            (
                "oceano", "animal", "bosqu", "plant",
                "volcan", "tornad", "huracan", "arrecife",
                "marino", "tiburon", "pulpo", "hormiga",
                "serpient", "desiert", "rios", "agua",
                "flora", "fauna", "terremot", "cueva"
            )
        ),
        (
            "TECNOLOGIA",
            (
                "robot", "digital", "datos", "codigo",
                "ordenador", "circuit", "internet",
                "microproces", "inteligencia artificial",
                "bateria", "dron", "redes", "comput",
                "laser"
            )
        ),
        (
            "FISICA",
            (
                "energia", "magnet", "foton", "electric",
                "fisica", "aceleracion", "cuantic",
                "radiacion", "gravedad", "presion",
                "ondas", "temperatura", "molecul", "atomo"
            )
        )
    ]

    tipo = next(
        (
            nombre
            for nombre, claves in grupos
            if any(clave in t for clave in claves)
        ),
        "CIENCIA"
    )

    colores = {
        "ESPACIO": ((7, 15, 43), (91, 147, 245)),
        "CUERPO HUMANO": ((30, 14, 49), (235, 111, 165)),
        "NATURALEZA": ((8, 39, 39), (88, 223, 176)),
        "TECNOLOGIA": ((8, 24, 40), (89, 216, 235)),
        "FISICA": ((28, 19, 43), (244, 188, 104)),
        "CIENCIA": ((18, 23, 49), (152, 157, 244))
    }

    oscuro, acento = colores[tipo]

    azar = random.Random(
        f"{t}-{variante}"
    )

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO_IMAGEN),
        oscuro
    )

    d = ImageDraw.Draw(imagen)

    rejilla = tuple(
        min(255, v + 10)
        for v in oscuro
    )

    for y in range(ALTO_IMAGEN):
        p = y / ALTO_IMAGEN

        color = tuple(
            int(
                oscuro[c] * (1 - p * 0.38)
                + acento[c] * p * 0.38
            )
            for c in range(3)
        )

        d.line(
            (0, y, ANCHO, y),
            fill=color
        )

    for x in range(0, ANCHO, 54):
        d.line(
            (x, 0, x, ALTO_IMAGEN),
            fill=rejilla,
            width=1
        )

    for y in range(0, ALTO_IMAGEN, 54):
        d.line(
            (0, y, ANCHO, y),
            fill=rejilla,
            width=1
        )

    cx = 300 + azar.randint(-55, 55)
    cy = 340 + azar.randint(-25, 25)

    if tipo == "ESPACIO":
        for _ in range(55):
            x = azar.randrange(ANCHO)
            y = azar.randrange(ALTO_IMAGEN)
            r = azar.choice((1, 1, 2))

            d.ellipse(
                (x-r, y-r, x+r, y+r),
                fill=(165, 205, 255)
            )

        for radio in (70, 105, 140):
            d.ellipse(
                (
                    cx-radio,
                    cy-radio//2,
                    cx+radio,
                    cy+radio//2
                ),
                outline=acento,
                width=2
            )

        d.ellipse(
            (
                cx-33, cy-33,
                cx+33, cy+33
            ),
            fill=acento
        )

    elif tipo in ("CUERPO HUMANO", "NATURALEZA"):
        puntos = [
            (
                azar.randrange(45, 495),
                azar.randrange(255, 465)
            )
            for _ in range(13)
        ]

        for i, (x, y) in enumerate(puntos):
            for a, b in puntos[i+1:]:
                if (a-x)**2 + (b-y)**2 < 105**2:
                    d.line(
                        (x, y, a, b),
                        fill=acento,
                        width=2
                    )

            r = azar.randint(5, 12)

            d.ellipse(
                (x-r, y-r, x+r, y+r),
                fill=acento
            )

    elif tipo == "TECNOLOGIA":
        for _ in range(13):
            x = azar.randrange(25, 500)
            y = azar.randrange(260, 460)

            d.line(
                (
                    x, y,
                    x+40, y,
                    x+40, y+22
                ),
                fill=acento,
                width=3
            )

            d.ellipse(
                (x-5, y-5, x+5, y+5),
                fill=acento
            )

    else:
        for fase in range(3):
            puntos = []

            for x in range(20, ANCHO, 5):
                y = int(
                    345 + 35 * math.sin(
                        x / 37 + fase + variante
                    )
                )

                puntos.append(
                    (x, y + fase * 15)
                )

            d.line(
                puntos,
                fill=acento,
                width=3
            )

        for radio in (38, 75, 112):
            d.ellipse(
                (
                    cx-radio, cy-radio,
                    cx+radio, cy+radio
                ),
                outline=acento,
                width=2
            )

    d.rounded_rectangle(
        (22, 75, ANCHO-22, 255),
        radius=19,
        fill=(8, 17, 34),
        outline=acento,
        width=2
    )

    d.text(
        (44, 88),
        tipo,
        font=fuente(17),
        fill=acento
    )

    titulo = asunto.strip("¿?¡! ").upper()

    for tamano in range(27, 16, -1):
        tipografia = fuente(tamano)

        lineas = dividir_lineas(
            titulo,
            d,
            tipografia,
            ANCHO - 87
        )

        if len(lineas) <= 4:
            break

    paso = tamano + 6
    y = 148 - (len(lineas) - 1) * paso // 2

    for linea in lineas:
        d.text(
            (ANCHO // 2, y),
            linea,
            font=tipografia,
            anchor="mm",
            fill="white",
            stroke_width=1,
            stroke_fill=(8, 17, 34)
        )
        y += paso

    return imagen


# =====================================================
# PREPARAR IMÁGENES DEL VÍDEO
# =====================================================

print("Canal:", CANAL, flush=True)
print("Tema seleccionado:", tema, flush=True)

categoria_encontrada = detectar_categoria(tema)

imagenes = buscar_imagenes(categoria_encontrada)

if not imagenes:
    print(
        "AVISO: No hay fotografías suficientemente fiables.",
        flush=True
    )

    if CANAL == "dato_nebular":
        imagenes = [
            crear_fondo_nebular(tema, variante=i)
            for i in range(6)
        ]

        print(
            "Usando seis fondos científicos.",
            flush=True
        )

    else:
        imagenes = [
            crear_fondo_alternativo(tema, variante=i)
            for i in range(6)
        ]

fondos = [
    recortar(
        imagen,
        ANCHO + 60,
        ALTO_IMAGEN + 60
    )
    for imagen in imagenes
]

print(
    "Total de fondos:",
    len(fondos),
    flush=True
)


# =====================================================
# DETECTAR PAUSAS DEL AUDIO
# =====================================================

def detectar_pausas_audio(ruta_audio, duracion_total):
    try:
        with wave.open(str(ruta_audio), "rb") as archivo:
            if (
                archivo.getsampwidth() != 2
                or archivo.getcomptype() != "NONE"
                or archivo.getnchannels() not in (1, 2)
            ):
                return []

            frecuencia = archivo.getframerate()
            ventana = max(1, round(frecuencia * 0.02))
            energias = []

            while True:
                datos = archivo.readframes(ventana)

                if not datos:
                    break

                muestras = array("h")
                muestras.frombytes(datos)

                if sys.byteorder != "little":
                    muestras.byteswap()

                energias.append(
                    sum(abs(m) for m in muestras)
                    / max(1, len(muestras))
                )

        if not energias:
            return []

        referencia = sorted(energias)[
            int((len(energias) - 1) * 0.90)
        ]

        umbral = max(70, referencia * 0.07)

        silencios = []
        inicio = None

        for i, energia in enumerate(
            energias + [float("inf")]
        ):
            if energia < umbral:
                if inicio is None:
                    inicio = i

            elif inicio is not None:
                if i - inicio >= 6:
                    instante = (inicio + i) * 0.01

                    if 0.2 < instante < duracion_total - 0.2:
                        silencios.append(instante)

                inicio = None

        return silencios

    except (
        OSError,
        ValueError,
        EOFError,
        wave.Error
    ):
        return []


# =====================================================
# PESO DE LAS PALABRAS
# =====================================================

def peso_palabra(palabra):
    letras = re.sub(
        "[^a-záéíóúüñ0-9]",
        "",
        palabra.lower()
    )

    peso = max(2.0, len(letras) ** 0.75)

    if palabra.endswith((".", "?", "!")):
        peso += 1.5

    elif palabra.endswith((",", ";", ":")):
        peso += 0.6

    return peso


# =====================================================
# CONSTRUIR SUBTÍTULOS
# =====================================================

def construir_subtitulos(guion, segundos, pausas):
    oraciones = [
        frag.split()
        for frag in re.split(
            r"(?<=[.!?])\s+",
            guion.strip()
        )
        if frag.strip()
    ]

    if not oraciones:
        return [(0.0, segundos, guion.strip())]

    pesos_oracion = [
        sum(peso_palabra(p) for p in frase)
        for frase in oraciones
    ]

    total_peso = sum(pesos_oracion)

    if total_peso <= 0:
        return [(0.0, segundos, guion.strip())]

    limites = [0.0]
    acumulado = 0.0

    for indice, peso in enumerate(
        pesos_oracion[:-1]
    ):
        acumulado += peso

        esperado = (
            segundos * acumulado / total_peso
        )

        min_final = (
            segundos
            - 0.1 * (
                len(oraciones) - indice - 1
            )
        )

        candidatas = [
            p for p in pausas
            if (
                limites[-1] + 0.12 < p < min_final
                and abs(p - esperado) <= 0.9
            )
        ]

        if candidatas:
            frontera = min(
                candidatas,
                key=lambda p: abs(p - esperado)
            )
        else:
            frontera = esperado

        frontera = min(
            min_final,
            max(limites[-1] + 0.1, frontera)
        )

        limites.append(frontera)

    limites.append(segundos)

    bloques_finales = []

    for indice, palabras_frase in enumerate(oraciones):
        grupos = []
        grupo = []

        for palabra in palabras_frase:
            propuesta = grupo + [palabra]

            if grupo and (
                len(propuesta) > 4
                or len(" ".join(propuesta)) > 32
            ):
                grupos.append(grupo)
                grupo = [palabra]
            else:
                grupo = propuesta

        if grupo:
            grupos.append(grupo)

        pesos = [
            sum(peso_palabra(p) for p in g)
            for g in grupos
        ]

        suma = sum(pesos)
        acumulado = 0.0

        inicio_frase, fin_frase = limites[
            indice:indice + 2
        ]

        for grupo, peso in zip(grupos, pesos):
            inicio = (
                inicio_frase
                + (fin_frase - inicio_frase)
                * acumulado / suma
            )

            acumulado += peso

            fin = (
                inicio_frase
                + (fin_frase - inicio_frase)
                * acumulado / suma
            )

            bloques_finales.append((
                inicio,
                fin,
                " ".join(grupo)
            ))

    return bloques_finales


# =====================================================
# PREPARAR SUBTÍTULOS
# =====================================================

palabras = texto.split()

segmentos_subtitulos = []
inicios_subtitulos = []

if CANAL == "dato_nebular":
    pausas = detectar_pausas_audio(
        AUDIO,
        duracion
    )

    segmentos_subtitulos = construir_subtitulos(
        texto,
        duracion,
        pausas
    )

    inicios_subtitulos = [
        inicio
        for inicio, _, _ in segmentos_subtitulos
    ]

    print(
        f"Subtítulos: "
        f"{len(segmentos_subtitulos)} bloques; "
        f"pausas detectadas: {len(pausas)}",
        flush=True
    )


# =====================================================
# ELEMENTOS DEL VÍDEO
# =====================================================

juego = Minijuego(duracion)

font_sub = fuente(27)
font_marca = fuente(17)


# =====================================================
# PREPARAR ESCENA CON ZOOM
# =====================================================

def preparar_escena(fondo, progreso):
    progreso = max(0.0, min(1.0, progreso))

    zoom = 1.0 + 0.07 * progreso

    w = int(fondo.width * zoom)
    h = int(fondo.height * zoom)

    imagen_zoom = fondo.resize(
        (w, h),
        Image.Resampling.BILINEAR
    )

    izquierda = (w - ANCHO) // 2
    arriba = (h - ALTO_IMAGEN) // 2

    escena = imagen_zoom.crop((
        izquierda,
        arriba,
        izquierda + ANCHO,
        arriba + ALTO_IMAGEN
    ))

    sombra = Image.new(
        "RGB",
        (ANCHO, ALTO_IMAGEN),
        "#07101E"
    )

    return Image.blend(
        escena,
        sombra,
        0.25
    )


# =====================================================
# GENERAR FOTOGRAMA
# =====================================================

def fotograma(tiempo):
    pantalla = Image.new(
        "RGB",
        (ANCHO, ALTO),
        "#0F172A"
    )

    numero_cambio = int(
        tiempo // CAMBIO_IMAGEN
    )

    indice = numero_cambio % len(fondos)
    dentro = tiempo % CAMBIO_IMAGEN
    progreso = dentro / CAMBIO_IMAGEN

    superior = preparar_escena(
        fondos[indice],
        progreso
    )

    # Transiciones entre fondos.

    if len(fondos) > 1:
        comienzo_fundido = (
            CAMBIO_IMAGEN - TRANSICION_IMAGEN
        )

        if dentro >= comienzo_fundido:
            alpha = min(
                1.0,
                (
                    dentro - comienzo_fundido
                ) / TRANSICION_IMAGEN
            )

            siguiente = fondos[
                (indice + 1) % len(fondos)
            ]

            escena_siguiente = preparar_escena(
                siguiente,
                0.0
            )

            superior = Image.blend(
                superior,
                escena_siguiente,
                alpha
            )

    pantalla.paste(
        superior,
        (0, 0)
    )

    d = ImageDraw.Draw(pantalla)

    # ======================================
    # NOMBRE DEL CANAL
    # ======================================

    d.rounded_rectangle(
        (140, 15, 400, 53),
        radius=15,
        fill="#0F172A"
    )

    d.text(
        (ANCHO // 2, 34),
        NOMBRE_CANAL,
        font=font_marca,
        anchor="mm",
        fill="#67E8F9"
    )

    # ======================================
    # SUBTÍTULOS DATO NEBULAR
    # ======================================

    if (
        CANAL == "dato_nebular"
        and segmentos_subtitulos
    ):
        indice_subtitulo = max(
            0,
            bisect_right(
                inicios_subtitulos,
                tiempo
            ) - 1
        )

        inicio_subtitulo, _, frase = (
            segmentos_subtitulos[indice_subtitulo]
        )

        edad = max(
            0.0,
            tiempo - inicio_subtitulo
        )

        entrada = min(
            1.0,
            edad / 0.16
        )

        lineas = dividir_lineas(
            frase,
            d,
            font_sub,
            ANCHO - 90
        )

        alto_linea = 39
        altura_texto = alto_linea * len(lineas)

        desplazamiento = round(
            (1.0 - entrada) * 10
        )

        inicio_y = (
            378
            - altura_texto // 2
            + desplazamiento
        )

        ancho_maximo = max(
            (
                d.textbbox(
                    (0, 0),
                    linea,
                    font=font_sub
                )[2]
                for linea in lineas
            ),
            default=0
        )

        semi_ancho = min(
            ANCHO // 2 - 22,
            ancho_maximo // 2 + 24
        )

        capa = ImageDraw.Draw(
            pantalla,
            "RGBA"
        )

        capa.rounded_rectangle(
            (
                ANCHO // 2 - semi_ancho,
                inicio_y - 10,
                ANCHO // 2 + semi_ancho,
                inicio_y + altura_texto + 10
            ),
            radius=15,
            fill=(3, 13, 34, 185)
        )

        for numero, linea in enumerate(lineas):
            color = (
                "#81E6FF"
                if edad < 0.18
                else "#FFFFFF"
            )

            d.text(
                (
                    ANCHO // 2,
                    inicio_y + numero * alto_linea
                ),
                linea,
                font=font_sub,
                anchor="mt",
                fill=color,
                stroke_width=2,
                stroke_fill="#000000"
            )

    # ======================================
    # SUBTÍTULOS BASE ALERTA BINARIA
    # ======================================

    else:
        indice_palabra = min(
            len(palabras) - 1,
            int(
                tiempo / duracion * len(palabras)
            )
        )

        inicio = (
            indice_palabra // 5
        ) * 5

        frase = " ".join(
            palabras[inicio:inicio + 5]
        )

        lineas = dividir_lineas(
            frase,
            d,
            font_sub,
            ANCHO - 65
        )

        alto_linea = 39
        y = 390 - len(lineas) * alto_linea

        for linea in lineas:
            d.text(
                (ANCHO // 2, y),
                linea,
                font=font_sub,
                anchor="mt",
                fill="#FFFFFF",
                stroke_width=3,
                stroke_fill="#000000"
            )

            y += alto_linea

    # ======================================
    # MINIJUEGO ORIGINAL
    # ======================================

    juego_img = juego.dibujar(tiempo)

    pantalla.paste(
        juego_img,
        (0, ALTO_IMAGEN)
    )

    # ======================================
    # SEPARADOR
    # ======================================

    d = ImageDraw.Draw(pantalla)

    d.rectangle(
        (
            0,
            ALTO_IMAGEN - 5,
            ANCHO,
            ALTO_IMAGEN + 5
        ),
        fill="#22D3EE"
    )

    return pantalla


# =====================================================
# GENERAR VÍDEO CON FFMPEG
# =====================================================

comando = [
    "ffmpeg",
    "-y",
    "-f", "rawvideo",
    "-vcodec", "rawvideo",
    "-s", f"{ANCHO}x{ALTO}",
    "-pix_fmt", "rgb24",
    "-r", str(FPS),
    "-i", "-",
    "-i", str(AUDIO),
    "-map", "0:v:0",
    "-map", "1:a:0",
    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "23",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "128k",
    "-t", str(duracion),
    "-movflags", "+faststart",
    str(SALIDA)
]

print(
    "Generando vídeo...",
    flush=True
)

proceso = subprocess.Popen(
    comando,
    stdin=subprocess.PIPE
)

try:
    total = math.ceil(duracion * FPS)

    for i in range(total):
        tiempo = i / FPS

        imagen_frame = fotograma(tiempo)

        proceso.stdin.write(
            imagen_frame.tobytes()
        )

except BrokenPipeError:
    raise RuntimeError(
        "FFmpeg ha cerrado la entrada "
        "antes de terminar el vídeo"
    )

finally:
    if proceso.stdin:
        try:
            proceso.stdin.close()
        except BrokenPipeError:
            pass

if proceso.wait() != 0:
    raise RuntimeError(
        "FFmpeg falló al generar el vídeo"
    )

print(
    "VÍDEO GENERADO CORRECTAMENTE",
    flush=True
)

print(
    "Archivo:",
    SALIDA,
    flush=True
)

print(
    "Duración:",
    round(duracion, 1),
    flush=True
)

print(
    "Imágenes:",
    len(fondos),
    flush=True
)
