
import io
import json
import math
import re
import subprocess
import urllib.parse
import urllib.request
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from minijuego import Minijuego

ANCHO = 540
ALTO = 960
FPS = 15

GUION = Path("guiones/guion.txt")
AUDIO = Path("audio/narracion.wav")
SALIDA = Path("videos/short.mp4")

SALIDA.parent.mkdir(parents=True, exist_ok=True)

texto = GUION.read_text(encoding="utf-8").strip()

if not texto:
    raise ValueError("El guion esta vacio")

with wave.open(str(AUDIO), "rb") as wav:
    duracion = wav.getnframes() / wav.getframerate()

if duracion <= 0:
    raise ValueError("Audio sin duracion")

# Detectar un tema para buscar imagenes
def detectar_tema(texto):
    t = texto.lower()
    temas = {
        "pulpo": "Octopus",
        "corazones": "Octopus",
        "agujero negro": "Black hole",
        "cielo": "Blue sky",
        "flamenco": "Flamingo bird",
        "rayo": "Lightning",
        "barco": "Ship",
        "satelite": "Satellite",
        "satélite": "Satellite",
        "luna": "Moon",
        "gato": "Cat",
        "arcoiris": "Rainbow",
        "arcoíris": "Rainbow",
    }
    for palabra, busqueda in temas.items():
        if palabra in t:
            return busqueda
    return "Astronomy"

def buscar_imagen(tema):
    api = "https://commons.wikimedia.org/w/api.php"
    parametros = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {tema}",
        "gsrnamespace": 6,
        "gsrlimit": 12,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime",
        "iiurlwidth": 1000,
        "format": "json",
    }

    url = api + "?" + urllib.parse.urlencode(parametros)
    headers = {
        "User-Agent": "DatoNebularBot/1.0 (educational video)"
    }

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as r:
            datos = json.load(r)

        paginas = datos.get("query", {}).get("pages", {})

        for pagina in paginas.values():
            info = pagina.get("imageinfo", [{}])[0]
            if info.get("mime") not in (
                "image/jpeg", "image/png"
            ):
                continue

            meta = info.get("extmetadata", {})
            licencia = meta.get(
                "LicenseShortName", {}
            ).get("value", "")

            # Usar solo licencias de dominio publico
            # o CC0 en esta primera version.
            if licencia not in (
                "CC0", "Public domain", "PD"
            ):
                continue

            imagen_url = info.get("thumburl") or info.get("url")
            if not imagen_url:
                continue

            req_img = urllib.request.Request(
                imagen_url, headers=headers
            )
            with urllib.request.urlopen(
                req_img, timeout=25
            ) as r:
                contenido = r.read(8_000_001)

            if len(contenido) > 8_000_000:
                continue

            imagen = Image.open(
                io.BytesIO(contenido)
            ).convert("RGB")

            Path("videos/creditos.txt").write_text(
                f"Archivo: {pagina.get('title')}\n"
                f"Licencia declarada: {licencia}\n"
                f"Pagina: {info.get('descriptionurl', '')}\n",
                encoding="utf-8"
            )
            return imagen

    except Exception as e:
        print("No se pudo descargar imagen:", e)

    return None

def recortar(imagen, ancho, alto):
    iw, ih = imagen.size
    escala = max(ancho / iw, alto / ih)
    nw = math.ceil(iw * escala)
    nh = math.ceil(ih * escala)
    imagen = imagen.resize(
        (nw, nh), Image.Resampling.LANCZOS
    )
    izquierda = (nw - ancho) // 2
    arriba = (nh - alto) // 2
    return imagen.crop((
        izquierda, arriba,
        izquierda + ancho, arriba + alto
    ))

def fuente(tamano):
    ruta = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(ruta, tamano)

def dividir_lineas(texto, dibujo, font, ancho):
    lineas = []
    actual = ""
    for palabra in texto.split():
        prueba = (actual + " " + palabra).strip()
        if dibujo.textbbox((0, 0), prueba, font=font)[2] > ancho:
            if actual:
                lineas.append(actual)
            actual = palabra
        else:
            actual = prueba
    if actual:
        lineas.append(actual)
    return lineas

tema = detectar_tema(texto)
print("Tema visual:", tema)
imagen = buscar_imagen(tema)

if imagen is not None:
    fondo = recortar(imagen, ANCHO, 480)
else:
    fondo = Image.new("RGB", (ANCHO, 480), "#142B45")

palabras = texto.split()
juego = Minijuego(duracion)

font_titulo = fuente(26)
font_sub = fuente(27)
font_marca = fuente(17)

# Crear un fotograma
def fotograma(tiempo):
    pantalla = Image.new(
        "RGB", (ANCHO, ALTO), "#0F172A"
    )
    pantalla.paste(fondo, (0, 0))

    # Oscurecer ligeramente la imagen superior
    capa = Image.new("RGB", (ANCHO, 480), "#07101E")
    superior = Image.blend(
        pantalla.crop((0, 0, ANCHO, 480)),
        capa,
        0.35
    )
    pantalla.paste(superior, (0, 0))

    d = ImageDraw.Draw(pantalla)

    d.rounded_rectangle(
        (140, 15, 400, 53),
        radius=15,
        fill="#0F172A"
    )
    d.text(
        (ANCHO//2, 34),
        "DATO NEBULAR",
        font=font_marca,
        anchor="mm",
        fill="#67E8F9"
    )

    # Subtitulos aproximados por grupos de 5 palabras
    indice = min(
        len(palabras) - 1,
        int((tiempo / duracion) * len(palabras))
    )
    inicio = (indice // 5) * 5
    frase = " ".join(palabras[inicio:inicio+5])

    lineas = dividir_lineas(
        frase, d, font_sub, ANCHO - 65
    )

    alto_linea = 39
    y = 390 - len(lineas) * alto_linea

    for linea in lineas:
        d.text(
            (ANCHO//2, y),
            linea,
            font=font_sub,
            anchor="mt",
            fill="#FFFFFF",
            stroke_width=3,
            stroke_fill="#000000"
        )
        y += alto_linea

    # Separador entre las dos mitades
    d.rectangle(
        (0, 475, ANCHO, 485),
        fill="#22D3EE"
    )

    # Minijuego inferior
    juego_img = juego.dibujar(tiempo)
    pantalla.paste(juego_img, (0, 480))

    return pantalla

# Enviar fotogramas directamente a FFmpeg
comando = [
    "ffmpeg", "-y",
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
    "-preset", "ultrafast",
    "-crf", "25",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "128k",
    "-t", str(duracion),
    "-movflags", "+faststart",
    str(SALIDA)
]

print("Generando Short con minijuego...")

proceso = subprocess.Popen(
    comando,
    stdin=subprocess.PIPE
)

try:
    total = math.ceil(duracion * FPS)
    for i in range(total):
        imagen_frame = fotograma(i / FPS)
        proceso.stdin.write(imagen_frame.tobytes())
except BrokenPipeError:
    raise RuntimeError("FFmpeg dejo de recibir fotogramas")
finally:
    if proceso.stdin:
        proceso.stdin.close()

if proceso.wait() != 0:
    raise RuntimeError("FFmpeg fallo al generar el video")

print("Video generado:", SALIDA)
print("Duracion:", round(duracion, 1), "segundos")
print("Resolucion:", ANCHO, "x", ALTO)
