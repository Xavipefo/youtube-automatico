# generar_presentacion.py — AB-20
# Dato Nebular conserva su generador original.
# Alerta Binaria: miniaturas con texto ajustado al espacio.

import argparse
import random
import re
import shutil
import subprocess
import unicodedata
import hashlib

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


RAIZ = Path(__file__).resolve().parent

TEMA = RAIZ / "guiones/tema_actual.txt"
GUION = RAIZ / "guiones/guion.txt"
TITULO = RAIZ / "guiones/titulo.txt"
MINIATURA = RAIZ / "videos/miniatura.jpg"

ANCHO = 1080
ALTO = 1920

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
# UTILIDADES
# ==========================================

def limpiar(texto):
    return re.sub(r"\s+", " ", texto).strip()


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        texto.casefold()
    )

    return "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


def fuente(tamano):
    for ruta in FUENTES:
        if Path(ruta).is_file():
            return ImageFont.truetype(
                ruta,
                tamano
            )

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
# TITULOS GENERALES
# ==========================================

def titulo_respaldo(tema, config):
    tema = limpiar(tema).rstrip(".!?")

    n = normalizar(tema)

    if n.startswith("por que "):
        titulo = "¿Por qué " + tema[8:] + "?"

    elif n.startswith("como "):
        titulo = "¿Cómo " + tema[5:] + "?"

    elif n.startswith("que "):
        titulo = "¿Qué " + tema[4:] + "?"

    elif n.startswith("cual "):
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
        re.IGNORECASE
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
        re.IGNORECASE
    ):
        return False

    return True


def generar_titulo(tema, guion, config):
    modelo = buscar_modelo()
    ejecutable = buscar_llama()

    respaldo = titulo_respaldo(
        tema,
        config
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
            "-m", str(modelo.resolve()),
            "-p", prompt,
            "-n", "120",
            "-c", "4096",
            "--temp", "0.35",
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings",
        ]

        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=240,
            check=False
        )

        if resultado.returncode != 0:
            raise RuntimeError(
                resultado.stderr[-1000:]
            )

        texto = re.sub(
            r"<think>.*?</think>",
            "",
            resultado.stdout,
            flags=re.DOTALL | re.IGNORECASE
        )

        if re.search(
            r"<think>",
            texto,
            re.IGNORECASE
        ):
            raise ValueError(
                "La IA devolvió razonamiento incompleto"
            )

        coincidencias = re.findall(
            r"(?im)^\s*TITULO_FINAL\s*:\s*(.+?)\s*$",
            texto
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

        if not validar_titulo(titulo, tema):
            raise ValueError(
                "El título no supera la validación"
            )

        print(
            "Título generado con IA:",
            titulo
        )

        return titulo

    except Exception as error:
        print(
            "AVISO: Título de IA rechazado:",
            error
        )

        print(
            "Usando título de respaldo:",
            respaldo
        )

        return respaldo


# ==========================================
# DATO NEBULAR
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
    "sabemos", "saber",
    "secreto", "secretos",
    "descubre", "todo",
    "todos", "todas",
    "mas", "muy", "tan",
}


def palabras_clave(texto):
    tokens = re.findall(
        r"[a-z0-9]+",
        normalizar(texto)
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


def titulo_respaldo_nebular(tema):
    tema = limpiar(tema).strip(
        "¿?¡! ."
    )

    n = normalizar(tema)

    if n.startswith("por que "):
        return "¿Por qué " + tema[8:] + "?"

    if n.startswith("como "):
        return "¿Cómo " + tema[5:] + "?"

    if n.startswith("que "):
        return "¿Qué " + tema[4:] + "?"

    if n.startswith("cual "):
        return "¿Cuál " + tema[5:] + "?"

    if tema:
        return tema[0].upper() + tema[1:]

    return "Curiosidad científica"


def validar_titulo_nebular(titulo, tema):
    titulo = limpiar(titulo).strip('"“”')

    if not validar_titulo(titulo, tema):
        return False

    if "..." in titulo or "…" in titulo:
        return False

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

    errores = [
        r"\b(?:funciona|estudia|forma|produce|tiene)\s+(?:los|las|unos|unas)\b",
        r"\b(?:funcionan|estudian|forman|producen|tienen)\s+(?:el|la|un|una)\b",
        r"\bse\s+(?:estudia|forma|produce)\s+(?:los|las)\b",
        r"\bse\s+(?:estudian|forman|producen)\s+(?:el|la)\b",
        r"\bque tiene de sorprendente (?:los|las)\b",
        r"\bque tienen de sorprendente (?:el|la)\b",
    ]

    for patron in errores:
        if re.search(patron, texto):
            return False

    return mismo_asunto(titulo, tema)


def generar_titulo_dato_nebular(tema, guion):
    respaldo = titulo_respaldo_nebular(tema)

    modelo = buscar_modelo()
    ejecutable = buscar_llama()

    if modelo is None or ejecutable is None:
        print(
            "AVISO: IA no disponible. "
            "Título de respaldo:",
            respaldo
        )

        return respaldo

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
        comando = [
            ejecutable,
            "-m", str(modelo.resolve()),
            "-p", prompt,
            "-n", "110",
            "-c", "4096",
            "--temp", "0.30",
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings",
        ]

        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=240,
            check=False
        )

        if resultado.returncode != 0:
            raise RuntimeError(
                resultado.stderr[-1000:]
            )

        texto = re.sub(
            r"<think>.*?</think>",
            "",
            resultado.stdout,
            flags=re.DOTALL | re.IGNORECASE
        )

        if re.search(
            r"</?think>",
            texto,
            re.IGNORECASE
        ):
            raise ValueError(
                "Qwen3 devolvió razonamiento incompleto"
            )

        coincidencias = re.findall(
            r"(?im)^\s*TITULO_FINAL\s*:\s*(.+?)\s*$",
            texto
        )

        if len(coincidencias) != 1:
            raise ValueError(
                "No se ha identificado un único título"
            )

        titulo = limpiar(
            coincidencias[0]
        ).strip('"“”')

        if not validar_titulo_nebular(
            titulo,
            tema
        ):
            raise ValueError(
                "Título rechazado por los controles de calidad"
            )

        print(
            "Título de Dato Nebular generado con IA:",
            titulo
        )

        return titulo

    except Exception as error:
        print(
            "AVISO: Título de IA rechazado:",
            error
        )

        print(
            "Usando título de respaldo:",
            respaldo
        )

        return respaldo


# ==========================================
# MINIATURA ORIGINAL DATO NEBULAR
# ==========================================

def generar_texto_miniatura(tema, config):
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
    max_ancho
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
            font=tipografia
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


def dibujar_degradado(dibujo, color1, color2):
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
            width=1
        )


def decorar_espacio(dibujo):
    for _ in range(130):
        x = random.randint(0, ANCHO - 1)
        y = random.randint(0, ALTO - 1)
        radio = random.randint(1, 4)

        dibujo.ellipse(
            (
                x-radio,
                y-radio,
                x+radio,
                y+radio
            ),
            fill=(
                255,
                255,
                255,
                random.randint(60, 180)
            )
        )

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


def decorar_digital(dibujo):
    verde = (74, 255, 161, 105)
    verde_suave = (74, 255, 161, 40)

    for x in range(0, ANCHO, 90):
        dibujo.line(
            (x, 0, x, ALTO),
            fill=verde_suave,
            width=2
        )

    for y in range(0, ALTO, 90):
        dibujo.line(
            (0, y, ANCHO, y),
            fill=verde_suave,
            width=2
        )

    for _ in range(32):
        x = random.randint(40, 1030)
        y = random.randint(80, 900)
        largo = random.randint(50, 190)
        direccion = random.choice([-1, 1])

        final_x = max(
            20,
            min(1060, x + direccion * largo)
        )

        dibujo.line(
            [(x, y), (final_x, y)],
            fill=verde,
            width=4
        )

        dibujo.ellipse(
            (
                final_x-7,
                y-7,
                final_x+7,
                y+7
            ),
            fill=(74, 255, 161, 180)
        )

    escudo = [
        (540, 250),
        (790, 350),
        (765, 610),
        (540, 800),
        (315, 610),
        (290, 350)
    ]

    dibujo.polygon(
        escudo,
        fill=(7, 50, 46, 130)
    )

    dibujo.line(
        escudo + [escudo[0]],
        fill=(74, 255, 161, 190),
        width=14,
        joint="curve"
    )

    dibujo.arc(
        (455, 375, 625, 570),
        start=180,
        end=360,
        fill=(74, 255, 161, 210),
        width=18
    )

    dibujo.rounded_rectangle(
        (435, 465, 645, 655),
        radius=24,
        fill=(10, 95, 74, 220),
        outline=(74, 255, 161, 230),
        width=10
    )

    dibujo.ellipse(
        (525, 530, 555, 560),
        fill=(220, 255, 235, 255)
    )

    dibujo.line(
        (540, 550, 540, 595),
        fill=(220, 255, 235, 255),
        width=12
    )


def crear_miniatura(texto, config):
    color1, color2 = random.choice(
        config["colores"]
    )

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO)
    )

    dibujo = ImageDraw.Draw(
        imagen,
        "RGBA"
    )

    dibujar_degradado(
        dibujo,
        color1,
        color2
    )

    if config["estilo"] == "espacio":
        decorar_espacio(dibujo)
    else:
        decorar_digital(dibujo)

    dibujo.rounded_rectangle(
        (45, 980, 1035, 1500),
        radius=45,
        fill=(0, 0, 0, 190)
    )

    tamano = 115

    while tamano >= 40:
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
            (0, 0),
            linea,
            font=tipografia
        )

        ancho_texto = caja[2] - caja[0]

        x = (
            ANCHO - ancho_texto
        ) // 2

        dibujo.text(
            (x, y),
            linea,
            font=tipografia,
            fill=(255, 255, 255, 255),
            stroke_width=7,
            stroke_fill=(0, 0, 0, 255)
        )

        y += altura_linea

    dibujo.rounded_rectangle(
        (90, 1640, 990, 1790),
        radius=35,
        fill=(0, 0, 0, 190)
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
            font=tipografia_nombre
        )

        if caja[2] - caja[0] <= 830:
            break

        tamano_nombre -= 3
        tipografia_nombre = fuente(
            tamano_nombre
        )

    caja = dibujo.textbbox(
        (0, 0),
        nombre,
        font=tipografia_nombre
    )

    x = (
        ANCHO - (caja[2] - caja[0])
    ) // 2

    dibujo.text(
        (x, 1680),
        nombre,
        font=tipografia_nombre,
        fill=config["acento"]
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


def _main_dato_original():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=list(CANALES),
        default="dato_nebular"
    )

    args = parser.parse_args()
    config = CANALES[args.canal]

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
            "El guion contiene instrucciones internas."
        )

    if args.canal == "dato_nebular":
        titulo = generar_titulo_dato_nebular(
            tema,
            guion
        )
    else:
        titulo = generar_titulo(
            tema,
            guion,
            config
        )

    texto_miniatura = generar_texto_miniatura(
        tema,
        config
    )

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    TITULO.write_text(
        titulo,
        encoding="utf-8"
    )

    crear_miniatura(
        texto_miniatura,
        config
    )

    print("==============================")
    print("PRESENTACIÓN GENERADA")
    print("==============================")
    print("Canal:", config["nombre"])
    print("Título:", titulo)
    print("Texto miniatura:", texto_miniatura)
    print("Archivo:", MINIATURA)
    print("Resolución:", ANCHO, "x", ALTO)


# ==========================================
# AB-20 — CATEGORÍAS DE ALERTA BINARIA
# ==========================================

REGLAS_AB20 = [
    (
        (
            "proveedor falso",
            "proveedores falsos",
            "proveedor fraudulento"
        ),
        "PROVEEDOR FALSO",
        "VERIFICA SU IDENTIDAD",
        "alerta",
        "Cómo reconocer un proveedor falso"
    ),

    (
        (
            "smishing",
            "sms falso",
            "sms fraudulento",
            "mensaje falso",
            "mensaje fraudulento"
        ),
        "SMS FALSO",
        "NO SIGAS EL ENLACE",
        "movil",
        "Señales para identificar un SMS fraudulento"
    ),

    (
        (
            "phishing",
            "correo falso",
            "correo fraudulento",
            "email sospechoso"
        ),
        "CORREO SOSPECHOSO",
        "REVISA EL REMITENTE",
        "correo",
        "Cómo detectar un correo de phishing"
    ),

    (
        (
            "codigo qr",
            "código qr",
            "codigos qr",
            "códigos qr",
            "quishing",
            "qr fraudulento"
        ),
        "QR SOSPECHOSO",
        "COMPRUEBA LA DIRECCIÓN",
        "qr",
        "Cómo detectar un código QR fraudulento"
    ),

    (
        (
            "codigo de verificacion",
            "código de verificación",
            "codigos de confirmacion",
            "códigos de confirmación",
            "codigo de confirmacion",
            "código de confirmación",
            "doble factor",
            "2fa",
            "mfa"
        ),
        "PROTEGE TU CÓDIGO",
        "NO LO COMPARTAS",
        "candado",
        "Cómo proteger tus códigos de verificación"
    ),

    (
        (
            "contrasena",
            "contraseña",
            "contrasenas",
            "contraseñas",
            "password",
            "gestor de claves",
            "passkey"
        ),
        "CLAVE SEGURA",
        "NO REPITAS CONTRASEÑAS",
        "candado",
        "Cómo proteger mejor tus contraseñas"
    ),

    (
        (
            "wifi",
            "wi fi",
            "router",
            "red publica",
            "red pública"
        ),
        "WIFI PÚBLICA",
        "COMPRUEBA LA RED",
        "wifi",
        "Cómo protegerte en una red wifi pública"
    ),

    (
        (
            "suplantacion",
            "suplantación",
            "identidad falsa",
            "robo de identidad"
        ),
        "IDENTIDAD FALSA",
        "VERIFICA QUIÉN ES",
        "alerta",
        "Cómo detectar una suplantación de identidad"
    ),

    (
        (
            "estafa",
            "fraude",
            "fraudulento",
            "vishing",
            "engaño"
        ),
        "POSIBLE ESTAFA",
        "DESCONFÍA DE LAS PRISAS",
        "alerta",
        "Señales que pueden indicar una estafa"
    ),

    (
        (
            "ransomware",
            "malware",
            "troyano",
            "software malicioso",
            "virus informatico"
        ),
        "ARCHIVO PELIGROSO",
        "CUIDADO CON LA DESCARGA",
        "alerta",
        "Cómo identificar archivos potencialmente maliciosos"
    ),

    (
        (
            "backup",
            "copia de seguridad",
            "respaldo de datos"
        ),
        "COPIA SEGURA",
        "PROTEGE TUS ARCHIVOS",
        "escudo",
        "Cómo proteger las copias de seguridad"
    ),

    (
        (
            "privacidad",
            "datos personales",
            "permisos de apps",
            "rastreadores"
        ),
        "DATOS PRIVADOS",
        "REVISA TUS PERMISOS",
        "escudo",
        "Consejos para proteger tus datos personales"
    ),

    (
        (
            "actualizaciones",
            "actualizacion",
            "actualización",
            "parche de seguridad"
        ),
        "ACTUALIZA TU EQUIPO",
        "INSTALA LOS PARCHES",
        "candado",
        "Por qué conviene actualizar tus dispositivos"
    ),

    (
        (
            "videollamada",
            "videoconferencia",
            "reunion virtual",
            "reunión virtual"
        ),
        "VIDEOLLAMADA SEGURA",
        "REVISA EL ENLACE",
        "movil",
        "Cómo evitar riesgos en una videollamada"
    ),
]


STOP_AB20 = {
    "como", "cuando", "porque",
    "cual", "que", "con",
    "los", "las", "para",
    "antes", "despues", "sobre",
    "por", "del", "una", "uno",
    "tus", "conviene", "practicas",
    "utilizar", "evitar", "hacer",
    "usar", "identificar",
    "reconocer", "comprobar",
    "puedes", "debes", "se",
}


# ==========================================
# IDENTIFICAR TEMA PRINCIPAL
# ==========================================

def elegir_portada_ab20(tema, guion):
    tema_n = (
        " "
        + re.sub(
            r"[^a-z0-9]+",
            " ",
            normalizar(tema)
        ).strip()
        + " "
    )

    guion_n = (
        " "
        + re.sub(
            r"[^a-z0-9]+",
            " ",
            normalizar(guion)
        ).strip()
        + " "
    )

    def esta_en(texto, palabra):
        k = re.sub(
            r"[^a-z0-9]+",
            " ",
            normalizar(palabra)
        ).strip()

        return (
            " " + k + " "
        ) in texto

    mejor = None
    puntos_mejor = 0

    for entrada in REGLAS_AB20:
        claves = entrada[0]

        puntos = sum(
            30 + len(k)
            for k in claves
            if esta_en(tema_n, k)
        )

        if not puntos:
            puntos = sum(
                2
                for k in claves
                if esta_en(guion_n, k)
            )

        if puntos > puntos_mejor:
            mejor = entrada
            puntos_mejor = puntos

    if mejor is not None:
        return (
            mejor[1],
            mejor[2],
            mejor[3],
            mejor[4]
        )

    tokens = [
        w
        for w in re.findall(
            r"[\wÁÉÍÓÚÜÑáéíóúüñ]+",
            tema
        )
        if normalizar(w) not in STOP_AB20
    ]

    frase = (
        " ".join(tokens[:4]).upper()
        or "SEGURIDAD DIGITAL"
    )

    if len(frase) > 35:
        frase = (
            " ".join(tokens[:3]).upper()
            or "SEGURIDAD DIGITAL"
        )

    return (
        frase,
        "CUIDA TU SEGURIDAD",
        "escudo",
        limpiar(tema).strip("¿?¡! .")
    )


# ==========================================
# MEJORAR TITULO ALERTA BINARIA
# ==========================================

def titulo_ab20(tema, guion, config, respaldo):
    generado = generar_titulo(
        tema,
        guion,
        config
    )

    n = normalizar(generado)

    invalido = (
        not validar_titulo(generado, tema)
        or generado.endswith("...")
        or "…" in generado
        or "con precaucion" in n
        or "con seguridad" in n
        or n.startswith("alerta digital")
        or "practicas conviene" in n
        or "lo que debes saber" in n
        or bool(
            re.search(
                r"\bverifica\b.*\bverificacion\b",
                n
            )
        )
        or not mismo_asunto(generado, tema)
    )

    if not invalido:
        return generado

    if len(respaldo) <= 65:
        return respaldo

    return respaldo[:65].rsplit(
        " ",
        1
    )[0]


# ==========================================
# ICONOS
# ==========================================

def icono_ab20(dibujo, icono, cx, cy, acento):
    blanco = (240, 252, 248, 255)
    base = (17, 63, 79, 255)

    dibujo.ellipse(
        (
            cx-210, cy-210,
            cx+210, cy+210
        ),
        fill=base,
        outline=acento,
        width=9
    )

    if icono == "alerta":
        dibujo.polygon(
            [
                (cx, cy-160),
                (cx+175, cy+152),
                (cx-175, cy+152)
            ],
            fill=(28, 60, 75, 255)
        )

        dibujo.line(
            [
                (cx, cy-147),
                (cx+158, cy+140),
                (cx-158, cy+140),
                (cx, cy-147)
            ],
            fill=acento,
            width=16,
            joint="curve"
        )

        dibujo.rounded_rectangle(
            (
                cx-13, cy-64,
                cx+13, cy+59
            ),
            radius=7,
            fill=(250, 205, 100, 255)
        )

        dibujo.ellipse(
            (
                cx-18, cy+91,
                cx+18, cy+127
            ),
            fill=(250, 205, 100, 255)
        )

    elif icono == "correo":
        dibujo.rounded_rectangle(
            (
                cx-165, cy-103,
                cx+165, cy+110
            ),
            radius=30,
            fill=(23, 73, 91, 255),
            outline=acento,
            width=10
        )

        dibujo.line(
            [
                (cx-143, cy-89),
                (cx, cy+40),
                (cx+143, cy-89)
            ],
            fill=blanco,
            width=14,
            joint="curve"
        )

    elif icono == "movil":
        dibujo.rounded_rectangle(
            (
                cx-100, cy-180,
                cx+100, cy+180
            ),
            radius=28,
            fill=(20, 59, 78, 255),
            outline=blanco,
            width=10
        )

        dibujo.rounded_rectangle(
            (
                cx-78, cy-127,
                cx+78, cy+93
            ),
            radius=10,
            fill=(39, 99, 110, 255),
            outline=acento,
            width=5
        )

        for dy in (-52, -14, 24):
            dibujo.line(
                (
                    cx-50, cy+dy,
                    cx+53, cy+dy
                ),
                fill=blanco,
                width=8
            )

        dibujo.ellipse(
            (
                cx-9, cy+135,
                cx+9, cy+153
            ),
            fill=acento
        )

    elif icono == "wifi":
        for radio in (85, 125, 165):
            dibujo.arc(
                (
                    cx-radio, cy-radio,
                    cx+radio, cy+radio
                ),
                210,
                330,
                fill=acento,
                width=20
            )

        dibujo.ellipse(
            (
                cx-22, cy+70,
                cx+22, cy+114
            ),
            fill=blanco
        )

    elif icono == "qr":
        dibujo.rounded_rectangle(
            (
                cx-152, cy-152,
                cx+152, cy+152
            ),
            radius=15,
            fill=blanco,
            outline=acento,
            width=9
        )

        oscuro = (11, 51, 63, 255)

        for dx, dy in (
            (-124, -124),
            (49, -124),
            (-124, 49)
        ):
            dibujo.rectangle(
                (
                    cx+dx,
                    cy+dy,
                    cx+dx+74,
                    cy+dy+74
                ),
                outline=oscuro,
                width=12
            )

            dibujo.rectangle(
                (
                    cx+dx+25,
                    cy+dy+25,
                    cx+dx+49,
                    cy+dy+49
                ),
                fill=oscuro
            )

        for dx, dy in (
            (0, 0),
            (31, 23),
            (76, 42),
            (28, 90),
            (93, 93)
        ):
            dibujo.rectangle(
                (
                    cx+dx,
                    cy+dy,
                    cx+dx+15,
                    cy+dy+15
                ),
                fill=oscuro
            )

    elif icono == "candado":
        dibujo.arc(
            (
                cx-100, cy-165,
                cx+100, cy+40
            ),
            180,
            360,
            fill=acento,
            width=20
        )

        dibujo.rounded_rectangle(
            (
                cx-135, cy-15,
                cx+135, cy+140
            ),
            radius=29,
            fill=(24, 72, 88, 255),
            outline=blanco,
            width=10
        )

        dibujo.ellipse(
            (
                cx-19, cy+25,
                cx+19, cy+63
            ),
            fill=acento
        )

        dibujo.rectangle(
            (
                cx-8, cy+55,
                cx+8, cy+103
            ),
            fill=acento
        )

    else:
        pts = [
            (cx, cy-184),
            (cx+150, cy-112),
            (cx+120, cy+88),
            (cx, cy+183),
            (cx-120, cy+88),
            (cx-150, cy-112)
        ]

        dibujo.polygon(
            pts,
            fill=(21, 78, 82, 255)
        )

        dibujo.line(
            pts + [pts[0]],
            fill=acento,
            width=14,
            joint="curve"
        )

        dibujo.line(
            [
                (cx-76, cy-4),
                (cx-20, cy+54),
                (cx+80, cy-68)
            ],
            fill=blanco,
            width=22,
            joint="curve"
        )


# ==========================================
# AJUSTAR TEXTO AL RECUADRO
# ==========================================

def envolver_ab20(dibujo, texto, f, max_ancho):
    filas = []
    actual = ""

    for palabra in texto.split():
        prueba = (
            actual + " " + palabra
        ).strip()

        med = dibujo.textbbox(
            (0, 0),
            prueba,
            font=f
        )

        if (
            actual
            and med[2] - med[0] > max_ancho
        ):
            filas.append(actual)
            actual = palabra
        else:
            actual = prueba

    if actual:
        filas.append(actual)

    return filas


def tipografia_ab20(
    dibujo,
    texto,
    ancho,
    alto,
    max_filas=3
):
    for tam in range(145, 44, -2):
        f = fuente(tam)

        filas = envolver_ab20(
            dibujo,
            texto,
            f,
            ancho
        )

        paso = int(tam * 1.30)
        bloque_alto = len(filas) * paso

        cabe_ancho = all(
            dibujo.textbbox(
                (0, 0),
                fila,
                font=f
            )[2] <= ancho
            for fila in filas
        )

        if (
            1 <= len(filas) <= max_filas
            and bloque_alto <= alto
            and cabe_ancho
        ):
            return f, filas, paso

    raise ValueError(
        "Texto de miniatura demasiado largo: "
        + texto
    )


# ==========================================
# MINIATURA ALERTA BINARIA AB-20
# ==========================================

def crear_miniatura_ab20(
    principal,
    secundario,
    icono,
    tema
):
    imagen = Image.new(
        "RGB",
        (1080, 1920)
    )

    d = ImageDraw.Draw(
        imagen,
        "RGBA"
    )

    inicio = (5, 16, 33)
    final = (7, 49, 62)

    for y in range(1920):
        r = y / 1919

        color = tuple(
            round(
                inicio[k] * (1-r)
                + final[k] * r
            )
            for k in range(3)
        )

        d.line(
            (0, y, 1080, y),
            fill=color
        )

    # Rejilla de fondo.

    for x in range(0, 1080, 72):
        d.line(
            (x, 0, x, 1920),
            fill=(55, 180, 158, 33),
            width=2
        )

    for y in range(0, 1920, 72):
        d.line(
            (0, y, 1080, y),
            fill=(55, 180, 158, 33),
            width=2
        )

    acento = (70, 241, 165, 255)

    # Marca del canal.

    d.rounded_rectangle(
        (72, 104, 1008, 228),
        radius=42,
        fill=(3, 26, 39, 245),
        outline=acento,
        width=5
    )

    d.text(
        (540, 164),
        "ALERTA BINARIA",
        font=fuente(66),
        fill=(245, 255, 255),
        anchor="mm"
    )

    # Icono central.

    icono_ab20(
        d,
        icono,
        540,
        632,
        acento
    )

    # Recuadro principal.

    d.rounded_rectangle(
        (55, 1045, 1025, 1510),
        radius=40,
        fill=(3, 18, 32, 251),
        outline=(56, 210, 171, 230),
        width=5
    )

    # Texto principal.
    # Se comprueba ancho y altura.

    principal = limpiar(
        principal
    ).upper()

    f, filas, paso = tipografia_ab20(
        d,
        principal,
        858,
        320,
        max_filas=3
    )

    medio_y = (
        1115 + 1434
    ) / 2

    primer_y = (
        medio_y
        - (len(filas)-1) * paso / 2
    )

    for i, fila in enumerate(filas):
        d.text(
            (
                540,
                int(primer_y + i*paso)
            ),
            fila,
            font=f,
            fill=(250, 255, 255, 255),
            anchor="mm",
            stroke_width=5,
            stroke_fill=(3, 16, 29, 255)
        )

    # Recuadro secundario.

    d.rounded_rectangle(
        (73, 1540, 1007, 1684),
        radius=28,
        fill=(3, 23, 38, 245),
        outline=acento,
        width=4
    )

    secundario = limpiar(
        secundario
    ).upper()

    f2, filas2, paso2 = tipografia_ab20(
        d,
        secundario,
        835,
        105,
        max_filas=2
    )

    medio2 = 1612

    for i, fila in enumerate(filas2):
        d.text(
            (
                540,
                int(
                    medio2
                    + (
                        i - (len(filas2)-1)/2
                    ) * paso2
                )
            ),
            fila,
            font=f2,
            fill=acento,
            anchor="mm"
        )

    # Texto inferior.

    d.text(
        (540, 1810),
        "APRENDE A PROTEGERTE",
        font=fuente(36),
        fill=(200, 228, 231, 255),
        anchor="mm"
    )

    MINIATURA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    imagen.save(
        MINIATURA,
        format="JPEG",
        quality=93,
        optimize=True
    )


# ==========================================
# PROGRAMA ALERTA BINARIA
# ==========================================

def _main_alerta_ab20():
    for f in (TEMA, GUION):
        if not f.is_file():
            raise FileNotFoundError(
                "Falta " + str(f)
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

    if not tema or len(guion.split()) < 40:
        raise ValueError(
            "Tema vacío o guion demasiado corto"
        )

    (
        portada,
        apoyo,
        icono,
        respaldo
    ) = elegir_portada_ab20(
        tema,
        guion
    )

    titulo = titulo_ab20(
        tema,
        guion,
        CANALES["alerta_binaria"],
        respaldo
    )

    crear_miniatura_ab20(
        portada,
        apoyo,
        icono,
        tema
    )

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    TITULO.write_text(
        titulo,
        encoding="utf-8"
    )

    print("Presentación AB-20:")
    print("Título:", titulo)
    print("Portada:", portada)
    print("Archivo:", MINIATURA)


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=list(CANALES),
        default="dato_nebular"
    )

    args = parser.parse_args()

    if args.canal == "dato_nebular":
        return _main_dato_original()

    return _main_alerta_ab20()


if __name__ == "__main__":
    main()
