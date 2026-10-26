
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
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from minijuego import Minijuego

# ==========================================
# CONFIGURACION ORIGINAL
# ==========================================
ANCHO = 540
ALTO = 960
FPS = 60
ALTO_IMAGEN = 480
CAMBIO_IMAGEN = 4
MAX_IMAGENES = 12
MAX_RESULTADOS = 50

CANAL = os.environ.get(
    "CANAL", "dato_nebular"
).strip()

if CANAL not in (
    "dato_nebular",
    "alerta_binaria"
):
    raise ValueError(
        f"Canal no válido: {CANAL}"
    )

NOMBRE_CANAL = {
    "dato_nebular": "DATO NEBULAR",
    "alerta_binaria": "ALERTA BINARIA",
}[CANAL]

GUION = Path("guiones/guion.txt")
TEMA = Path("guiones/tema_actual.txt")
AUDIO = Path("audio/narracion.wav")
SALIDA = Path("videos/short.mp4")
CREDITOS = Path("videos/creditos.txt")

SALIDA.parent.mkdir(
    parents=True, exist_ok=True
)

for archivo in (GUION, TEMA, AUDIO):
    if not archivo.is_file():
        raise FileNotFoundError(
            f"Falta el archivo: {archivo}"
        )

texto = GUION.read_text(
    encoding="utf-8"
).strip()

tema = TEMA.read_text(
    encoding="utf-8"
).strip()

if not texto or not tema:
    raise ValueError(
        "El guion o el tema están vacíos"
    )

with wave.open(str(AUDIO), "rb") as wav:
    duracion = (
        wav.getnframes()
        / wav.getframerate()
    )

if duracion <= 0:
    raise ValueError(
        "La narración está vacía"
    )


# ==========================================
# TEXTOS Y CATEGORIAS
# ==========================================

def normalizar(valor):
    valor = unicodedata.normalize(
        "NFD",
        str(valor).lower()
    )

    valor = "".join(
        c for c in valor
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        valor
    ).strip()


def contiene_frase(texto, frase):
    return (
        " " + normalizar(frase) + " "
        in " " + normalizar(texto) + " "
    )


def limpiar_html(valor):
    return html.unescape(
        re.sub(
            r"<[^>]+>",
            " ",
            valor or ""
        )
    ).strip()


def categoria(claves, busquedas, evidencias):
    return {
        "claves": claves.split("|"),
        "busquedas": busquedas.split("|"),
        "evidencias": evidencias.split("|"),
    }


# ==========================================
# CATEGORIAS VISUALES CONTROLADAS
# ==========================================

CATEGORIAS = [

    # -------- ALERTA BINARIA --------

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

    # -------- DATO NEBULAR --------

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
    ),
]


# ==========================================
# ELEMENTOS PROHIBIDOS
# ==========================================

BLOQUEOS = [
    "logo",
    "logotipo",
    "icon",
    "coat of arms",
    "heraldry",
    "football",
    "soccer",
    "flag",
    "bandera",
    "mascot",
    "escudo",
    "badge",
    "emblem",
    "advertisement",
    "poster",
    "book cover",
    "album cover",
    "meme",
    "cartoon",
]


# ==========================================
# RECONOCER CATEGORIA
# ==========================================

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

            coincidencias.append(
                (puntuacion, cat)
            )

    if not coincidencias:
        print(
            "AVISO: Tema sin categoría "
            "visual reconocida.",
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


# ==========================================
# CONEXION A WIKIMEDIA COMMONS
# ==========================================

def descargar_url(
    url,
    headers,
    timeout=25,
    max_bytes=8_000_000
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
                contenido = respuesta.read(
                    max_bytes + 1
                )

            if len(contenido) > max_bytes:
                raise ValueError(
                    "Archivo demasiado grande"
                )

            return contenido

        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError
        ) as error:
            ultimo_error = error

            if (
                isinstance(
                    error,
                    urllib.error.HTTPError
                )
                and error.code not in (
                    429, 500, 502, 503, 504
                )
            ):
                raise

            if intento < 2:
                time.sleep(
                    2 * (intento + 1)
                )

    raise RuntimeError(
        f"Error de descarga: {ultimo_error}"
    )


# ==========================================
# VALIDAR LICENCIAS
# ==========================================

def licencia_valida(metadata):
    licencia = limpiar_html(
        metadata.get(
            "LicenseShortName", {}
        ).get("value", "")
    )

    clave = normalizar(
        licencia
    ).replace(" ", "").replace("-", "")

    permitida = (
        clave.startswith("cc0")
        or clave.startswith("ccby")
        or clave.startswith("publicdomain")
        or clave.startswith("pdold")
        or clave.startswith("pdus")
        or clave == "pd"
    )

    return licencia if permitida else None


# ==========================================
# FILTRAR IMAGENES IRRELEVANTES
# ==========================================

def imagen_relevante(
    titulo,
    metadata,
    cat
):
    nombre = urllib.parse.unquote(
        titulo.replace(
            "File:", ""
        ).replace(
            "Archivo:", ""
        )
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


# ==========================================
# BUSCAR IMAGENES EN WIKIMEDIA
# ==========================================

def buscar_imagenes(cat):
    if cat is None:
        CREDITOS.write_text(
            "Sin imágenes externas.",
            encoding="utf-8"
        )

        return []

    api = (
        "https://commons.wikimedia.org/"
        "w/api.php"
    )

    headers = {
        "User-Agent":
            "DatoNebularAlertaBinaria/3.0 "
            "(educational video project)",
        "Accept": "application/json,image/*",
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
            "gsrsearch":
                f"filetype:bitmap {busqueda}",
            "gsrnamespace": 6,
            "gsrlimit": MAX_RESULTADOS,
            "prop": "imageinfo",
            "iiprop":
                "url|extmetadata|mime",
            "iiurlwidth": 900,
            "format": "json",
            "formatversion": 2,
        }

        url = (
            api
            + "?"
            + urllib.parse.urlencode(
                parametros
            )
        )

        try:
            respuesta = descargar_url(
                url,
                headers,
                max_bytes=5_000_000
            )

            datos = json.loads(
                respuesta.decode("utf-8")
            )

            paginas = datos.get(
                "query", {}
            ).get("pages", [])

            aceptadas = 0

            for pagina in paginas:
                infos = pagina.get(
                    "imageinfo", []
                )

                if not infos:
                    continue

                info = infos[0]

                if info.get("mime") not in (
                    "image/jpeg",
                    "image/png",
                    "image/webp"
                ):
                    continue

                titulo = pagina.get(
                    "title", ""
                )

                if not titulo or titulo in vistos:
                    continue

                metadata = info.get(
                    "extmetadata", {}
                )

                licencia = licencia_valida(
                    metadata
                )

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
                    "fuente": info.get(
                        "descriptionurl", ""
                    ),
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
                f"Error buscando '{busqueda}': "
                f"{error}",
                flush=True
            )

        if len(candidatas) >= (
            MAX_IMAGENES * 3
        ):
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

            imagen = Image.open(
                io.BytesIO(contenido)
            )

            imagen.load()

            if min(imagen.size) < 250:
                continue

            imagenes.append(
                imagen.convert("RGB")
            )

            creditos.append(
                f"Archivo: "
                f"{candidata['titulo']}\n"
                f"Autor: "
                f"{candidata['autor']}\n"
                f"Licencia: "
                f"{candidata['licencia']}\n"
                f"Licencia URL: "
                f"{candidata['licencia_url']}\n"
                f"Fuente: "
                f"{candidata['fuente']}\n"
            )

            print(
                f"Imagen {len(imagenes)} "
                f"descargada: "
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


# ==========================================
# FUENTES Y FUNCIONES GRAFICAS
# ==========================================

def fuente(tamano):
    rutas = [
        "/usr/share/fonts/truetype/"
        "dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/"
        "liberation2/LiberationSans-Bold.ttf",
    ]

    for ruta in rutas:
        if Path(ruta).is_file():
            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


def dividir_lineas(
    texto,
    dibujo,
    font,
    ancho
):
    lineas = []
    actual = ""

    for palabra in texto.split():
        prueba = (
            actual + " " + palabra
        ).strip()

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


# ==========================================
# RECORTAR IMAGEN
# ==========================================

def recortar(
    imagen,
    ancho,
    alto
):
    iw, ih = imagen.size

    escala = max(
        ancho / iw,
        alto / ih
    )

    nw = math.ceil(
        iw * escala
    )

    nh = math.ceil(
        ih * escala
    )

    imagen = imagen.resize(
        (nw, nh),
        Image.Resampling.LANCZOS
    )

    izquierda = (
        nw - ancho
    ) // 2

    arriba = (
        nh - alto
    ) // 2

    return imagen.crop((
        izquierda,
        arriba,
        izquierda + ancho,
        arriba + alto
    ))


# ==========================================
# FONDO ORIGINAL - ALERTA BINARIA
# ==========================================

def crear_fondo_alternativo(asunto):
    fondo = Image.new(
        "RGB",
        (ANCHO, ALTO_IMAGEN),
        "#142B45"
    )

    d = ImageDraw.Draw(fondo)

    for x in range(0, ANCHO, 45):
        d.line(
            (x, 0, x, ALTO_IMAGEN),
            fill="#1E3A5F",
            width=1
        )

    for y in range(0, ALTO_IMAGEN, 45):
        d.line(
            (0, y, ANCHO, y),
            fill="#1E3A5F",
            width=1
        )

    d.rounded_rectangle(
        (35, 105, ANCHO - 35, 365),
        radius=25,
        fill="#10243D",
        outline="#22D3EE",
        width=3
    )

    font_tema = fuente(25)

    lineas = dividir_lineas(
        asunto.upper(),
        d,
        font_tema,
        ANCHO - 110
    )

    if len(lineas) > 5:
        font_tema = fuente(20)

        lineas = dividir_lineas(
            asunto.upper(),
            d,
            font_tema,
            ANCHO - 110
        )

    paso = 35

    inicio_y = (
        235
        - len(lineas) * paso // 2
    )

    for i, linea in enumerate(lineas):
        d.text(
            (
                ANCHO // 2,
                inicio_y + i * paso
            ),
            linea,
            font=font_tema,
            anchor="mt",
            fill="#67E8F9"
        )

    return fondo


# ==========================================
# NUEVOS FONDOS - DATO NEBULAR
# ==========================================

def crear_fondo_nebular(
    asunto,
    variante=0
):
    """
    Crea escenas científicas abstractas
    cuando no hay fotografías fiables.

    No representa una fotografía real.
    """

    t = normalizar(asunto)

    grupos = [
        (
            "ESPACIO",
            (
                "galax", "estrell", "planet",
                "nebul", "univers", "luna",
                "solar", "telescop", "orbita",
                "saturn", "jupiter", "neptuno",
                "urano", "pluton", "venus",
                "exoplan", "astro", "meteor",
                "comet", "agujero negro"
            )
        ),
        (
            "CUERPO HUMANO",
            (
                "cerebro", "corazon", "pulmon",
                "hues", "muscul", "neurona",
                "sangre", "piel", "diente",
                "oido", "memoria", "sueno",
                "hormon", "rinon", "higado"
            )
        ),
        (
            "NATURALEZA",
            (
                "oceano", "animal", "bosqu",
                "plant", "volcan", "tornad",
                "huracan", "arrecife", "marino",
                "tiburon", "pulpo", "hormiga",
                "serpient", "desiert", "rios",
                "agua", "flora", "fauna",
                "terremot", "cueva"
            )
        ),
        (
            "TECNOLOGIA",
            (
                "robot", "digital", "datos",
                "codigo", "ordenador", "circuit",
                "internet", "microproces",
                "inteligencia artificial",
                "bateria", "dron", "redes",
                "comput", "laser"
            )
        ),
        (
            "FISICA",
            (
                "energia", "magnet", "foton",
                "electric", "fisica",
                "aceleracion", "cuantic",
                "radiacion", "gravedad",
                "presion", "ondas",
                "temperatura", "molecul",
                "atomo"
            )
        ),
    ]

    tipo = next(
        (
            nombre
            for nombre, claves in grupos
            if any(
                clave in t
                for clave in claves
            )
        ),
        "CIENCIA"
    )

    colores = {
        "ESPACIO": (
            (7, 15, 43),
            (91, 147, 245)
        ),
        "CUERPO HUMANO": (
            (30, 14, 49),
            (235, 111, 165)
        ),
        "NATURALEZA": (
            (8, 39, 39),
            (88, 223, 176)
        ),
        "TECNOLOGIA": (
            (8, 24, 40),
            (89, 216, 235)
        ),
        "FISICA": (
            (28, 19, 43),
            (244, 188, 104)
        ),
        "CIENCIA": (
            (18, 23, 49),
            (152, 157, 244)
        ),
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

    # ======================================
    # DEGRADADO Y CUADRICULA
    # ======================================

    rejilla = tuple(
        min(255, v + 10)
        for v in oscuro
    )

    for y in range(ALTO_IMAGEN):
        p = y / ALTO_IMAGEN

        color = tuple(
            int(
                oscuro[c] * (
                    1 - p * 0.38
                )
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

    cx = (
        300 + azar.randint(-55, 55)
    )

    cy = (
        340 + azar.randint(-25, 25)
    )

    # ======================================
    # ELEMENTOS VISUALES POR CATEGORIA
    # ======================================

    if tipo == "ESPACIO":

        for _ in range(55):
            x = azar.randrange(ANCHO)
            y = azar.randrange(ALTO_IMAGEN)

            r = azar.choice(
                (1, 1, 2)
            )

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
                cx-33,
                cy-33,
                cx+33,
                cy+33
            ),
            fill=acento
        )

    elif tipo in (
        "CUERPO HUMANO",
        "NATURALEZA"
    ):

        puntos = [
            (
                azar.randrange(45, 495),
                azar.randrange(255, 465)
            )
            for _ in range(13)
        ]

        for i, (x, y) in enumerate(puntos):

            for a, b in puntos[i+1:]:
                if (
                    (a-x)**2 + (b-y)**2
                    < 105**2
                ):
                    d.line(
                        (x, y, a, b),
                        fill=acento,
                        width=2
                    )

            r = azar.randint(
                5, 12
            )

            d.ellipse(
                (
                    x-r, y-r,
                    x+r, y+r
                ),
                fill=acento
            )

    elif tipo == "TECNOLOGIA":

        for _ in range(13):
            x = azar.randrange(
                25, 500
            )

            y = azar.randrange(
                260, 460
            )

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
                (
                    x-5, y-5,
                    x+5, y+5
                ),
                fill=acento
            )

    else:

        for fase in range(3):
            puntos = []

            for x in range(
                20, ANCHO, 5
            ):
                y = int(
                    345 + 35 * math.sin(
                        x / 37
                        + fase
                        + variante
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

        for radio in (
            38, 75, 112
        ):
            d.ellipse(
                (
                    cx-radio,
                    cy-radio,
                    cx+radio,
                    cy+radio
                ),
                outline=acento,
                width=2
            )

    # ======================================
    # TITULO DEL TEMA
    # ======================================

    d.rounded_rectangle(
        (
            22, 75,
            ANCHO-22, 255
        ),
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

    titulo = asunto.strip(
        "¿?¡! "
    ).upper()

    for tamano in range(
        27, 16, -1
    ):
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

    y = (
        148
        - (len(lineas) - 1)
        * paso // 2
    )

    for linea in lineas:
        d.text(
            (
                ANCHO//2,
                y
            ),
            linea,
            font=tipografia,
            anchor="mm",
            fill="white",
            stroke_width=1,
            stroke_fill=(8, 17, 34)
        )

        y += paso

    return imagen


# ==========================================
# PREPARAR FONDOS
# ==========================================

print(
    "Canal:",
    CANAL,
    flush=True
)

print(
    "Tema seleccionado:",
    tema,
    flush=True
)

categoria_encontrada = detectar_categoria(
    tema
)

imagenes = buscar_imagenes(
    categoria_encontrada
)

if not imagenes:

    print(
        "AVISO: No hay fotografías "
        "suficientemente fiables.",
        flush=True
    )

    if CANAL == "dato_nebular":

        print(
            "Usando seis fondos "
            "científicos temáticos.",
            flush=True
        )

        imagenes = [
            crear_fondo_nebular(
                tema,
                variante=i
            )
            for i in range(6)
        ]

    else:

        print(
            "Usando el fondo "
            "alternativo original.",
            flush=True
        )

        imagenes = [
            crear_fondo_alternativo(tema)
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


# ==========================================
# SUBTITULOS Y MINIJUEGO
# ==========================================

palabras = texto.split()

juego = Minijuego(
    duracion
)

font_sub = fuente(27)
font_marca = fuente(17)


# ==========================================
# GENERAR FOTOGRAMAS
# ==========================================

def fotograma(tiempo):
    pantalla = Image.new(
        "RGB",
        (ANCHO, ALTO),
        "#0F172A"
    )

    numero_cambio = int(
        tiempo // CAMBIO_IMAGEN
    )

    indice = (
        numero_cambio
        % len(fondos)
    )

    fondo = fondos[indice]

    progreso = (
        tiempo % CAMBIO_IMAGEN
    ) / CAMBIO_IMAGEN

    zoom = (
        1.0
        + 0.07 * progreso
    )

    w = int(
        fondo.width * zoom
    )

    h = int(
        fondo.height * zoom
    )

    imagen_zoom = fondo.resize(
        (w, h),
        Image.Resampling.BILINEAR
    )

    izquierda = (
        w - ANCHO
    ) // 2

    arriba = (
        h - ALTO_IMAGEN
    ) // 2

    superior = imagen_zoom.crop((
        izquierda,
        arriba,
        izquierda + ANCHO,
        arriba + ALTO_IMAGEN
    ))

    capa = Image.new(
        "RGB",
        (ANCHO, ALTO_IMAGEN),
        "#07101E"
    )

    superior = Image.blend(
        superior,
        capa,
        0.25
    )

    pantalla.paste(
        superior,
        (0, 0)
    )

    d = ImageDraw.Draw(
        pantalla
    )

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
    # SUBTITULOS
    # ======================================

    indice_palabra = min(
        len(palabras) - 1,
        int(
            tiempo / duracion
            * len(palabras)
        )
    )

    inicio = (
        indice_palabra // 5
    ) * 5

    frase = " ".join(
        palabras[
            inicio:inicio + 5
        ]
    )

    lineas = dividir_lineas(
        frase,
        d,
        font_sub,
        ANCHO - 65
    )

    alto_linea = 39

    y = (
        390
        - len(lineas) * alto_linea
    )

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
    # MINIJUEGO
    # ======================================

    juego_img = juego.dibujar(
        tiempo
    )

    pantalla.paste(
        juego_img,
        (0, ALTO_IMAGEN)
    )

    # ======================================
    # SEPARADOR
    # ======================================

    d = ImageDraw.Draw(
        pantalla
    )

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


# ==========================================
# GENERAR VIDEO CON FFMPEG
# ==========================================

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
    str(SALIDA),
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
    total = math.ceil(
        duracion * FPS
    )

    for i in range(total):
        tiempo = i / FPS

        imagen_frame = fotograma(
            tiempo
        )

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
