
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
# CONFIGURACION GENERAL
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
        f"Canal no valido: {CANAL}"
    )

NOMBRE_CANAL = {
    "dato_nebular": "DATO NEBULAR",
    "alerta_binaria": "ALERTA BINARIA"
}[CANAL]

GUION = Path("guiones/guion.txt")
TEMA = Path("guiones/tema_actual.txt")
AUDIO = Path("audio/narracion.wav")

SALIDA = Path("videos/short.mp4")
CREDITOS = Path("videos/creditos.txt")

SALIDA.parent.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================
# LECTURA DE ARCHIVOS
# ==========================================

if not GUION.exists():
    raise FileNotFoundError(
        "No existe guiones/guion.txt"
    )

if not TEMA.exists():
    raise FileNotFoundError(
        "No existe guiones/tema_actual.txt"
    )

if not AUDIO.exists():
    raise FileNotFoundError(
        "No existe audio/narracion.wav"
    )

texto = GUION.read_text(
    encoding="utf-8"
).strip()

tema = TEMA.read_text(
    encoding="utf-8"
).strip()

if not texto:
    raise ValueError(
        "El guion esta vacio"
    )

if not tema:
    raise ValueError(
        "El tema esta vacio"
    )

with wave.open(str(AUDIO), "rb") as wav:
    duracion = (
        wav.getnframes()
        / wav.getframerate()
    )

if duracion <= 0:
    raise ValueError(
        "La narracion esta vacia"
    )


# ==========================================
# NORMALIZACION
# ==========================================

def normalizar(valor):
    valor = unicodedata.normalize(
        "NFD",
        valor.lower()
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
    texto = " " + normalizar(texto) + " "
    frase = " " + normalizar(frase) + " "

    return frase in texto


def limpiar_html(valor):
    return html.unescape(
        re.sub(
            r"<[^>]+>",
            " ",
            valor or ""
        )
    ).strip()


# ==========================================
# CATEGORIAS VISUALES CONTROLADAS
# ==========================================

# Cada categoria incluye:
# - palabras que permiten reconocer el tema
# - busquedas concretas en Wikimedia
# - evidencias exigidas en el titulo
#
# No se utilizan palabras genericas como
# "seguridad", "digital" o "riesgo" para
# seleccionar imagenes.


CATEGORIAS = [

    # -------- ALERTA BINARIA --------

    {
        "claves": [
            "reunion virtual",
            "reuniones virtuales",
            "videollamada",
            "videoconferencia",
            "video llamada",
            "video conferencia",
            "zoom meeting",
            "microsoft teams",
            "google meet"
        ],
        "busquedas": [
            "video conference webcam",
            "video conferencing",
            "video call computer"
        ],
        "evidencias": [
            "video conference",
            "videoconference",
            "video conferencing",
            "video call",
            "videocall",
            "videollamada",
            "webcam meeting"
        ]
    },

    {
        "claves": [
            "phishing",
            "correo falso",
            "correo fraudulento",
            "correo sospechoso"
        ],
        "busquedas": [
            "phishing email",
            "phishing attack"
        ],
        "evidencias": [
            "phishing",
            "fraudulent email"
        ]
    },

    {
        "claves": [
            "smishing",
            "sms falso",
            "sms fraudulento"
        ],
        "busquedas": [
            "smishing",
            "sms phishing"
        ],
        "evidencias": [
            "smishing",
            "sms phishing"
        ]
    },

    {
        "claves": [
            "codigo qr",
            "quishing",
            "qr fraudulento"
        ],
        "busquedas": [
            "QR code",
            "QR code scanning"
        ],
        "evidencias": [
            "qr code",
            "qr-code",
            "qrcode"
        ]
    },

    {
        "claves": [
            "contrasena",
            "contrasenas",
            "password",
            "gestor de claves"
        ],
        "busquedas": [
            "password manager",
            "password login"
        ],
        "evidencias": [
            "password manager",
            "password login",
            "password authentication"
        ]
    },

    {
        "claves": [
            "doble factor",
            "dos factores",
            "autenticacion",
            "verificacion en dos pasos",
            "2fa",
            "mfa"
        ],
        "busquedas": [
            "two factor authentication",
            "authenticator app"
        ],
        "evidencias": [
            "two factor authentication",
            "two-factor authentication",
            "authenticator app",
            "multi-factor authentication"
        ]
    },

    {
        "claves": [
            "wifi",
            "wi fi",
            "router",
            "red inalambrica"
        ],
        "busquedas": [
            "wifi router",
            "wireless router"
        ],
        "evidencias": [
            "wifi router",
            "wireless router",
            "wireless access point"
        ]
    },

    {
        "claves": [
            "ransomware"
        ],
        "busquedas": [
            "ransomware"
        ],
        "evidencias": [
            "ransomware"
        ]
    },

    {
        "claves": [
            "malware",
            "virus informatico",
            "software malicioso"
        ],
        "busquedas": [
            "computer malware",
            "malware"
        ],
        "evidencias": [
            "malware",
            "computer virus"
        ]
    },

    {
        "claves": [
            "vpn",
            "red privada virtual"
        ],
        "busquedas": [
            "virtual private network"
        ],
        "evidencias": [
            "virtual private network",
            "vpn"
        ]
    },

    {
        "claves": [
            "robo de identidad",
            "suplantacion de identidad"
        ],
        "busquedas": [
            "identity theft"
        ],
        "evidencias": [
            "identity theft"
        ]
    },

    {
        "claves": [
            "copia de seguridad",
            "backup"
        ],
        "busquedas": [
            "data backup",
            "backup hard drive"
        ],
        "evidencias": [
            "data backup",
            "backup drive",
            "backup storage"
        ]
    },

    {
        "claves": [
            "telefono movil",
            "smartphone",
            "aplicacion movil"
        ],
        "busquedas": [
            "smartphone mobile phone"
        ],
        "evidencias": [
            "smartphone",
            "mobile phone",
            "cell phone"
        ]
    },

    # -------- DATO NEBULAR --------

    {
        "claves": [
            "agujero negro",
            "agujeros negros"
        ],
        "busquedas": [
            "black hole astronomy",
            "black hole M87"
        ],
        "evidencias": [
            "black hole",
            "m87"
        ]
    },

    {
        "claves": [
            "galaxia",
            "galaxias",
            "via lactea",
            "andromeda"
        ],
        "busquedas": [
            "spiral galaxy",
            "Milky Way galaxy"
        ],
        "evidencias": [
            "galaxy",
            "milky way",
            "andromeda"
        ]
    },

    {
        "claves": [
            "luna",
            "lunar"
        ],
        "busquedas": [
            "moon lunar surface"
        ],
        "evidencias": [
            "moon",
            "lunar surface"
        ]
    },

    {
        "claves": [
            "sol",
            "superficie solar"
        ],
        "busquedas": [
            "sun solar surface"
        ],
        "evidencias": [
            "sun",
            "solar surface",
            "solar photosphere"
        ]
    },

    {
        "claves": [
            "cerebro"
        ],
        "busquedas": [
            "human brain anatomy"
        ],
        "evidencias": [
            "human brain",
            "brain anatomy"
        ]
    },

    {
        "claves": [
            "corazon"
        ],
        "busquedas": [
            "human heart anatomy"
        ],
        "evidencias": [
            "human heart",
            "heart anatomy"
        ]
    },

    {
        "claves": [
            "pupila",
            "iris",
            "ojo humano"
        ],
        "busquedas": [
            "human eye iris"
        ],
        "evidencias": [
            "human eye",
            "eye iris",
            "eye pupil"
        ]
    },

    {
        "claves": [
            "adn",
            "dna"
        ],
        "busquedas": [
            "DNA double helix"
        ],
        "evidencias": [
            "dna",
            "double helix"
        ]
    },

    {
        "claves": [
            "pulpo",
            "pulpos"
        ],
        "busquedas": [
            "octopus underwater"
        ],
        "evidencias": [
            "octopus"
        ]
    },

    {
        "claves": [
            "escorpion",
            "escorpiones",
            "alacran"
        ],
        "busquedas": [
            "scorpion arachnid"
        ],
        "evidencias": [
            "scorpion"
        ]
    },

    {
        "claves": [
            "volcan",
            "volcanes",
            "lava"
        ],
        "busquedas": [
            "volcano lava"
        ],
        "evidencias": [
            "volcano",
            "volcanic lava"
        ]
    },

    {
        "claves": [
            "terremoto",
            "terremotos"
        ],
        "busquedas": [
            "earthquake damage"
        ],
        "evidencias": [
            "earthquake"
        ]
    },

    {
        "claves": [
            "tornado",
            "tornados"
        ],
        "busquedas": [
            "tornado weather"
        ],
        "evidencias": [
            "tornado"
        ]
    },

    {
        "claves": [
            "aurora boreal",
            "auroras polares"
        ],
        "busquedas": [
            "aurora borealis"
        ],
        "evidencias": [
            "aurora borealis",
            "northern lights"
        ]
    },

    {
        "claves": [
            "telescopio",
            "telescopios"
        ],
        "busquedas": [
            "astronomical telescope"
        ],
        "evidencias": [
            "astronomical telescope",
            "space telescope",
            "telescope observatory"
        ]
    },

    {
        "claves": [
            "robot industrial",
            "robots industriales"
        ],
        "busquedas": [
            "industrial robot arm"
        ],
        "evidencias": [
            "industrial robot",
            "robot arm"
        ]
    },

    {
        "claves": [
            "microprocesador",
            "microprocesadores"
        ],
        "busquedas": [
            "microprocessor chip"
        ],
        "evidencias": [
            "microprocessor",
            "computer chip"
        ]
    }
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
    "cartoon"
]


# ==========================================
# RECONOCER CATEGORIA
# ==========================================

def detectar_categoria(tema):
    coincidencias = []

    for categoria in CATEGORIAS:
        claves = [
            clave
            for clave in categoria["claves"]
            if contiene_frase(tema, clave)
        ]

        if claves:
            puntuacion = max(
                len(normalizar(clave))
                for clave in claves
            )

            coincidencias.append(
                (puntuacion, categoria)
            )

    if not coincidencias:
        print(
            "AVISO: Tema sin categoria "
            "visual reconocida.",
            flush=True
        )

        return None

    coincidencias.sort(
        key=lambda x: x[0],
        reverse=True
    )

    categoria = coincidencias[0][1]

    print(
        "Categoria detectada:",
        categoria["busquedas"],
        flush=True
    )

    return categoria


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
            solicitud = urllib.request.Request(
                url,
                headers=headers
            )

            with urllib.request.urlopen(
                solicitud,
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
# LICENCIAS
# ==========================================

def licencia_valida(metadata):
    licencia = limpiar_html(
        metadata.get(
            "LicenseShortName", {}
        ).get("value", "")
    )

    clave = normalizar(
        licencia
    ).replace(" ", "")

    clave = clave.replace("-", "")

    permitida = (
        clave.startswith("cc0")
        or clave.startswith("ccby")
        or clave.startswith("publicdomain")
        or clave.startswith("pdold")
        or clave.startswith("pdus")
        or clave == "pd"
    )

    if permitida:
        return licencia

    return None


# ==========================================
# FILTRO DE RELEVANCIA
# ==========================================

def imagen_relevante(
    titulo,
    metadata,
    categoria
):
    nombre = titulo.replace(
        "File:", ""
    ).replace(
        "Archivo:", ""
    )

    nombre = urllib.parse.unquote(
        nombre
    ).replace("_", " ")

    descripcion = limpiar_html(
        metadata.get(
            "ImageDescription", {}
        ).get("value", "")
    )

    for bloqueo in BLOQUEOS:
        if contiene_frase(
            nombre,
            bloqueo
        ):
            return False

    # Es obligatorio que el nombre del
    # archivo contenga una evidencia
    # concreta de la categoria.
    coincide = any(
        contiene_frase(
            nombre,
            evidencia
        )
        for evidencia in categoria["evidencias"]
    )

    if not coincide:
        return False

    # La descripcion puede servir para
    # descartar resultados, pero nunca
    # para sustituir la evidencia del titulo.
    for bloqueo in [
        "coat of arms",
        "football club",
        "company logo",
        "national flag"
    ]:
        if contiene_frase(
            descripcion,
            bloqueo
        ):
            return False

    return True


# ==========================================
# BUSCAR Y DESCARGAR IMAGENES
# ==========================================

def buscar_imagenes(categoria):
    if categoria is None:
        CREDITOS.write_text(
            "Sin imagenes externas.",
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
        "Accept":
            "application/json,image/*"
    }

    candidatas = []
    vistos = set()

    print(
        "Busquedas principales:",
        categoria["busquedas"],
        flush=True
    )

    for busqueda in categoria["busquedas"]:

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
            "formatversion": 2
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

                if (
                    not titulo
                    or titulo in vistos
                ):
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
                    categoria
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
                    )
                })

                aceptadas += 1

            print(
                f"Busqueda: {busqueda}",
                f"Revisadas: {len(paginas)}",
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
                f"Archivo: {candidata['titulo']}\n"
                f"Autor: {candidata['autor']}\n"
                f"Licencia: {candidata['licencia']}\n"
                f"Licencia URL: "
                f"{candidata['licencia_url']}\n"
                f"Fuente: {candidata['fuente']}\n"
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
        else "Sin imagenes externas.",
        encoding="utf-8"
    )

    print(
        "TOTAL DE IMAGENES DESCARGADAS:",
        len(imagenes),
        flush=True
    )

    return imagenes


# ==========================================
# FUENTES
# ==========================================

def fuente(tamano):
    rutas = [
        "/usr/share/fonts/truetype/"
        "dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/"
        "liberation2/LiberationSans-Bold.ttf"
    ]

    for ruta in rutas:
        if Path(ruta).exists():
            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# ==========================================
# DIVIDIR TEXTO
# ==========================================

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
# FONDO ALTERNATIVO
# ==========================================

def crear_fondo_alternativo(tema):
    fondo = Image.new(
        "RGB",
        (ANCHO, ALTO_IMAGEN),
        "#142B45"
    )

    d = ImageDraw.Draw(
        fondo
    )

    # Elementos decorativos.
    for x in range(
        0,
        ANCHO,
        45
    ):
        d.line(
            (x, 0, x, ALTO_IMAGEN),
            fill="#1E3A5F",
            width=1
        )

    for y in range(
        0,
        ALTO_IMAGEN,
        45
    ):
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
        tema.upper(),
        d,
        font_tema,
        ANCHO - 110
    )

    # Evitar que los temas largos
    # se salgan del fondo.
    if len(lineas) > 5:
        font_tema = fuente(20)

        lineas = dividir_lineas(
            tema.upper(),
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

categoria = detectar_categoria(
    tema
)

imagenes = buscar_imagenes(
    categoria
)

if not imagenes:
    print(
        "AVISO: No hay fotografias "
        "suficientemente fiables.",
        flush=True
    )

    print(
        "Se utilizara un fondo tematico.",
        flush=True
    )

    imagenes = [
        crear_fondo_alternativo(tema)
    ]

fondos = []

for imagen in imagenes:
    fondos.append(
        recortar(
            imagen,
            ANCHO + 60,
            ALTO_IMAGEN + 60
        )
    )

print(
    "Total de fondos:",
    len(fondos),
    flush=True
)


# ==========================================
# PREPARAR SUBTITULOS Y MINIJUEGO
# ==========================================

palabras = texto.split()

juego = Minijuego(
    duracion
)

font_sub = fuente(27)
font_marca = fuente(17)


# ==========================================
# GENERAR FOTOGRAMA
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

    # Nombre del canal.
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

    # Subtitulos.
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

    # Minijuego en mitad inferior.
    juego_img = juego.dibujar(
        tiempo
    )

    pantalla.paste(
        juego_img,
        (0, ALTO_IMAGEN)
    )

    # Separador.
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
    str(SALIDA)
]

print(
    "Generando video...",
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
        "antes de terminar el video"
    )

finally:
    if proceso.stdin:
        try:
            proceso.stdin.close()
        except BrokenPipeError:
            pass

if proceso.wait() != 0:
    raise RuntimeError(
        "FFmpeg fallo al generar el video"
    )

print(
    "VIDEO GENERADO CORRECTAMENTE",
    flush=True
)

print(
    "Archivo:",
    SALIDA,
    flush=True
)

print(
    "Duracion:",
    round(duracion, 1),
    flush=True
)

print(
    "Imagenes:",
    len(fondos),
    flush=True
)
