
import argparse
import random
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ==========================================
# CONFIGURACION GENERAL
# ==========================================

RAIZ = Path(__file__).resolve().parent
TEMA = RAIZ / "guiones/tema_actual.txt"
GUION = RAIZ / "guiones/guion.txt"
TITULO = RAIZ / "guiones/titulo.txt"
MINIATURA = RAIZ / "videos/miniatura.jpg"

ANCHO, ALTO = 1080, 1920

FUENTES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

CANALES = {
    "dato_nebular": {
        "nombre": "DATO NEBULAR",
        "enfoque": "divulgación científica",
        "estilo": "espacio",
        "colores": [
            ((7, 14, 40), (15, 74, 125)),
            ((28, 9, 53), (110, 25, 104)),
            ((4, 39, 49), (7, 112, 116)),
            ((38, 12, 31), (142, 39, 58)),
        ],
        "acento": (255, 221, 75, 255),
        "respaldo": "La ciencia detrás de ",
        "miniatura_respaldo": "DATO INCREÍBLE",
    },
    "alerta_binaria": {
        "nombre": "ALERTA BINARIA",
        "enfoque": "ciberseguridad y protección digital",
        "estilo": "digital",
        "colores": [
            ((3, 13, 20), (4, 54, 54)),
            ((5, 12, 29), (10, 49, 64)),
            ((10, 13, 25), (20, 52, 48)),
        ],
        "acento": (74, 255, 161, 255),
        "respaldo": "Alerta digital: ",
        "miniatura_respaldo": "ALERTA DIGITAL",
    },
}


# ==========================================
# FUNCIONES GENERALES
# ==========================================

def limpiar(texto):
    return re.sub(r"\s+", " ", texto).strip()


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        texto.casefold(),
    )

    return "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


def fuente(tamano):
    for ruta in FUENTES:
        if Path(ruta).is_file():
            return ImageFont.truetype(ruta, tamano)

    return ImageFont.load_default()


def buscar_modelo():
    candidatos = [
        RAIZ / "modelo.gguf",
        RAIZ / "modelos/modelo.gguf",
        RAIZ / "models/modelo.gguf",
    ]

    for ruta in candidatos:
        if ruta.is_file():
            return ruta

    for carpeta in [
        RAIZ / "modelos",
        RAIZ / "models",
        RAIZ,
    ]:
        if carpeta.is_dir():
            modelos = sorted(
                carpeta.glob("*.gguf")
            )

            if modelos:
                return modelos[0]

    return None


def buscar_llama():
    candidatos = [
        RAIZ / "llama.cpp/build/bin/llama-cli",
        RAIZ / "llama.cpp/build/bin/llama-completion",
    ]

    for ruta in candidatos:
        if ruta.is_file():
            return str(ruta.resolve())

    for nombre in [
        "llama-cli",
        "llama-completion",
    ]:
        encontrado = shutil.which(nombre)

        if encontrado:
            return encontrado

    return None


# ==========================================
# TITULOS GENERALES (ALERTA BINARIA)
# ==========================================

def titulo_respaldo(tema, config):
    tema = limpiar(tema).rstrip(".!?")
    normalizado = normalizar(tema)

    if normalizado.startswith("por que "):
        titulo = "¿Por qué " + tema[8:] + "?"

    elif normalizado.startswith("como "):
        titulo = "¿Cómo " + tema[5:] + "?"

    elif normalizado.startswith("que "):
        titulo = "¿Qué " + tema[4:] + "?"

    elif normalizado.startswith("cual "):
        titulo = "¿Cuál " + tema[5:] + "?"

    else:
        titulo = (
            config["respaldo"]
            + tema.lower()
        )

    if len(titulo) > 65:
        titulo = (
            titulo[:62].rsplit(" ", 1)[0]
            + "..."
        )

    return titulo


def validar_titulo(titulo, tema):
    titulo = limpiar(titulo).strip('"“”')

    if not 12 <= len(titulo) <= 65:
        return False

    if not re.search(
        r"[a-záéíóúñ]",
        titulo,
        re.IGNORECASE,
    ):
        return False

    texto = normalizar(titulo)

    prohibidos = [
        "eres un experto",
        "tu tarea es",
        "instrucciones",
        "tema obligatorio",
        "titulo_final",
        "guion:",
        "prompt",
        "llama.cpp",
        "youtube short",
        "dato nebular",
        "alerta binaria",
        "como modelo",
        "no incluyas",
        "devuelve",
        "genera un",
        "loading",
        "error",
        "reglas obligatorias",
        "texto generado",
        "respuesta:",
        "aqui tienes",
    ]

    if any(
        frase in texto
        for frase in prohibidos
    ):
        return False

    if any(
        simbolo in titulo
        for simbolo in [
            "<", ">", "{", "}", "#", "*"
        ]
    ):
        return False

    if titulo.endswith(":"):
        return False

    if re.search(
        r"\b(100%|garantizado|infalible)\b",
        texto,
        re.IGNORECASE,
    ):
        return False

    return True


def generar_titulo(tema, guion, config):
    """
    Generador anterior:
    se mantiene para Alerta Binaria.
    """

    modelo = buscar_modelo()
    ejecutable = buscar_llama()

    respaldo = titulo_respaldo(
        tema,
        config,
    )

    if modelo is None or ejecutable is None:
        print(
            "AVISO: IA no disponible. "
            "Usando título de respaldo."
        )

        return respaldo

    prompt = f"""
/no_think

Genera un único título en español para un vídeo corto.

Tema: {tema}

Contenido del vídeo:
{guion[:1800]}

El título debe:
- Tener entre 12 y 65 caracteres.
- Representar fielmente el contenido del vídeo.
- Ser claro, natural y atractivo.
- Evitar afirmaciones no demostradas.
- Evitar exageraciones y promesas absolutas.
- No incluir hashtags ni nombres de canales.
- No copiar estas instrucciones.

Devuelve únicamente una línea con este formato:
TITULO_FINAL: título
"""

    try:
        comando = [
            ejecutable,
            "-m",
            str(modelo.resolve()),
            "-p",
            prompt,
            "-n",
            "120",
            "-c",
            "4096",
            "--temp",
            "0.35",
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings",
        ]

        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )

        if resultado.returncode != 0:
            raise RuntimeError(
                resultado.stderr[-1000:]
            )

        texto = re.sub(
            r"<think>.*?</think>",
            "",
            resultado.stdout,
            flags=(
                re.DOTALL
                | re.IGNORECASE
            ),
        )

        if re.search(
            r"<think>",
            texto,
            re.IGNORECASE,
        ):
            raise ValueError(
                "La IA devolvió razonamiento incompleto"
            )

        coincidencias = re.findall(
            r"(?im)^\s*TITULO_FINAL\s*:\s*(.+?)\s*$",
            texto,
        )

        if len(coincidencias) != 1:
            raise ValueError(
                "La IA no devolvió un único título"
            )

        titulo = (
            coincidencias[0]
            .strip()
            .strip('"“”')
        )

        if not validar_titulo(
            titulo,
            tema,
        ):
            raise ValueError(
                "El título no supera la validación"
            )

        print(
            "Título generado con IA:",
            titulo,
        )

        return titulo

    except Exception as error:
        print(
            "AVISO: Título de IA rechazado:",
            error,
        )

        print(
            "Usando título de respaldo:",
            respaldo,
        )

        return respaldo


# ==========================================
# TITULOS MEJORADOS PARA DATO NEBULAR
# ==========================================

PALABRAS_GENERICAS = {
    "como", "porque", "que", "cual",
    "cuando", "donde", "por",
    "funciona", "funcionan",
    "estudia", "estudian",
    "forma", "forman",
    "tiene", "tienen",
    "puede", "pueden",
    "hace", "hacen",
    "sorprendente", "sorprendentes",
    "los", "las", "del", "para",
    "una", "unos", "unas", "con",
    "sobre", "desde", "entre",
    "esto", "esta", "este", "estan",
    "cada", "mismo", "misma",
    "ciencia", "cientifico",
    "cientifica", "increible",
    "dato", "datos", "realmente",
    "sabemos", "saber", "secreto",
    "secretos", "descubre", "todo",
    "todos", "todas", "mas",
    "muy", "tan",
}


def palabras_clave(texto):
    tokens = re.findall(
        r"[a-z0-9]+",
        normalizar(texto),
    )

    siglas = {
        "sol", "adn", "arn", "gps", "dns"
    }

    return {
        token
        for token in tokens
        if (
            len(token) >= 4
            or token in siglas
        )
        and token not in PALABRAS_GENERICAS
    }


def mismo_asunto(titulo, tema):
    """
    Filtro básico de coincidencia.

    No sustituye una revisión
    científica del contenido.
    """

    asunto = palabras_clave(tema)
    titulo_palabras = palabras_clave(titulo)

    if not asunto:
        return True

    for a in asunto:
        for b in titulo_palabras:
            if (
                a == b
                or (
                    len(a) >= 6
                    and len(b) >= 6
                    and a[:5] == b[:5]
                )
            ):
                return True

    return False


# ==========================================
# TITULO DE RESPALDO DATO NEBULAR
# ==========================================

def titulo_respaldo_nebular(tema):
    """
    Genera un título completo desde
    el tema original.

    No corta palabras ni añade
    puntos suspensivos.
    """

    tema = limpiar(tema).strip(
        "¿?¡! ."
    )

    normalizado = normalizar(tema)

    if normalizado.startswith("por que "):
        return (
            "¿Por qué "
            + tema[8:]
            + "?"
        )

    if normalizado.startswith("como "):
        return (
            "¿Cómo "
            + tema[5:]
            + "?"
        )

    if normalizado.startswith("que "):
        return (
            "¿Qué "
            + tema[4:]
            + "?"
        )

    if normalizado.startswith("cual "):
        return (
            "¿Cuál "
            + tema[5:]
            + "?"
        )

    if tema:
        return tema[0].upper() + tema[1:]

    return "Curiosidad científica"


# ==========================================
# VALIDACION DATO NEBULAR
# ==========================================

def validar_titulo_nebular(
    titulo,
    tema,
):
    titulo = limpiar(titulo).strip(
        '"“”'
    )

    # Validacion general

    if not validar_titulo(
        titulo,
        tema,
    ):
        return False

    # Rechazar titulos cortados

    if (
        "..." in titulo
        or "…" in titulo
    ):
        return False

    # Evitar signos incorrectos

    if titulo.count("?") > 1:
        return False

    if titulo.count("!") > 1:
        return False

    if (
        titulo.startswith("¿")
        != titulo.endswith("?")
    ):
        return False

    if (
        titulo.startswith("¡")
        != titulo.endswith("!")
    ):
        return False

    texto = normalizar(titulo)

    # ======================================
    # EVITAR CLICKBAIT ENGAÑOSO
    # ======================================

    publicidad = [
        "no vas a creer",
        "nadie te cuenta",
        "te dejara sin palabras",
        "la verdad oculta",
        "impactante verdad",
        "garantizado",
        "infalible",
        "no creerás",
        "100%",
    ]

    if any(
        frase in texto
        for frase in publicidad
    ):
        return False

    # ======================================
    # DETECTAR ERRORES GRAMATICALES
    # ======================================

    errores = [
        r"\b(?:funciona|estudia|forma|produce|tiene)\s+(?:los|las|unos|unas)\b",
        r"\b(?:funcionan|estudian|forman|producen|tienen)\s+(?:el|la|un|una)\b",
        r"\bse\s+(?:estudia|forma|produce)\s+(?:los|las)\b",
        r"\bse\s+(?:estudian|forman|producen)\s+(?:el|la)\b",
        r"\bque tiene de sorprendente (?:los|las)\b",
        r"\bque tienen de sorprendente (?:el|la)\b",
    ]

    for patron in errores:
        if re.search(
            patron,
            texto,
        ):
            return False

    # ======================================
    # COMPROBAR RELACION CON EL TEMA
    # ======================================

    return mismo_asunto(
        titulo,
        tema,
    )


# ==========================================
# GENERAR TITULO CON IA - DATO NEBULAR
# ==========================================

def generar_titulo_dato_nebular(
    tema,
    guion,
):
    respaldo = titulo_respaldo_nebular(
        tema
    )

    modelo = buscar_modelo()
    ejecutable = buscar_llama()

    if modelo is None or ejecutable is None:
        print(
            "AVISO: IA no disponible. "
            "Título de respaldo:",
            respaldo,
        )

        return respaldo

    # ======================================
    # PROMPT PARA QWEN3
    # ======================================

    prompt = f"""/no_think
Eres un editor profesional de divulgación científica en español.

Crea UN título de YouTube Shorts para este contenido.

TEMA: {tema}

GUION:
{guion[:1500]}

REQUISITOS:
- Entre 25 y 60 caracteres preferentemente; máximo 65.
- Debe representar algo que se explica realmente en el guion.
- Debe mencionar al menos un concepto importante del tema original.
- Despierta curiosidad de manera específica, sin exagerar ni mentir.
- Usa español de España, gramática correcta y signos ¿? si es pregunta.
- No inventes cifras ni prometas información ausente del guion.
- Evita frases genéricas, puntos suspensivos y títulos incompletos.
- No incluyas hashtags, emojis, indicaciones ni el nombre del canal.
- No copies el prompt ni añadas explicaciones.

Devuelve exclusivamente una línea así:
TITULO_FINAL: Tu título aquí
"""

    try:
        # ==================================
        # EJECUTAR QWEN3
        # ==================================

        comando = [
            ejecutable,
            "-m",
            str(modelo.resolve()),
            "-p",
            prompt,
            "-n",
            "110",
            "-c",
            "4096",
            "--temp",
            "0.30",
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings",
        ]

        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )

        if resultado.returncode != 0:
            raise RuntimeError(
                resultado.stderr[-1000:]
            )

        # ==================================
        # LIMPIAR RESPUESTA
        # ==================================

        texto = re.sub(
            r"<think>.*?</think>",
            "",
            resultado.stdout,
            flags=(
                re.DOTALL
                | re.IGNORECASE
            ),
        )

        if re.search(
            r"</?think>",
            texto,
            re.IGNORECASE,
        ):
            raise ValueError(
                "Qwen3 devolvió razonamiento incompleto"
            )

        # ==================================
        # EXTRAER TITULO
        # ==================================

        coincidencias = re.findall(
            r"(?im)^\s*TITULO_FINAL\s*:\s*(.+?)\s*$",
            texto,
        )

        if len(coincidencias) != 1:
            raise ValueError(
                "No se ha identificado "
                "un único título"
            )

        titulo = limpiar(
            coincidencias[0]
        ).strip('"“”')

        # ==================================
        # VALIDAR TITULO
        # ==================================

        if not validar_titulo_nebular(
            titulo,
            tema,
        ):
            raise ValueError(
                "Título rechazado por "
                "los controles de calidad"
            )

        print(
            "Título de Dato Nebular "
            "generado con IA:",
            titulo,
        )

        return titulo

    except Exception as error:
        print(
            "AVISO: Título de IA rechazado:",
            error,
        )

        print(
            "Usando título de respaldo:",
            respaldo,
        )

        return respaldo


# ==========================================
# TEXTO DE MINIATURA (ORIGINAL)
# ==========================================

def generar_texto_miniatura(
    tema,
    config,
):
    palabras = limpiar(tema).split()

    ignorar = {
        "por", "que", "qué",
        "como", "cómo",
        "funcionan", "funciona",
        "se", "forman", "forma",
        "los", "las", "el", "la",
        "un", "una", "de", "del",
        "en", "es", "son", "para",
        "con", "tu", "tus", "y",
        "o", "al",
    }

    relevantes = [
        palabra
        for palabra in palabras
        if palabra.lower().strip(
            "¿?¡!.,"
        ) not in ignorar
    ]

    texto = " ".join(
        relevantes[:5]
    )

    if not texto:
        texto = config[
            "miniatura_respaldo"
        ]

    return texto.upper().strip(
        "¿?¡!., "
    )


def ajustar_lineas(
    texto,
    dibujo,
    tipografia,
    max_ancho,
):
    palabras = texto.split()

    lineas = []
    actual = ""

    for palabra in palabras:
        prueba = (
            actual + " " + palabra
        ).strip()

        caja = dibujo.textbbox(
            (0, 0),
            prueba,
            font=tipografia,
        )

        if (
            caja[2] - caja[0]
            <= max_ancho
        ):
            actual = prueba

        else:
            if actual:
                lineas.append(actual)

            actual = palabra

    if actual:
        lineas.append(actual)

    return lineas


# ==========================================
# FONDOS Y DECORACION
# ==========================================

def dibujar_degradado(
    dibujo,
    color1,
    color2,
):
    for y in range(ALTO):
        t = y / (ALTO - 1)

        color = tuple(
            int(
                color1[i] * (1 - t)
                + color2[i] * t
            )
            for i in range(3)
        )

        dibujo.line(
            (0, y, ANCHO, y),
            fill=color,
            width=1,
        )


def decorar_espacio(dibujo):
    for _ in range(130):
        x = random.randint(
            0,
            ANCHO - 1,
        )

        y = random.randint(
            0,
            ALTO - 1,
        )

        radio = random.randint(
            1,
            4,
        )

        dibujo.ellipse(
            (
                x - radio,
                y - radio,
                x + radio,
                y + radio,
            ),
            fill=(
                255,
                255,
                255,
                random.randint(
                    60,
                    180,
                ),
            ),
        )

    dibujo.ellipse(
        (450, 300, 1150, 1000),
        fill=(35, 143, 215, 120),
        outline=(100, 220, 255, 220),
        width=15,
    )

    dibujo.ellipse(
        (570, 430, 1030, 890),
        fill=(8, 20, 55, 190),
        outline=(255, 205, 65, 230),
        width=18,
    )


def decorar_digital(dibujo):
    verde = (
        74,
        255,
        161,
        105,
    )

    verde_suave = (
        74,
        255,
        161,
        40,
    )

    for x in range(0, ANCHO, 90):
        dibujo.line(
            (x, 0, x, ALTO),
            fill=verde_suave,
            width=2,
        )

    for y in range(0, ALTO, 90):
        dibujo.line(
            (0, y, ANCHO, y),
            fill=verde_suave,
            width=2,
        )

    for _ in range(32):
        x = random.randint(
            40,
            1030,
        )

        y = random.randint(
            80,
            900,
        )

        largo = random.randint(
            50,
            190,
        )

        direccion = random.choice(
            [-1, 1]
        )

        final_x = max(
            20,
            min(
                1060,
                x + direccion * largo,
            ),
        )

        dibujo.line(
            [
                (x, y),
                (final_x, y),
            ],
            fill=verde,
            width=4,
        )

        dibujo.ellipse(
            (
                final_x - 7,
                y - 7,
                final_x + 7,
                y + 7,
            ),
            fill=(
                74,
                255,
                161,
                180,
            ),
        )

    escudo = [
        (540, 250),
        (790, 350),
        (765, 610),
        (540, 800),
        (315, 610),
        (290, 350),
    ]

    dibujo.polygon(
        escudo,
        fill=(7, 50, 46, 130),
    )

    dibujo.line(
        escudo + [escudo[0]],
        fill=(74, 255, 161, 190),
        width=14,
        joint="curve",
    )

    dibujo.arc(
        (455, 375, 625, 570),
        start=180,
        end=360,
        fill=(74, 255, 161, 210),
        width=18,
    )

    dibujo.rounded_rectangle(
        (435, 465, 645, 655),
        radius=24,
        fill=(10, 95, 74, 220),
        outline=(74, 255, 161, 230),
        width=10,
    )

    dibujo.ellipse(
        (525, 530, 555, 560),
        fill=(220, 255, 235, 255),
    )

    dibujo.line(
        (540, 550, 540, 595),
        fill=(220, 255, 235, 255),
        width=12,
    )


# ==========================================
# CREAR MINIATURA
# ==========================================

def crear_miniatura(
    texto,
    config,
):
    color1, color2 = random.choice(
        config["colores"]
    )

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO),
    )

    dibujo = ImageDraw.Draw(
        imagen,
        "RGBA",
    )

    dibujar_degradado(
        dibujo,
        color1,
        color2,
    )

    if config["estilo"] == "espacio":
        decorar_espacio(dibujo)

    else:
        decorar_digital(dibujo)

    dibujo.rounded_rectangle(
        (45, 980, 1035, 1500),
        radius=45,
        fill=(0, 0, 0, 190),
    )

    tamano = 115

    while tamano >= 40:
        tipografia = fuente(
            tamano
        )

        lineas = ajustar_lineas(
            texto,
            dibujo,
            tipografia,
            860,
        )

        if len(lineas) <= 4:
            break

        tamano -= 5

    altura_linea = tamano + 22

    altura_total = (
        len(lineas) * altura_linea
    )

    y = (
        1240 - altura_total // 2
    )

    for linea in lineas:
        caja = dibujo.textbbox(
            (0, 0),
            linea,
            font=tipografia,
        )

        ancho_texto = (
            caja[2] - caja[0]
        )

        x = (
            ANCHO - ancho_texto
        ) // 2

        dibujo.text(
            (x, y),
            linea,
            font=tipografia,
            fill=(
                255,
                255,
                255,
                255,
            ),
            stroke_width=7,
            stroke_fill=(
                0,
                0,
                0,
                255,
            ),
        )

        y += altura_linea

    dibujo.rounded_rectangle(
        (90, 1640, 990, 1790),
        radius=35,
        fill=(0, 0, 0, 190),
    )

    nombre = config["nombre"]
    tamano_nombre = 65

    tipografia_nombre = fuente(
        tamano_nombre
    )

    while tamano_nombre > 30:
        caja = dibujo.textbbox(
            (0, 0),
            nombre,
            font=tipografia_nombre,
        )

        if (
            caja[2] - caja[0]
            <= 830
        ):
            break

        tamano_nombre -= 3

        tipografia_nombre = fuente(
            tamano_nombre
        )

    caja = dibujo.textbbox(
        (0, 0),
        nombre,
        font=tipografia_nombre,
    )

    x = (
        ANCHO
        - (caja[2] - caja[0])
    ) // 2

    dibujo.text(
        (x, 1680),
        nombre,
        font=tipografia_nombre,
        fill=config["acento"],
    )

    MINIATURA.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    imagen.save(
        MINIATURA,
        format="JPEG",
        quality=92,
        optimize=True,
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=list(CANALES),
        default="dato_nebular",
    )

    args = parser.parse_args()
    config = CANALES[args.canal]

    # ======================================
    # COMPROBAR ARCHIVOS
    # ======================================

    if not TEMA.is_file():
        raise FileNotFoundError(
            "Falta guiones/tema_actual.txt"
        )

    if not GUION.is_file():
        raise FileNotFoundError(
            "Falta guiones/guion.txt"
        )

    tema = limpiar(
        TEMA.read_text(
            encoding="utf-8"
        )
    )

    guion = limpiar(
        GUION.read_text(
            encoding="utf-8"
        )
    )

    if not tema:
        raise RuntimeError(
            "El tema está vacío."
        )

    if len(guion.split()) < 40:
        raise RuntimeError(
            "El guion es demasiado corto."
        )

    # ======================================
    # VALIDAR GUION
    # ======================================

    guion_normalizado = normalizar(
        guion
    )

    expresiones_prohibidas = [
        "eres un experto",
        "tu tarea es",
        "tema obligatorio",
        "reglas obligatorias",
        "devuelve solamente",
        "no incluyas titulos",
        "guion original en espanol",
        "como modelo de lenguaje",
    ]

    if any(
        expresion in guion_normalizado
        for expresion in expresiones_prohibidas
    ):
        raise RuntimeError(
            "El guion contiene instrucciones "
            "internas. Presentación cancelada."
        )

    # ======================================
    # GENERACION DE TITULO SEGUN EL CANAL
    # ======================================

    if args.canal == "dato_nebular":
        titulo = generar_titulo_dato_nebular(
            tema,
            guion,
        )

    else:
        titulo = generar_titulo(
            tema,
            guion,
            config,
        )

    # ======================================
    # GENERACION DE MINIATURA
    # ======================================

    texto_miniatura = generar_texto_miniatura(
        tema,
        config,
    )

    # ======================================
    # GUARDAR TITULO
    # ======================================

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    TITULO.write_text(
        titulo,
        encoding="utf-8",
    )

    # ======================================
    # GUARDAR MINIATURA
    # ======================================

    crear_miniatura(
        texto_miniatura,
        config,
    )

    # ======================================
    # INFORMACION EN GITHUB ACTIONS
    # ======================================

    print("==============================")
    print("PRESENTACION GENERADA")
    print("==============================")

    print(
        "Canal:",
        config["nombre"],
    )

    print(
        "Título:",
        titulo,
    )

    print(
        "Texto miniatura:",
        texto_miniatura,
    )

    print(
        "Archivo:",
        MINIATURA,
    )

    print(
        "Resolución:",
        ANCHO,
        "x",
        ALTO,
    )


if __name__ == "__main__":
    main()
