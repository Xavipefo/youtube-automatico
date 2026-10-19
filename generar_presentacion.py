
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TEMA = Path("guiones/tema_actual.txt")
GUION = Path("guiones/guion.txt")
TITULO = Path("guiones/titulo.txt")
MINIATURA = Path("videos/miniatura.jpg")

# Formato vertical para Shorts
ANCHO = 1080
ALTO = 1920

COLORES = [
    ((7, 14, 40), (15, 74, 125)),
    ((28, 9, 53), (110, 25, 104)),
    ((4, 39, 49), (7, 112, 116)),
    ((38, 12, 31), (142, 39, 58)),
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

    if tema.lower().startswith(
        ("por que ", "como ", "que ", "cual ")
    ):
        titulo = tema[0].upper() + tema[1:] + "?"
    else:
        titulo = "Descubre: " + tema

    if len(titulo) > 85:
        titulo = (
            titulo[:82].rsplit(" ", 1)[0].rstrip(" ,:")
            + "..."
        )

    return titulo


def generar_texto_miniatura(tema):
    palabras = limpiar(tema).split()

    ignorar = {
        "por", "que", "qué", "como", "cómo",
        "funcionan", "funciona", "se", "forman",
        "forma", "los", "las", "el", "la",
        "un", "una", "de", "del", "en",
        "es", "son"
    }

    relevantes = [
        palabra
        for palabra in palabras
        if palabra.lower() not in ignorar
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

        caja = dibujo.textbbox(
            (0, 0), prueba, font=tipografia
        )

        if caja[2] - caja[0] <= max_ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra

    if actual:
        lineas.append(actual)

    return lineas


def crear_miniatura(texto):
    color1, color2 = random.choice(COLORES)

    imagen = Image.new("RGB", (ANCHO, ALTO))
    dibujo = ImageDraw.Draw(imagen, "RGBA")

    # Fondo degradado vertical
    for y in range(ALTO):
        t = y / (ALTO - 1)

        color = tuple(
            int(color1[i] * (1 - t) + color2[i] * t)
            for i in range(3)
        )

        dibujo.line(
            (0, y, ANCHO, y),
            fill=color,
            width=1
        )

    # Estrellas decorativas
    for _ in range(130):
        x = random.randint(0, ANCHO)
        y = random.randint(0, ALTO)
        radio = random.randint(1, 4)

        dibujo.ellipse(
            (
                x - radio, y - radio,
                x + radio, y + radio
            ),
            fill=(255, 255, 255, random.randint(60, 180))
        )

    # Planeta decorativo
    dibujo.ellipse(
        (450, 300, 1150, 1000),
        fill=(35, 143, 215, 120),
        outline=(100, 220, 255, 220),
        width=15
    )

    dibujo.ellipse(
        (570, 430, 1030, 890),
        fill=(8, 20, 55, 190),
        outline=(255, 205, 65, 230),
        width=18
    )

    # Zona oscura para el texto
    dibujo.rounded_rectangle(
        (45, 980, 1035, 1500),
        radius=45,
        fill=(0, 0, 0, 190)
    )

    # Ajustar tamaño del titular
    tamano = 115

    while tamano >= 48:
        tipografia = fuente(tamano)

        lineas = ajustar_lineas(
            texto,
            dibujo,
            tipografia,
            860
        )

        if len(lineas) <= 4:
            break

        tamano -= 5

    altura_linea = tamano + 22
    altura_total = len(lineas) * altura_linea
    y = 1240 - altura_total // 2

    for linea in lineas:
        caja = dibujo.textbbox(
            (0, 0), linea, font=tipografia
        )

        ancho_texto = caja[2] - caja[0]
        x = (ANCHO - ancho_texto) // 2

        dibujo.text(
            (x, y),
            linea,
            font=tipografia,
            fill=(255, 255, 255, 255),
            stroke_width=7,
            stroke_fill=(0, 0, 0, 255)
        )

        y += altura_linea

    # Nombre del canal
    dibujo.rounded_rectangle(
        (90, 1640, 990, 1790),
        radius=35,
        fill=(0, 0, 0, 190)
    )

    nombre = "DATO NEBULAR"
    tipografia_nombre = fuente(65)

    caja = dibujo.textbbox(
        (0, 0), nombre, font=tipografia_nombre
    )

    x = (ANCHO - (caja[2] - caja[0])) // 2

    dibujo.text(
        (x, 1680),
        nombre,
        font=tipografia_nombre,
        fill=(255, 221, 75, 255)
    )

    MINIATURA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    imagen.save(
        MINIATURA,
        format="JPEG",
        quality=92,
        optimize=True
    )


def main():
    if not TEMA.is_file():
        raise FileNotFoundError(
            "Falta guiones/tema_actual.txt"
        )

    if not GUION.is_file():
        raise FileNotFoundError(
            "Falta guiones/guion.txt"
        )

    tema = limpiar(
        TEMA.read_text(encoding="utf-8")
    )

    guion = limpiar(
        GUION.read_text(encoding="utf-8")
    )

    if not tema or len(guion.split()) < 40:
        raise RuntimeError(
            "Tema o guion no valido."
        )

    titulo = generar_titulo(tema)
    texto_miniatura = generar_texto_miniatura(tema)

    TITULO.write_text(
        titulo,
        encoding="utf-8"
    )

    crear_miniatura(texto_miniatura)

    print("Titulo generado:", titulo)
    print("Texto miniatura:", texto_miniatura)
    print("Miniatura creada:", MINIATURA)
    print("Resolucion:", ANCHO, "x", ALTO)


if __name__ == "__main__":
    main()
