
import random
import re
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEMA = Path("guiones/tema_actual.txt")
GUION = Path("guiones/guion.txt")
TITULO = Path("guiones/titulo.txt")
MINIATURA = Path("videos/miniatura.jpg")

ANCHO, ALTO = 1280, 720

COLORES = [
    ((8, 16, 48), (18, 74, 116)),
    ((28, 10, 55), (112, 29, 106)),
    ((5, 42, 53), (8, 119, 117)),
    ((35, 14, 28), (148, 45, 54)),
]

FUENTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def fuente(tamano):
    for ruta in FUENTES:
        if Path(ruta).exists():
            return ImageFont.truetype(ruta, tamano)
    return ImageFont.load_default()


def limpiar(texto):
    return re.sub(r"\s+", " ", texto).strip()


def generar_titulo(tema):
    tema = limpiar(tema).rstrip(".!?")

    # Mantener la pregunta cientifica original.
    if tema.lower().startswith(("por que ", "como ", "que ", "cual ")):
        titulo = tema[0].upper() + tema[1:]
        titulo = titulo.rstrip("?!") + "?"
    else:
        titulo = "Descubre: " + tema

    # Evitar titulos demasiado largos.
    if len(titulo) > 85:
        titulo = titulo[:82].rsplit(" ", 1)[0].rstrip(" ,:") + "..."

    return titulo


def generar_texto_miniatura(tema):
    palabras = limpiar(tema).split()

    # Eliminar palabras introductorias.
    inicio = {
        "por", "que", "qué", "como", "cómo",
        "funcionan", "funciona", "se", "forman",
        "forma", "los", "las", "el", "la",
        "un", "una", "de", "del"
    }

    relevantes = [
        palabra for palabra in palabras
        if palabra.lower() not in inicio
    ]

    texto = " ".join(relevantes[:5])

    if not texto:
        texto = "DATO INCREÍBLE"

    return texto.upper().rstrip(".,!?")


def ajustar_lineas(texto, dibujo, tipografia, max_ancho):
    palabras = texto.split()
    lineas = []
    actual = ""

    for palabra in palabras:
        prueba = (actual + " " + palabra).strip()
        caja = dibujo.textbbox((0, 0), prueba, font=tipografia)

        if caja[2] - caja[0] <= max_ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra

    if actual:
        lineas.append(actual)

    return lineas


def crear_miniatura(texto, tema):
    color1, color2 = random.choice(COLORES)

    imagen = Image.new("RGB", (ANCHO, ALTO))
    pixeles = imagen.load()

    # Fondo degradado.
    for y in range(ALTO):
        t = y / max(1, ALTO - 1)
        color = tuple(
            int(color1[i] * (1 - t) + color2[i] * t)
            for i in range(3)
        )
        for x in range(ANCHO):
            pixeles[x, y] = color

    dibujo = ImageDraw.Draw(imagen, "RGBA")

    # Elementos decorativos con aspecto espacial.
    for _ in range(85):
        x = random.randint(0, ANCHO)
        y = random.randint(0, ALTO)
        radio = random.randint(1, 4)
        dibujo.ellipse(
            (x-radio, y-radio, x+radio, y+radio),
            fill=(255, 255, 255, random.randint(60, 180))
        )

    dibujo.ellipse(
        (770, 40, 1320, 590),
        fill=(50, 175, 235, 75),
        outline=(115, 230, 255, 180),
        width=10
    )

    dibujo.ellipse(
        (870, 130, 1240, 500),
        fill=(8, 20, 55, 160),
        outline=(255, 211, 78, 220),
        width=14
    )

    # Franja inferior.
    dibujo.rounded_rectangle(
        (55, 575, 1225, 690),
        radius=26,
        fill=(0, 0, 0, 175)
    )

    dibujo.text(
        (85, 603),
        "DATO NEBULAR",
        font=fuente(52),
        fill=(255, 224, 83, 255),
        stroke_width=1,
        stroke_fill=(0, 0, 0, 255)
    )

    dibujo.text(
        (850, 617),
        "CIENCIA EN 1 MIN",
        font=fuente(24),
        fill=(255, 255, 255, 255)
    )

    # Titular grande.
    tamano = 96

    while tamano >= 46:
        tipografia = fuente(tamano)
        lineas = ajustar_lineas(
            texto, dibujo, tipografia, 1070
        )

        if len(lineas) <= 3:
            break

        tamano -= 6

    altura_linea = tamano + 18
    y = max(105, 340 - len(lineas) * altura_linea // 2)

    for linea in lineas:
        dibujo.text(
            (82, y),
            linea,
            font=tipografia,
            fill=(255, 255, 255, 255),
            stroke_width=7,
            stroke_fill=(0, 0, 0, 255)
        )
        y += altura_linea

    MINIATURA.parent.mkdir(parents=True, exist_ok=True)
    imagen.save(
        MINIATURA,
        format="JPEG",
        quality=92,
        optimize=True
    )


def main():
    if not TEMA.is_file():
        raise FileNotFoundError("Falta guiones/tema_actual.txt")

    if not GUION.is_file():
        raise FileNotFoundError("Falta guiones/guion.txt")

    tema = limpiar(TEMA.read_text(encoding="utf-8"))
    guion = limpiar(GUION.read_text(encoding="utf-8"))

    if not tema or len(guion.split()) < 40:
        raise RuntimeError("Tema o guion no valido.")

    titulo = generar_titulo(tema)
    texto_miniatura = generar_texto_miniatura(tema)

    TITULO.write_text(titulo, encoding="utf-8")
    crear_miniatura(texto_miniatura, tema)

    print("Titulo generado:", titulo)
    print("Texto miniatura:", texto_miniatura)
    print("Miniatura creada:", MINIATURA)


if __name__ == "__main__":
    main()
