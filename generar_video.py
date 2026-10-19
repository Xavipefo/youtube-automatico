
import io
import json
import math
import random
import re
import subprocess
import unicodedata
import urllib.parse
import urllib.request
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from minijuego import Minijuego


# ==========================================================
# CONFIGURACION
# ==========================================================

ANCHO = 540
ALTO = 960
FPS = 60

CAMBIO_IMAGEN = 5
MAX_IMAGENES = 8

GUION = Path("guiones/guion.txt")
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
# 1. DETECTAR EL TEMA DEL GUION
# ==========================================================

def normalizar(texto):
    texto = texto.lower()

    return "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caracter) != "Mn"
    )


def detectar_temas(texto):
    t = normalizar(texto)

    temas = {
        "agujero negro": [
            "black hole astronomy",
            "black hole accretion disk",
        ],
        "saturno": [
            "saturn planet",
            "saturn rings",
        ],
        "jupiter": [
            "jupiter planet",
            "jupiter great red spot",
        ],
        "marte": [
            "mars planet",
            "mars surface",
        ],
        "luna": [
            "moon lunar surface",
            "moon craters",
        ],
        "sol": [
            "sun solar surface",
            "solar flare",
        ],
        "galaxia": [
            "spiral galaxy",
            "galaxy astronomy",
        ],
        "nebulosa": [
            "nebula astronomy",
            "star forming nebula",
        ],
        "estrella": [
            "stars astronomy",
            "star cluster",
        ],
        "planeta": [
            "planet astronomy",
            "solar system planets",
        ],
        "asteroide": [
            "asteroid space",
            "asteroid surface",
        ],
        "cometa": [
            "comet astronomy",
            "comet space",
        ],
        "telescopio": [
            "space telescope",
            "astronomical observatory",
        ],
        "pulpo": [
            "octopus underwater",
            "octopus marine animal",
        ],
        "flamenco": [
            "flamingo bird",
            "flamingos wildlife",
        ],
        "delfin": [
            "dolphin underwater",
            "dolphins ocean",
        ],
        "tiburon": [
            "shark underwater",
            "shark ocean",
        ],
        "ballena": [
            "whale underwater",
            "whale ocean",
        ],
        "gato": [
            "domestic cat",
            "cat animal",
        ],
        "rayo": [
            "lightning storm",
            "lightning sky",
        ],
        "volcan": [
            "volcano eruption",
            "volcanic lava",
        ],
        "oceano": [
            "deep ocean",
            "ocean underwater",
        ],
        "arcoiris": [
            "rainbow sky",
            "rainbow landscape",
        ],
        "satelite": [
            "artificial satellite space",
            "satellite orbit earth",
        ],
        "barco": [
            "ship at sea",
            "ocean ship",
        ],
        "tierra": [
            "planet earth space",
            "earth NASA",
        ],
        "dinosaurio": [
            "dinosaur fossil",
            "dinosaur skeleton museum",
        ],
        "hormiga": [
            "ant insect macro",
            "ant colony",
        ],
        "abeja": [
            "bee insect macro",
            "honey bee",
        ],
        "cerebro": [
            "human brain anatomy",
            "brain neuroscience",
        ],
        "corazon": [
            "human heart anatomy",
            "heart organ",
        ],
        "adn": [
            "DNA molecule",
            "DNA double helix",
        ],
        "electricidad": [
            "electric discharge",
            "electricity science",
        ],
    }

    coincidencias = []

    for palabra, busquedas in temas.items():
        if palabra in t:
            coincidencias.extend(busquedas)

    if coincidencias:
        resultado = list(dict.fromkeys(coincidencias))

        print(
            "Temas detectados:",
            resultado,
            flush=True
        )

        return resultado[:4]

    # Si no reconoce un tema, intentar extraer
    # palabras relevantes del guion.
    excluidas = {
        "sobre", "porque", "cuando", "donde",
        "desde", "hasta", "entre", "aunque",
        "estos", "estas", "tiene", "tienen",
        "puede", "pueden", "muchos", "muchas",
        "sabias", "existe", "existen",
        "mundo", "cosas", "datos", "dato",
        "increible", "increibles",
        "nuestro", "nuestra", "algunos",
        "algunas", "estan", "estaba",
        "durante", "seguramente", "realmente",
        "imagina", "imaginar", "descubrieron",
        "cientificos", "ciencia", "podrias",
    }

    palabras = re.findall(
        r"[a-z]{5,}",
        t[:450]
    )

    candidatas = []

    for palabra in palabras:
        if palabra not in excluidas:
            if palabra not in candidatas:
                candidatas.append(palabra)

    if candidatas:
        return [
            f"{palabra} science"
            for palabra in candidatas[:3]
        ]

    return [
        "astronomy universe",
        "stars galaxy",
    ]


# ==========================================================
# 2. BUSCAR IMAGENES EN WIKIMEDIA COMMONS
# ==========================================================

def buscar_imagenes(temas):
    print(
        "Buscando imagenes para:",
        temas,
        flush=True
    )

    api = "https://commons.wikimedia.org/w/api.php"

    headers = {
        "User-Agent": (
            "DatoNebular/1.0 "
            "(automated educational video project)"
        )
    }

    candidatas = []
    archivos_vistos = set()

    for tema in temas:
        parametros = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {tema}",
            "gsrnamespace": 6,
            "gsrlimit": 50,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|mime",
            "iiurlwidth": 900,
            "format": "json",
            "formatversion": 2,
        }

        url = (
            api + "?" +
            urllib.parse.urlencode(parametros)
        )

        try:
            peticion = urllib.request.Request(
                url,
                headers=headers
            )

            with urllib.request.urlopen(
                peticion,
                timeout=25
            ) as respuesta:
                datos = json.load(respuesta)

            paginas = datos.get(
                "query", {}
            ).get("pages", [])

            for pagina in paginas:
                info_lista = pagina.get(
                    "imageinfo", []
                )

                if not info_lista:
                    continue

                info = info_lista[0]

                if info.get("mime") not in (
                    "image/jpeg",
                    "image/png"
                ):
                    continue

                metadata = info.get(
                    "extmetadata", {}
                )

                licencia = metadata.get(
                    "LicenseShortName", {}
                ).get("value", "").strip()

                licencia_normalizada = (
                    licencia.lower()
                )

                # Solo dominio publico o CC0.
                permitidas = {
                    "cc0",
                    "cc0 1.0",
                    "public domain",
                    "pd",
                    "pd-old",
                }

                if licencia_normalizada not in permitidas:
                    continue

                imagen_url = (
                    info.get("thumburl")
                    or info.get("url")
                )

                titulo = pagina.get(
                    "title", ""
                )

                if not imagen_url:
                    continue

                if titulo in archivos_vistos:
                    continue

                archivos_vistos.add(titulo)

                candidatas.append({
                    "url": imagen_url,
                    "titulo": titulo,
                    "licencia": licencia,
                    "fuente": info.get(
                        "descriptionurl", ""
                    ),
                })

            print(
                f"Busqueda '{tema}': "
                f"{len(paginas)} resultados revisados",
                flush=True
            )

        except Exception as error:
            print(
                "Error buscando",
                tema,
                ":",
                str(error),
                flush=True
            )

    # Seleccion aleatoria para variar entre videos.
    random.SystemRandom().shuffle(candidatas)

    imagenes = []
    creditos = []

    for candidata in candidatas:
        if len(imagenes) >= MAX_IMAGENES:
            break

        try:
            peticion = urllib.request.Request(
                candidata["url"],
                headers=headers
            )

            with urllib.request.urlopen(
                peticion,
                timeout=20
            ) as respuesta:
                contenido = respuesta.read(
                    8_000_001
                )

            if len(contenido) > 8_000_000:
                continue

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
                f"Licencia: {candidata['licencia']}\n"
                f"Fuente: {candidata['fuente']}\n"
            )

            print(
                f"Imagen {len(imagenes)} "
                f"descargada: {candidata['titulo']}",
                flush=True
            )

        except Exception as error:
            print(
                "Imagen descartada:",
                str(error),
                flush=True
            )

    CREDITOS.write_text(
        "\n".join(creditos)
        if creditos
        else "No se descargaron imagenes externas.",
        encoding="utf-8"
    )

    print(
        "Total de imagenes descargadas:",
        len(imagenes),
        flush=True
    )

    return imagenes


# ==========================================================
# 3. PREPARAR IMAGENES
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
# 4. CARGAR IMAGENES
# ==========================================================

temas = detectar_temas(texto)
imagenes = buscar_imagenes(temas)

if not imagenes:
    print(
        "AVISO: No se encontraron imagenes.",
        flush=True
    )

    print(
        "Usando fondo alternativo.",
        flush=True
    )

    imagenes = [
        Image.new(
            "RGB",
            (ANCHO, 480),
            "#142B45"
        )
    ]

# Preparar imagenes para el zoom.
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
# 5. GENERAR FOTOGRAMAS
# ==========================================================

def fotograma(tiempo):
    pantalla = Image.new(
        "RGB",
        (ANCHO, ALTO),
        "#0F172A"
    )

    # Elegir imagen segun el tiempo.
    numero_cambio = int(
        tiempo // CAMBIO_IMAGEN
    )

    # No volver a empezar desde la primera.
    indice = min(
        numero_cambio,
        len(fondos) - 1
    )

    fondo = fondos[indice]

    # Zoom suave dentro de cada escena.
    progreso_escena = (
        tiempo % CAMBIO_IMAGEN
    ) / CAMBIO_IMAGEN

    zoom = (
        1.0 + 0.07 * progreso_escena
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
        h - 480
    ) // 2

    superior = imagen_zoom.crop((
        izquierda,
        arriba,
        izquierda + ANCHO,
        arriba + 480
    ))

    # Oscurecer para mejorar legibilidad.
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

    # Marca del canal.
    d.rounded_rectangle(
        (140, 15, 400, 53),
        radius=15,
        fill="#0F172A"
    )

    d.text(
        (ANCHO // 2, 34),
        "DATO NEBULAR",
        font=font_marca,
        anchor="mm",
        fill="#67E8F9"
    )

    # Subtitulos.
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

    # Minijuego en mitad inferior.
    juego_img = juego.dibujar(
        tiempo
    )

    pantalla.paste(
        juego_img,
        (0, 480)
    )

    # Separador entre mitades.
    d = ImageDraw.Draw(pantalla)

    d.rectangle(
        (0, 475, ANCHO, 485),
        fill="#22D3EE"
    )

    return pantalla


# ==========================================================
# 6. GENERAR VIDEO CON FFMPEG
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
    "Generando video con imagenes dinamicas...",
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
