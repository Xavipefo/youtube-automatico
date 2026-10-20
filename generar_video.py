
import io
import json
import math
import random
import os
import time
import html
import re
import subprocess
import unicodedata
import urllib.parse
import urllib.request
import urllib.error
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from minijuego import Minijuego


# ==========================================================
# 1. CONFIGURACION
# ==========================================================

ANCHO = 540
ALTO = 960
FPS = 60

CAMBIO_IMAGEN = 4
MAX_IMAGENES = 12
MAX_RESULTADOS = 100

CANAL = os.environ.get("CANAL", "dato_nebular")

if CANAL not in ("dato_nebular", "alerta_binaria"):
    raise ValueError(f"Canal no valido: {CANAL}")

NOMBRE_CANAL = {
    "dato_nebular": "DATO NEBULAR",
    "alerta_binaria": "ALERTA BINARIA"
}[CANAL]

GUION = Path("guiones/guion.txt")
TEMA_ACTUAL = Path("guiones/tema_actual.txt")
AUDIO = Path("audio/narracion.wav")
SALIDA = Path("videos/short.mp4")
CREDITOS = Path("videos/creditos.txt")

SALIDA.parent.mkdir(parents=True, exist_ok=True)

texto = GUION.read_text(encoding="utf-8").strip()

if not texto:
    raise ValueError("El guion esta vacio")

with wave.open(str(AUDIO), "rb") as wav:
    duracion = wav.getnframes() / wav.getframerate()

if duracion <= 0:
    raise ValueError("El audio esta vacio")


# ==========================================================
# 2. IDENTIFICAR EL TEMA
# ==========================================================

def normalizar(valor):
    valor = valor.lower()

    return "".join(
        c
        for c in unicodedata.normalize("NFD", valor)
        if unicodedata.category(c) != "Mn"
    )


def extraer_concepto(tema):
    tema = normalizar(tema.strip().strip("¿?!. "))

    patrones = [
        r"^que tiene de sorprendente\s+",
        r"^como se estudia\s+",
        r"^como funciona\s+",
    ]

    for patron in patrones:
        tema = re.sub(patron, "", tema)

    tema = re.sub(
        r"^(el|la|los|las|un|una)\s+",
        "",
        tema
    )

    return tema.strip()


TRADUCCIONES = {
    "pupila": "human eye pupil",
    "parpadeo": "human eye blinking",
    "percepcion del color": "human eye iris",
    "melanina": "human skin melanin",
    "ojos": "human eyes",
    "oido interno": "inner ear anatomy",
    "cerebro": "human brain",
    "corazon": "human heart anatomy",
    "pulmones": "human lungs anatomy",
    "piel": "human skin",
    "lagrimas": "human tears",
    "papilas gustativas": "human tongue",
    "huesos": "human skeleton",
    "dientes": "human teeth",
    "globulos rojos": "red blood cells",
    "globulos blancos": "white blood cells",
    "plaquetas": "blood platelets",
    "adn": "DNA double helix",
    "estructura del adn": "DNA double helix",

    "sol": "sun solar surface",
    "luna": "moon lunar surface",
    "tierra": "earth planet NASA",
    "jupiter": "jupiter planet",
    "saturno": "saturn planet",
    "urano": "uranus planet",
    "neptuno": "neptune planet",
    "pluton": "pluto dwarf planet",
    "mercurio": "mercury planet",
    "venus": "venus planet",
    "andromeda": "andromeda galaxy",
    "via lactea": "milky way galaxy",
    "agujeros negros": "black hole",
    "primera imagen de un agujero negro": "black hole M87",
    "nebulosas": "nebula astronomy",
    "supernovas": "supernova remnant",
    "estrellas de neutrones": "neutron star",
    "galaxias espirales": "spiral galaxy",
    "eclipses solares": "solar eclipse",
    "eclipses lunares": "lunar eclipse",
    "auroras polares": "aurora borealis",
    "meteoritos": "meteorite",
    "asteroides": "asteroid",
    "telescopio james webb": "James Webb Space Telescope",
    "telescopio hubble": "Hubble Space Telescope",
    "telescopios": "telescope",
    "radiotelescopios": "radio telescope",
    "satelites artificiales": "artificial satellite",
    "estacion espacial internacional": "International Space Station",

    "pulpos": "octopus",
    "orcas": "orca killer whale",
    "delfines": "dolphin",
    "tiburones": "shark",
    "cachalotes": "sperm whale",
    "pinguinos": "penguin",
    "abejas": "honey bee",
    "hormigas": "ant insect",
    "gatos": "domestic cat",
    "perros": "domestic dog",
    "zorros": "red fox",
    "lobos": "wolf",
    "elefantes": "elephant",
    "cocodrilos": "crocodile",
    "camaleones": "chameleon",
    "geckos": "gecko",
    "colibries": "hummingbird",
    "buhos": "owl",
    "cuervos": "crow bird",
    "medusas": "jellyfish",
    "tardigrados": "tardigrade",
    "escorpiones": "scorpion arachnid",
    "escorpion": "scorpion arachnid",
    "alacranes": "scorpion arachnid",

    "volcanes": "volcano",
    "lava": "volcanic lava",
    "terremotos": "earthquake",
    "tsunamis": "tsunami",
    "tornados": "tornado",
    "huracanes": "hurricane",
    "rayos": "lightning",
    "arcoiris": "rainbow",
    "nieve": "snow",
    "granizo": "hail",
    "lluvia": "rain",
    "hielo": "ice",
    "icebergs": "iceberg",
    "fosiles": "fossil",
    "placas tectonicas": "tectonic plates",

    "gps": "GPS satellite navigation",
    "drones": "quadcopter drone",
    "coches electricos": "electric car",
    "paneles solares": "solar panels",
    "aerogeneradores": "wind turbine",
    "microprocesadores": "microprocessor chip",
    "circuitos": "electronic circuit board",
    "transistores": "transistor electronics",
    "fibra optica": "optical fiber",
    "robots industriales": "industrial robot",
    "impresion 3d": "3D printing",
    "pantallas oled": "OLED display",
    "rayos x": "X ray radiography",
    "microscopios": "microscope",
    "cristales": "crystal mineral",
    "diamantes": "diamond mineral",
    "grafeno": "graphene",
    "tabla periodica": "periodic table",
    "fotosintesis": "photosynthesis plant",

    # Ciberseguridad
    "phishing": "phishing cybersecurity",
    "malware": "malware computer security",
    "ransomware": "ransomware cybersecurity",
    "contraseñas": "password cybersecurity",
    "contrasenas": "password cybersecurity",
    "autenticacion de dos factores": "two factor authentication",
    "redes wifi": "wifi router cybersecurity",
    "vpn": "virtual private network",
    "hackers": "computer hacker cybersecurity",
    "ingenieria social": "social engineering cybersecurity",
    "robo de identidad": "identity theft cybersecurity",
    "estafas digitales": "online scam cybersecurity",
}


def preparar_busquedas():
    if not TEMA_ACTUAL.is_file():
        raise FileNotFoundError(
            "No existe guiones/tema_actual.txt"
        )

    tema = TEMA_ACTUAL.read_text(
        encoding="utf-8"
    ).strip()

    if not tema:
        raise ValueError("El tema actual esta vacio")

    concepto = extraer_concepto(tema)

    traduccion = TRADUCCIONES.get(concepto)

    busquedas = []

    if traduccion:
        busquedas.append(traduccion)

    busquedas.append(concepto)

    if "escorpion" in concepto or "alacran" in concepto:
        busquedas.extend([
            "scorpion",
            "Scorpiones",
            "scorpion animal"
        ])

    busquedas = list(dict.fromkeys(busquedas))

    print("Tema seleccionado:", tema, flush=True)
    print("Concepto:", concepto, flush=True)
    print("Busquedas principales:", busquedas, flush=True)

    return tema, concepto, busquedas


# ==========================================================
# 3. FILTRAR IMAGENES
# ==========================================================

def palabras_clave(busqueda):
    excluidas = {
        "the", "and", "with", "from",
        "para", "sobre", "como",
        "los", "las", "del",
        "una", "unos", "unas",
        "por", "human", "science",
        "scientific", "image", "photo",
        "planet", "space", "anatomy",
        "surface", "animal"
    }

    palabras = re.findall(
        r"[a-z0-9]+",
        normalizar(busqueda)
    )

    return {
        palabra
        for palabra in palabras
        if len(palabra) >= 3
        and palabra not in excluidas
    }


def titulo_relevante(titulo, busquedas):
    nombre = normalizar(
        urllib.parse.unquote(titulo)
    )

    bloqueadas = (
        "escudo",
        "shield",
        "logo",
        "logotipo",
        "emblem",
        "badge",
        "football",
        "futbol",
        "club",
        "coat of arms",
        "heraldry",
        "bandera",
        "flag",
        "icon",
        "symbol",
        "team",
        "mascot"
    )

    if any(palabra in nombre for palabra in bloqueadas):
        return False

    tokens = set(
        re.findall(r"[a-z0-9]+", nombre)
    )

    for busqueda in busquedas:
        claves = palabras_clave(busqueda)

        if claves and claves.intersection(tokens):
            return True

    return False


# ==========================================================
# 4. BUSCAR IMAGENES EN WIKIMEDIA COMMONS
# ==========================================================

def generar_busquedas(temas):
    busquedas = []

    for tema in temas:
        busquedas.append(tema)

        if len(tema.split()) == 1:
            busquedas.append(
                f'intitle:"{tema}"'
            )

    return list(dict.fromkeys(busquedas))


def descargar_url(
    url,
    headers,
    timeout=25,
    max_bytes=None
):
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
                    if max_bytes
                    else -1
                )

            if max_bytes and len(contenido) > max_bytes:
                raise ValueError(
                    "Archivo demasiado grande"
                )

            return contenido

        except urllib.error.HTTPError as error:
            if (
                error.code not in (
                    429, 500, 502, 503, 504
                )
                or intento == 2
            ):
                raise

            pausa = min(
                12,
                3 * (intento + 1)
            )

            print(
                f"HTTP {error.code}; "
                f"reintentando en {pausa}s",
                flush=True
            )

            time.sleep(pausa)

        except (
            TimeoutError,
            urllib.error.URLError
        ):
            if intento == 2:
                raise

            time.sleep(
                2 * (intento + 1)
            )


def buscar_imagenes(temas, concepto):
    print(
        "Buscando imagenes del tema:",
        concepto,
        flush=True
    )

    api = "https://commons.wikimedia.org/w/api.php"

    headers = {
        "User-Agent": (
            "DatoNebularAlertaBinaria/2.0 "
            "(educational video project)"
        ),
        "Accept": (
            "application/json,image/*;q=0.9,"
            "*/*;q=0.5"
        )
    }

    busquedas = generar_busquedas(temas)

    print(
        "Numero de busquedas:",
        len(busquedas),
        flush=True
    )

    candidatas = []
    archivos_vistos = set()

    licencias_permitidas = (
        "cc0",
        "public domain",
        "pd",
        "cc-by",
        "cc by"
    )

    for busqueda in busquedas:
        parametros = {
            "action": "query",
            "generator": "search",
            "gsrsearch": busqueda,
            "gsrnamespace": 6,
            "gsrlimit": MAX_RESULTADOS,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|mime",
            "iiurlwidth": 900,
            "format": "json",
            "formatversion": 2
        }

        url = (
            api + "?" +
            urllib.parse.urlencode(parametros)
        )

        try:
            datos = json.loads(
                descargar_url(
                    url,
                    headers
                ).decode("utf-8")
            )

            paginas = datos.get(
                "query", {}
            ).get("pages", [])

            aceptadas = 0

            for pagina in paginas:
                informacion = pagina.get(
                    "imageinfo", []
                )

                if not informacion:
                    continue

                info = informacion[0]

                if info.get("mime") not in (
                    "image/jpeg",
                    "image/png",
                    "image/webp"
                ):
                    continue

                metadata = info.get(
                    "extmetadata", {}
                )

                licencia = metadata.get(
                    "LicenseShortName", {}
                ).get("value", "").strip()

                if not licencia.lower().startswith(
                    licencias_permitidas
                ):
                    continue

                titulo = pagina.get(
                    "title", ""
                )

                imagen_url = (
                    info.get("thumburl")
                    or info.get("url")
                )

                if not titulo or not imagen_url:
                    continue

                if titulo in archivos_vistos:
                    continue

                if not titulo_relevante(
                    titulo,
                    temas
                ):
                    continue

                archivos_vistos.add(titulo)

                autor = metadata.get(
                    "Artist", {}
                ).get("value", "")

                autor = re.sub(
                    r"<[^>]+>",
                    " ",
                    autor
                )

                autor = html.unescape(
                    autor
                ).strip()

                candidatas.append({
                    "url": imagen_url,
                    "titulo": titulo,
                    "licencia": licencia,
                    "autor": autor,
                    "fuente": info.get(
                        "descriptionurl", ""
                    ),
                    "licencia_url": metadata.get(
                        "LicenseUrl", {}
                    ).get("value", "")
                })

                aceptadas += 1

            print(
                f"Busqueda: {busqueda}",
                flush=True
            )

            print(
                f"Resultados revisados: {len(paginas)}",
                flush=True
            )

            print(
                f"Candidatos nuevos: {aceptadas}",
                flush=True
            )

        except Exception as error:
            print(
                f"Error buscando '{busqueda}': {error}",
                flush=True
            )

        if len(candidatas) >= MAX_IMAGENES * 4:
            break

        time.sleep(0.6)

    print(
        "Total de candidatos:",
        len(candidatas),
        flush=True
    )

    random.SystemRandom().shuffle(candidatas)

    imagenes = []
    creditos = []

    for candidata in candidatas:
        if len(imagenes) >= MAX_IMAGENES:
            break

        try:
            contenido = descargar_url(
                candidata["url"],
                headers,
                timeout=25,
                max_bytes=8_000_000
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

        time.sleep(0.35)

    CREDITOS.write_text(
        "\n".join(creditos)
        if creditos
        else "No se descargaron imagenes externas.",
        encoding="utf-8"
    )

    print(
        "TOTAL DE IMAGENES DESCARGADAS:",
        len(imagenes),
        flush=True
    )

    return imagenes


# ==========================================================
# 5. PREPARAR IMAGENES
# ==========================================================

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


def fuente(tamano):
    ruta = (
        "/usr/share/fonts/truetype/dejavu/"
        "DejaVuSans-Bold.ttf"
    )

    return ImageFont.truetype(
        ruta,
        tamano
    )


def dividir_lineas(texto, dibujo, font, ancho):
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


# ==========================================================
# 6. CARGAR IMAGENES DEL TEMA
# ==========================================================

tema_seleccionado, concepto, temas = preparar_busquedas()

imagenes = buscar_imagenes(
    temas,
    concepto
)

if not imagenes:
    print(
        "AVISO: No se encontraron imagenes.",
        flush=True
    )

    print(
        "Usando fondo alternativo.",
        flush=True
    )

    fondo_alternativo = Image.new(
        "RGB",
        (ANCHO, 480),
        "#142B45"
    )

    dibujo_fondo = ImageDraw.Draw(
        fondo_alternativo
    )

    font_tema = fuente(27)

    lineas_tema = dividir_lineas(
        concepto.upper(),
        dibujo_fondo,
        font_tema,
        ANCHO - 65
    )

    alto_total = len(lineas_tema) * 40

    for numero, linea in enumerate(lineas_tema):
        dibujo_fondo.text(
            (
                ANCHO // 2,
                230 - alto_total // 2 + numero * 40
            ),
            linea,
            font=font_tema,
            anchor="mt",
            fill="#67E8F9"
        )

    imagenes = [fondo_alternativo]


# Preparar imagenes para zoom
fondos = []

for imagen in imagenes:
    fondo = recortar(
        imagen,
        ANCHO + 60,
        480 + 60
    )

    fondos.append(fondo)

print(
    "Total de fondos:",
    len(fondos),
    flush=True
)

palabras = texto.split()
juego = Minijuego(duracion)

font_sub = fuente(27)
font_marca = fuente(17)


# ==========================================================
# 7. GENERAR FOTOGRAMAS
# ==========================================================

def fotograma(tiempo):
    pantalla = Image.new(
        "RGB",
        (ANCHO, ALTO),
        "#0F172A"
    )

    numero_cambio = int(
        tiempo // CAMBIO_IMAGEN
    )

    # Alternar imagenes cada 4 segundos.
    indice = numero_cambio % len(fondos)

    fondo = fondos[indice]

    # Zoom suave
    progreso_escena = (
        tiempo % CAMBIO_IMAGEN
    ) / CAMBIO_IMAGEN

    zoom = (
        1.0 + 0.07 * progreso_escena
    )

    w = int(fondo.width * zoom)
    h = int(fondo.height * zoom)

    imagen_zoom = fondo.resize(
        (w, h),
        Image.Resampling.BILINEAR
    )

    izquierda = (w - ANCHO) // 2
    arriba = (h - 480) // 2

    superior = imagen_zoom.crop((
        izquierda,
        arriba,
        izquierda + ANCHO,
        arriba + 480
    ))

    capa = Image.new(
        "RGB",
        (ANCHO, 480),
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

    d = ImageDraw.Draw(pantalla)

    # Nombre del canal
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

    # Subtitulos
    indice_palabra = min(
        len(palabras) - 1,
        int(
            (tiempo / duracion)
            * len(palabras)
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

    y = (
        390 - len(lineas) * alto_linea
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

    # Minijuego en la mitad inferior
    juego_img = juego.dibujar(tiempo)

    pantalla.paste(
        juego_img,
        (0, 480)
    )

    # Separador
    d = ImageDraw.Draw(pantalla)

    d.rectangle(
        (0, 475, ANCHO, 485),
        fill="#22D3EE"
    )

    return pantalla


# ==========================================================
# 8. GENERAR VIDEO CON FFMPEG
# ==========================================================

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
    "Generando video con imagenes del tema...",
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

        imagen_frame = fotograma(tiempo)

        proceso.stdin.write(
            imagen_frame.tobytes()
        )

finally:
    if proceso.stdin:
        proceso.stdin.close()

if proceso.wait() != 0:
    raise RuntimeError(
        "FFmpeg fallo al generar el video"
    )

print(
    "VIDEO GENERADO CORRECTAMENTE",
    flush=True
)

print("Archivo:", SALIDA)
print("Duracion:", round(duracion, 1))
print("Imagenes:", len(fondos))
