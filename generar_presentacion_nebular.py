"""Títulos y miniaturas de Dato Nebular."""

import argparse
import hashlib
import json
import math
import random
import re
import subprocess
import unicodedata

from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


# ==========================================
# CONFIGURACION
# ==========================================

BASE = Path(__file__).resolve().parent

CARPETA = BASE / "guiones"
VIDEOS = BASE / "videos"

MODELO = BASE / "modelo.gguf"
LLAMA = BASE / "llama.cpp/build/bin/llama-cli"

ANCHO = 1080
ALTO = 1920

VACIAS = set(
    """
    a al de del el la los las lo un una unos unas
    y o en por para como que qué cual cuál cuando
    donde se es son con sus su si este esta estos
    estas muy tiene tienen hace hacen funciona
    funcionan forman formacion estudiar produce
    producen estudio estudia estudian sorprendente
    saber porque ciencia científico científica
    """.split()
)

PROHIBIDAS = (
    "no vas a creer",
    "nadie te cuenta",
    "la verdad oculta",
    "esto lo cambia todo",
    "te dejara sin palabras",
    "secreto revelado",
    "100%",
    "garantizado",
    "infalible",
    "suscribete",
    "dato nebular",
    "titulo final",
    "titulo_final",
    "instrucciones",
    "loading model",
    "truncated",
    "llama.cpp",
    "como modelo de lenguaje",
)


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        texto.casefold()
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


# ==========================================
# PALABRAS CLAVE
# ==========================================

def palabras_clave(texto):

    return {
        palabra
        for palabra in normalizar(texto).split()
        if len(palabra) >= 4
        and palabra not in VACIAS
    }


def coincide(palabra, conjunto):

    return any(
        palabra == p
        or (
            len(palabra) >= 6
            and len(p) >= 6
            and palabra[:5] == p[:5]
        )
        for p in conjunto
    )


# ==========================================
# LIMPIAR TITULOS
# ==========================================

def limpiar_titulo(texto):

    texto = re.sub(
        r"\s+",
        " ",
        texto
    ).strip().strip('"“”«»')

    texto = re.sub(
        r"^(?:\d+[).:-]|[-*])\s*",
        "",
        texto
    ).strip()

    texto = re.sub(
        r"^(?:T[IÍ]TULO(?:_FINAL)?|OPCI[OÓ]N\s*\d+)\s*:\s*",
        "",
        texto,
        flags=re.I
    )

    return texto.strip().strip('"“”«»')


# ==========================================
# VALIDAR TITULOS
# ==========================================

def valido(titulo, tema, guion):

    if not 16 <= len(titulo) <= 70:
        return False

    if "\n" in titulo:
        return False

    if titulo.endswith(("...", "…", ":")):
        return False

    if any(
        caracter in titulo
        for caracter in "<>\n{}#*"
    ):
        return False

    if titulo.count("¿") != titulo.count("?"):
        return False

    if titulo.count("¡") != titulo.count("!"):
        return False

    texto = normalizar(titulo)

    if any(
        prohibida in texto
        for prohibida in PROHIBIDAS
    ):
        return False

    claves_tema = palabras_clave(tema)
    claves_titulo = palabras_clave(titulo)

    if claves_tema:

        if not any(
            coincide(palabra, claves_tema)
            for palabra in claves_titulo
        ):
            return False

    # Evitar cifras que no aparezcan
    # en el contenido original.

    numeros = re.findall(
        r"\b\d+(?:[.,]\d+)?\b",
        titulo
    )

    if any(
        numero not in (tema + " " + guion)
        for numero in numeros
    ):
        return False

    return True


# ==========================================
# TITULO DE RESPALDO
# ==========================================

def respaldo(tema):

    original = re.sub(
        r"\s+",
        " ",
        tema
    ).strip(" ¿?!¡.")

    original = re.sub(
        r"(?i)^qu[eé] tiene de sorprendente los ",
        "Qué tienen de especial los ",
        original
    )

    original = re.sub(
        r"(?i)^qu[eé] tiene de sorprendente las ",
        "Qué tienen de especial las ",
        original
    )

    texto = normalizar(original)

    prefijos = (
        ("por que ", "¿Por qué "),
        ("como ", "¿Cómo "),
        ("que ", "¿Qué "),
        ("cual ", "¿Cuál "),
    )

    for comienzo, salida in prefijos:

        if texto.startswith(comienzo):

            original = (
                salida
                + original[len(comienzo):].strip(" ?")
                + "?"
            )

            break

    else:

        original = (
            original[:1].upper()
            + original[1:]
        )

    if len(original) > 70:

        cortado = (
            original[:68]
            .rsplit(" ", 1)[0]
            .strip(" .,;:¿?!")
        )

        original = cortado + (
            "?"
            if original.startswith("¿")
            else ""
        )

    return (
        original
        or "Una curiosidad científica explicada"
    )


# ==========================================
# GENERAR CANDIDATOS CON QWEN3 4B
# ==========================================

def obtener_candidatos(tema, guion):

    if not (
        MODELO.is_file()
        and LLAMA.is_file()
    ):

        print(
            "IA no disponible para títulos. "
            "Utilizando título de respaldo."
        )

        return []

    prompt = (
        "Eres editor de un canal de divulgación "
        "científica en español. "

        "Propón EXACTAMENTE 3 títulos para "
        "un YouTube Short basado en el guion. "

        "Los títulos deben ser concretos, "
        "fieles al vídeo y fáciles de leer. "

        "Longitud preferida entre 30 y 58 "
        "caracteres, máximo 70. "

        "No inventes datos, peligros, cifras, "
        "hechos ni promesas. "

        "Cada título debe mencionar un "
        "concepto del tema original. "

        "No utilices hashtags, emojis, "
        "el nombre del canal ni clickbait engañoso. "

        "No añadas introducciones "
        "ni explicaciones. "

        "Devuelve SOLO tres líneas con "
        "este formato exacto: "
        "'1. ...', '2. ...', '3. ...'.\n"

        f"TEMA: {tema}\n"

        f"GUION: {guion[:1300]}\n"

        "TÍTULOS:\n"
    )

    comando = [
        str(LLAMA),

        "-m", str(MODELO),

        "-p", prompt,

        "-n", "180",

        "-c", "4096",

        "--temp", "0.45",

        "--no-display-prompt",

        "--simple-io",

        "--no-show-timings",
    ]

    try:

        respuesta = subprocess.run(
            comando,
            cwd=BASE,
            text=True,
            capture_output=True,
            check=False,
            timeout=200
        )

        if respuesta.returncode:

            raise RuntimeError(
                respuesta.stderr[-300:]
            )

        texto = re.sub(
            r"<think>.*?</think>",
            "",
            respuesta.stdout,
            flags=re.I | re.S
        )

        if (
            "<think>" in texto
            or "Loading model" in texto
        ):

            raise ValueError(
                "Salida del modelo incompleta"
            )

        lineas = []

        for linea in texto.splitlines():

            if re.match(
                r"^\s*[123][.)]\s+",
                linea
            ):

                lineas.append(
                    limpiar_titulo(linea)
                )

        return lineas[:3]

    except (
        OSError,
        ValueError,
        subprocess.TimeoutExpired,
        RuntimeError
    ) as error:

        print(
            "No se pudo obtener el título "
            f"de IA: {error}"
        )

        return []


# ==========================================
# SELECCIONAR EL MEJOR TITULO
# ==========================================

def elegir_titulo(tema, guion):

    opciones = obtener_candidatos(
        tema,
        guion
    )

    aprobadas = []

    for titulo in opciones:

        if not valido(
            titulo,
            tema,
            guion
        ):
            continue

        longitud = len(titulo)

        puntuacion = (
            100
            - abs(longitud - 48) * 0.7
        )

        if titulo.startswith("¿"):
            puntuacion += 1

        if ":" in titulo:
            puntuacion -= 2

        aprobadas.append(
            (puntuacion, titulo)
        )

    if aprobadas:

        mejor = sorted(
            aprobadas,
            reverse=True
        )[0][1]

        return (
            mejor,
            opciones,
            "ia_validada"
        )

    return (
        respaldo(tema),
        opciones,
        "respaldo_tema"
    )


# ==========================================
# CATEGORIAS DE MINIATURAS
# ==========================================

CATEGORIAS = {

    "ESPACIO": (
        "galaxia",
        "universo",
        "estrella",
        "planeta",
        "luna",
        "solar",
        "agujer",
        "cosmos",
        "marte",
        "saturno",
        "gravedad",
        "telescopio",
        "orbita",
        "espacial",
        "espacio",
        "nebulosa",
        "exoplaneta",
        "cuantic",
    ),

    "VIDA": (
        "cerebro",
        "neurona",
        "adn",
        "celula",
        "corazon",
        "sangre",
        "pulmon",
        "organismo",
        "genetica",
        "virus",
        "bacteria",
        "memoria",
    ),

    "NATURALEZA": (
        "volcan",
        "oceano",
        "animal",
        "terremoto",
        "selva",
        "glaciar",
        "bosque",
        "tornado",
        "huracan",
        "especie",
        "tiburon",
        "pulpo",
    ),
}


PALETAS = {

    "ESPACIO": (
        (8, 15, 38),
        (15, 70, 124),
        (96, 225, 255),
    ),

    "VIDA": (
        (9, 28, 33),
        (19, 98, 84),
        (116, 247, 197),
    ),

    "NATURALEZA": (
        (10, 28, 37),
        (37, 100, 113),
        (151, 235, 156),
    ),

    "CIENCIA": (
        (23, 15, 46),
        (93, 46, 103),
        (244, 197, 110),
    ),
}


# ==========================================
# CLASIFICAR TEMA VISUALMENTE
# ==========================================

def categoria(tema):

    texto = normalizar(tema)

    for nombre, palabras in CATEGORIAS.items():

        if any(
            palabra in texto
            for palabra in palabras
        ):

            return nombre

    return "CIENCIA"


# ==========================================
# CARGAR TIPOGRAFIA
# ==========================================

def font(tamano):

    rutas = (
        "/usr/share/fonts/truetype/"
        "dejavu/DejaVuSans-Bold.ttf",

        "/usr/share/fonts/truetype/"
        "liberation2/LiberationSans-Bold.ttf",
    )

    for ruta in rutas:

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# ==========================================
# TEXTO DE MINIATURA
# ==========================================

def texto_miniatura(tema):

    texto = re.sub(
        r"[¿?!.:,;]",
        " ",
        tema
    )

    tokens = texto.split()

    palabras = [
        palabra
        for palabra in tokens
        if normalizar(palabra) not in VACIAS
    ]

    if not palabras:
        palabras = tokens

    return (
        " ".join(palabras[:4])
        .upper()[:42]
        .strip()
        or "CIENCIA"
    )


# ==========================================
# DIVIDIR TEXTO EN LINEAS
# ==========================================

def wrap(
    texto,
    dibujo,
    tipografia,
    ancho
):

    filas = []
    actual = ""

    for palabra in texto.split():

        prueba = (
            actual + " " + palabra
        ).strip()

        caja = dibujo.textbbox(
            (0, 0),
            prueba,
            font=tipografia
        )

        if (
            caja[2] - caja[0] > ancho
            and actual
        ):

            filas.append(actual)
            actual = palabra

        else:

            actual = prueba

    if actual:
        filas.append(actual)

    return filas


# ==========================================
# DIBUJAR MINIATURA CIENTIFICA
# ==========================================

def dibujar_portada(tema):

    cat = categoria(tema)

    arriba, abajo, acento = PALETAS[cat]

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO),
        arriba
    )

    dibujo = ImageDraw.Draw(
        imagen
    )

    # ======================================
    # FONDO DEGRADADO
    # ======================================

    for y in range(ALTO):

        k = y / (ALTO - 1)

        color = tuple(
            round(
                arriba[i] * (1 - k)
                + abajo[i] * k
            )
            for i in range(3)
        )

        dibujo.line(
            (0, y, ANCHO, y),
            fill=color
        )

    # ======================================
    # PARTICULAS DECORATIVAS
    # ======================================

    semilla = int.from_bytes(
        hashlib.sha256(
            tema.encode("utf-8")
        ).digest()[:8],
        "big"
    )

    rng = random.Random(semilla)

    for _ in range(110):

        x = rng.randrange(ANCHO)

        y = rng.randrange(
            100,
            1200
        )

        radio = rng.randint(
            1,
            3
        )

        color = tuple(
            min(
                255,
                int(valor * 0.48 + 65)
            )
            for valor in acento
        )

        dibujo.ellipse(
            (
                x-radio,
                y-radio,
                x+radio,
                y+radio
            ),
            fill=color
        )

    # ======================================
    # ILUSTRACION CENTRAL
    # ======================================

    cx = 540
    cy = 710

    if cat == "ESPACIO":

        for radio in (
            235,
            315,
            390
        ):

            dibujo.ellipse(
                (
                    cx-radio,
                    cy-radio*0.55,
                    cx+radio,
                    cy+radio*0.55
                ),
                outline=acento,
                width=7
            )

        dibujo.ellipse(
            (
                cx-145,
                cy-145,
                cx+145,
                cy+145
            ),
            fill=(6, 13, 25),
            outline=acento,
            width=18
        )

        dibujo.arc(
            (
                cx-210,
                cy-210,
                cx+210,
                cy+210
            ),
            230,
            350,
            fill=(255, 210, 115),
            width=22
        )

    elif cat == "VIDA":

        for y in range(
            390,
            1040,
            24
        ):

            fase = (
                y - 390
            ) / 65

            x1 = cx + int(
                175 * math.sin(fase)
            )

            x2 = cx - int(
                175 * math.sin(fase)
            )

            dibujo.line(
                (x1, y, x2, y),
                fill=acento,
                width=7
            )

            dibujo.ellipse(
                (
                    x1-13,
                    y-13,
                    x1+13,
                    y+13
                ),
                fill=(238, 255, 255)
            )

            dibujo.ellipse(
                (
                    x2-13,
                    y-13,
                    x2+13,
                    y+13
                ),
                fill=acento
            )

    elif cat == "NATURALEZA":

        dibujo.ellipse(
            (680, 405, 900, 625),
            fill=(254, 217, 115)
        )

        dibujo.polygon(
            [
                (80, 1030),
                (360, 475),
                (680, 1030)
            ],
            fill=(26, 92, 106),
            outline=acento
        )

        dibujo.polygon(
            [
                (390, 1030),
                (710, 570),
                (1020, 1030)
            ],
            fill=(27, 118, 121),
            outline=acento
        )

    else:

        for radio in (
            110,
            220,
            310
        ):

            dibujo.ellipse(
                (
                    cx-radio,
                    cy-radio,
                    cx+radio,
                    cy+radio
                ),
                outline=acento,
                width=5
            )

        dibujo.line(
            (
                cx-360,
                cy,
                cx+360,
                cy
            ),
            fill=acento,
            width=10
        )

        dibujo.line(
            (
                cx,
                cy-360,
                cx,
                cy+360
            ),
            fill=acento,
            width=10
        )

    # ======================================
    # RECUADRO PRINCIPAL
    # ======================================

    dibujo.rounded_rectangle(
        (
            70,
            1170,
            1010,
            1630
        ),
        radius=43,
        fill=(6, 18, 32)
    )

    texto = texto_miniatura(
        tema
    )

    tamano = 115

    while tamano >= 48:

        tipografia = font(
            tamano
        )

        filas = wrap(
            texto,
            dibujo,
            tipografia,
            840
        )

        if (
            len(filas) <= 3
            and all(
                dibujo.textbbox(
                    (0, 0),
                    fila,
                    font=tipografia
                )[2] <= 840
                for fila in filas
            )
        ):
            break

        tamano -= 5

    salto = tamano + 24

    y = (
        1400
        - len(filas) * salto / 2
    )

    for fila in filas:

        dibujo.text(
            (540, int(y)),
            fila,
            font=tipografia,
            anchor="mt",
            fill=(255, 255, 255),
            stroke_width=3,
            stroke_fill=(0, 0, 0)
        )

        y += salto

    # ======================================
    # IDENTIDAD DEL CANAL
    # ======================================

    dibujo.text(
        (540, 180),
        "DATO NEBULAR",
        font=font(62),
        anchor="mm",
        fill=acento
    )

    dibujo.text(
        (540, 1700),
        cat + " · CURIOSIDADES",
        font=font(34),
        anchor="mm",
        fill=(241, 242, 244)
    )

    # ======================================
    # GUARDAR MINIATURA
    # ======================================

    ruta = (
        VIDEOS / "miniatura.jpg"
    )

    imagen.save(
        ruta,
        "JPEG",
        quality=84,
        optimize=True
    )

    return (
        cat,
        texto,
        ruta
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=["dato_nebular"],
        required=True
    )

    parser.parse_args()

    # ======================================
    # LEER GUION Y TEMA
    # ======================================

    tema = (
        CARPETA / "tema_actual.txt"
    ).read_text(
        encoding="utf-8"
    ).strip()

    guion = (
        CARPETA / "guion.txt"
    ).read_text(
        encoding="utf-8"
    ).strip()

    if (
        not tema
        or len(guion.split()) < 40
    ):

        raise ValueError(
            "Faltan tema o guion válido"
        )

    CARPETA.mkdir(
        parents=True,
        exist_ok=True
    )

    VIDEOS.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # GENERAR TITULO
    # ======================================

    titulo, candidatos, origen = (
        elegir_titulo(
            tema,
            guion
        )
    )

    if not 12 <= len(titulo) <= 100:

        raise ValueError(
            "Título no válido para YouTube"
        )

    (
        CARPETA / "titulo.txt"
    ).write_text(
        titulo + "\n",
        encoding="utf-8"
    )

    # ======================================
    # GENERAR MINIATURA
    # ======================================

    categoria_usada, portada, ruta = (
        dibujar_portada(tema)
    )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    informe = {

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "tema": tema,

        "titulo": titulo,

        "candidatos_ia": candidatos,

        "seleccion": origen,

        "categoria_portada": categoria_usada,

        "texto_portada": portada,

        "miniatura": "videos/miniatura.jpg",
    }

    (
        CARPETA / "informe_presentacion.json"
    ).write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        "Título:",
        titulo
    )

    print(
        "Origen:",
        origen
    )

    print(
        "Miniatura:",
        ruta
    )

    print(
        "Categoría:",
        categoria_usada
    )


if __name__ == "__main__":
    main()
