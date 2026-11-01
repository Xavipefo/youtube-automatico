# generar_presentacion.py — FASE AB-16
# Dato Nebular: conserva sus funciones originales.
# Alerta Binaria: miniaturas y títulos específicos.

import argparse
import random
import re
import shutil
import subprocess
import unicodedata
import hashlib

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


# ==========================================
# CONFIGURACIÓN
# ==========================================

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
# FUNCIONES GENERALES
# ==========================================

def limpiar(texto):
    return re.sub(r"\s+", " ", texto).strip()


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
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
# TÍTULOS GENERALES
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


# ==========================================
# GENERAR TÍTULO CON IA
# ==========================================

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

        return respaldo


# ==========================================
# DATO NEBULAR: VALIDACIÓN ORIGINAL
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
    "todos", "todas", "mas",
    "muy", "tan",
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

    normalizado = normalizar(tema)

    if normalizado.startswith("por que "):
        return "¿Por qué " + tema[8:] + "?"

    if normalizado.startswith("como "):
        return "¿Cómo " + tema[5:] + "?"

    if normalizado.startswith("que "):
        return "¿Qué " + tema[4:] + "?"

    if normalizado.startswith("cual "):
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


# ==========================================
# GENERAR TÍTULO DATO NEBULAR
# ==========================================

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
                "Título rechazado por "
                "los controles de calidad"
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
    tipografia_nombre = fuente(tamano_nombre)

    while tamano_nombre > 30:
        caja = dibujo.textbbox(
            (0, 0),
            nombre,
            font=tipografia_nombre
        )

        if caja[2] - caja[0] <= 830:
            break

        tamano_nombre -= 3
        tipografia_nombre = fuente(tamano_nombre)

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


# ==========================================
# AB-16: CATEGORÍAS DE ALERTA BINARIA
# ==========================================

REGLAS_ALERTA = [
    (
        "proveedor",
        (
            "proveedor falso",
            "proveedores falsos",
            "proveedor fraudulento"
        ),
        "PROVEEDOR FALSO",
        "VERIFICA LA IDENTIDAD",
        "alerta",
        "Cómo detectar un proveedor falso"
    ),
    (
        "smishing",
        (
            "smishing",
            "sms falso",
            "sms fraudulento",
            "mensaje de texto falso"
        ),
        "SMS FALSO",
        "NO ABRAS ENLACES",
        "movil",
        "Cómo reconocer un SMS fraudulento"
    ),
    (
        "phishing",
        (
            "phishing",
            "correo falso",
            "correo fraudulento",
            "email sospechoso"
        ),
        "CORREO FALSO",
        "REVISA EL REMITENTE",
        "correo",
        "Cómo reconocer un correo de phishing"
    ),
    (
        "qr",
        (
            "quishing",
            "qr fraudulento",
            "codigo qr falso",
            "código qr falso"
        ),
        "QR FRAUDULENTO",
        "COMPRUEBA LA URL",
        "qr",
        "Cómo reconocer un código QR fraudulento"
    ),
    (
        "suplantacion",
        (
            "suplantacion",
            "suplantación",
            "robo de identidad",
            "identidad falsa"
        ),
        "IDENTIDAD FALSA",
        "VERIFICA QUIÉN ES",
        "alerta",
        "Cómo detectar una suplantación de identidad"
    ),
    (
        "estafa",
        (
            "estafa",
            "fraude",
            "fraudulento",
            "vishing"
        ),
        "POSIBLE ESTAFA",
        "NO TE PRECIPITES",
        "alerta",
        "Señales para reconocer una posible estafa"
    ),
    (
        "2fa",
        (
            "2fa",
            "doble factor",
            "dos factores",
            "codigo de verificacion",
            "código de verificación",
            "autenticacion"
        ),
        "PROTEGE TU CÓDIGO",
        "NUNCA LO COMPARTAS",
        "candado",
        "Cómo proteger tus códigos de verificación"
    ),
    (
        "password",
        (
            "contrasena",
            "contraseña",
            "password",
            "gestor de claves",
            "clave de acceso",
            "passkey"
        ),
        "CLAVE SEGURA",
        "NO REUTILICES CLAVES",
        "candado",
        "Cómo crear contraseñas más seguras"
    ),
    (
        "wifi",
        (
            "wifi",
            "wi fi",
            "router",
            "red publica",
            "red pública"
        ),
        "WIFI PÚBLICA",
        "REVISA LA RED",
        "wifi",
        "Qué revisar antes de usar una red wifi pública"
    ),
    (
        "malware",
        (
            "malware",
            "troyano",
            "virus informatico",
            "virus informático",
            "ransomware",
            "software malicioso"
        ),
        "ARCHIVO PELIGROSO",
        "REVISA LA DESCARGA",
        "alerta",
        "Cómo reconocer un archivo potencialmente malicioso"
    ),
    (
        "backup",
        (
            "backup",
            "copia de seguridad",
            "respaldo de datos"
        ),
        "COPIA SEGURA",
        "PROTEGE TUS ARCHIVOS",
        "escudo",
        "Cómo proteger tus copias de seguridad"
    ),
    (
        "privacidad",
        (
            "privacidad",
            "datos personales",
            "permisos de apps",
            "rastreadores"
        ),
        "DATOS PRIVADOS",
        "CONTROLA LOS PERMISOS",
        "escudo",
        "Cómo proteger mejor tus datos personales"
    ),
    (
        "updates",
        (
            "actualizacion",
            "actualización",
            "parche de seguridad",
            "vulnerabilidad"
        ),
        "ACTUALIZACIONES",
        "INSTALA LOS PARCHES",
        "candado",
        "Por qué conviene actualizar tus dispositivos"
    ),
    (
        "video",
        (
            "videollamada",
            "videoconferencia",
            "reunion virtual",
            "reunión virtual"
        ),
        "VIDEOLLAMADA SEGURA",
        "REVISA LOS ACCESOS",
        "movil",
        "Cómo proteger tus videollamadas"
    ),
]


ALERTA_VACIAS = {
    "que", "cual", "como", "cuando",
    "donde", "porque", "por", "para",
    "una", "uno", "unos", "unas",
    "los", "las", "del", "con",
    "sin", "sobre", "entre",
    "practicas", "conviene", "evitar",
    "utilizar", "usar", "tener",
    "hacer", "identificar", "detectar",
    "reconocer", "conocer", "aprender",
    "protege", "proteger", "riesgos",
    "riesgo", "seguridad", "digital",
    "internet", "puedes", "debes",
    "esto", "estas", "estos",
    "ese", "esta", "este",
    "solo", "mucho", "muy",
    "forma", "paso",
}


# ==========================================
# AB-16: IDENTIFICAR RIESGO PRINCIPAL
# ==========================================

def identificar_alerta(tema, guion):
    """
    Prioriza el tema principal frente
    a recomendaciones secundarias.
    """

    tema_norm = (
        " " + normalizar(tema) + " "
    )

    guion_norm = (
        " " + normalizar(guion) + " "
    )

    mejor = None
    puntuacion_max = 0

    for regla in REGLAS_ALERTA:
        _, claves, *_ = regla

        puntuacion = 0

        for clave in claves:
            k = (
                " " + normalizar(clave) + " "
            )

            if k in tema_norm:
                puntuacion += (
                    16 + min(12, len(clave))
                )

            elif k in guion_norm:
                puntuacion += 3

        if puntuacion > puntuacion_max:
            mejor = regla
            puntuacion_max = puntuacion

    return mejor


# ==========================================
# AB-16: RESUMIR TEMAS DESCONOCIDOS
# ==========================================

def resumir_tema_alerta(tema):
    limpio = limpiar(tema).strip(
        "¿?¡!.,;: "
    )

    prefijos = (
        r"^(?:buenas|malas) pr[aá]cticas para\s+",
        r"^qu[eé] pr[aá]cticas conviene (?:evitar|seguir) (?:al\s+)?",
        r"^c[oó]mo (?:puedo|podemos|se puede)\s+",
        r"^c[oó]mo\s+",
        r"^por qu[eé]\s+",
        r"^qu[eé] es\s+",
        r"^qu[eé] hacer (?:si|cuando)\s+",
    )

    for patron in prefijos:
        limpio = re.sub(
            patron,
            "",
            limpio,
            count=1,
            flags=re.IGNORECASE
        )

    palabras = limpio.split()[:4]

    while palabras and normalizar(
        palabras[-1]
    ) in {
        "de", "del", "con", "en",
        "por", "para", "al", "a",
        "la", "los", "las"
    }:
        palabras.pop()

    if len(palabras) < 2:
        palabras = [
            p
            for p in re.findall(
                r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9]+",
                tema
            )
            if normalizar(p) not in ALERTA_VACIAS
        ][:4]

    return (
        " ".join(palabras).upper()
        or "SEGURIDAD DIGITAL"
    )


# ==========================================
# AB-16: ELEGIR TEXTO DE MINIATURA
# ==========================================

def contenido_alerta(tema, guion):
    regla = identificar_alerta(
        tema,
        guion
    )

    if regla is not None:
        (
            _,
            _,
            portada,
            apoyo,
            icono,
            titulo
        ) = regla

        return (
            portada,
            apoyo,
            icono,
            titulo
        )

    portada = resumir_tema_alerta(
        tema
    )

    return (
        portada,
        "PROTÉGETE EN INTERNET",
        "escudo",
        None
    )


# ==========================================
# AB-16: MEJORAR TÍTULO DE YOUTUBE
# ==========================================

def titulo_alerta(tema, guion, config):
    """
    Utiliza la IA original, pero sustituye
    títulos genéricos o truncados.
    """

    generado = generar_titulo(
        tema,
        guion,
        config
    )

    n = normalizar(generado)

    peligros = (
        "...",
        "…",
        "alerta digital:",
        "con precaucion",
        "con seguridad",
        "practicas conviene",
        "lo que debes saber",
        "no te lo pierdas",
        "protégete ahora",
        "protegete ahora"
    )

    if (
        validar_titulo(generado, tema)
        and not any(
            p in n or p in generado
            for p in peligros
        )
    ):
        return generado

    _, _, _, sugerido = contenido_alerta(
        tema,
        guion
    )

    if sugerido and validar_titulo(
        sugerido,
        tema
    ):
        return sugerido

    limpio = limpiar(tema).strip(
        "¿?¡! ."
    )

    if len(limpio) > 65:
        palabras = limpio.split()

        while (
            palabras
            and len(" ".join(palabras)) > 65
        ):
            palabras.pop()

        limpio = " ".join(palabras).strip(
            " ,;:"
        )

    return (
        limpio
        or "Consejos prácticos de seguridad digital"
    )


# ==========================================
# AB-16: ICONOS VECTORIALES
# ==========================================

def pintar_icono_alerta(
    d,
    icono,
    centro,
    acento
):
    cx, cy = centro

    blanco = (241, 252, 252, 255)
    sombra = (13, 47, 64, 255)

    d.ellipse(
        (
            cx-255, cy-255,
            cx+255, cy+255
        ),
        fill=(14, 56, 67, 255),
        outline=acento,
        width=10
    )

    # ======================================
    # MÓVIL
    # ======================================

    if icono == "movil":
        d.rounded_rectangle(
            (
                cx-132, cy-207,
                cx+132, cy+207
            ),
            radius=38,
            fill=sombra,
            outline=blanco,
            width=13
        )

        d.rounded_rectangle(
            (
                cx-107, cy-156,
                cx+107, cy+118
            ),
            radius=16,
            fill=(28, 89, 104, 255),
            outline=acento,
            width=8
        )

        d.rounded_rectangle(
            (
                cx-88, cy-70,
                cx+85, cy+20
            ),
            radius=16,
            fill=(18, 60, 78, 255),
            outline=blanco,
            width=6
        )

        for i in range(3):
            d.line(
                (
                    cx-62, cy-43+i*25,
                    cx+54-i*13, cy-43+i*25
                ),
                fill=acento,
                width=9
            )

        d.ellipse(
            (
                cx-9, cy+151,
                cx+9, cy+169
            ),
            fill=blanco
        )

        d.ellipse(
            (
                cx+92, cy-194,
                cx+180, cy-106
            ),
            fill=(251, 184, 74, 255)
        )

        d.text(
            (cx+136, cy-149),
            "!",
            font=fuente(74),
            fill=(22, 31, 43, 255),
            anchor="mm"
        )

    # ======================================
    # CORREO ELECTRÓNICO
    # ======================================

    elif icono == "correo":
        d.rounded_rectangle(
            (
                cx-195, cy-120,
                cx+195, cy+135
            ),
            radius=34,
            fill=sombra,
            outline=acento,
            width=13
        )

        d.line(
            (
                cx-171, cy-98,
                cx, cy+40,
                cx+171, cy-98
            ),
            fill=blanco,
            width=14,
            joint="curve"
        )

        d.ellipse(
            (
                cx+130, cy-199,
                cx+226, cy-103
            ),
            fill=(251, 184, 74, 255)
        )

        d.text(
            (cx+178, cy-149),
            "!",
            font=fuente(80),
            fill=(22, 31, 43, 255),
            anchor="mm"
        )

    # ======================================
    # CANDADO
    # ======================================

    elif icono == "candado":
        d.arc(
            (
                cx-114, cy-179,
                cx+114, cy+50
            ),
            180,
            360,
            fill=acento,
            width=24
        )

        d.rounded_rectangle(
            (
                cx-167, cy-18,
                cx+167, cy+173
            ),
            radius=35,
            fill=sombra,
            outline=blanco,
            width=12
        )

        d.ellipse(
            (
                cx-22, cy+30,
                cx+22, cy+74
            ),
            fill=acento
        )

        d.rectangle(
            (
                cx-11, cy+66,
                cx+11, cy+119
            ),
            fill=acento
        )

    # ======================================
    # CÓDIGO QR
    # ======================================

    elif icono == "qr":
        d.rounded_rectangle(
            (
                cx-175, cy-175,
                cx+175, cy+175
            ),
            radius=18,
            fill=blanco,
            outline=acento,
            width=12
        )

        negro = (13, 44, 57, 255)

        for ox, oy in (
            (-139, -137),
            (67, -137),
            (-139, 69)
        ):
            d.rectangle(
                (
                    cx+ox, cy+oy,
                    cx+ox+86, cy+oy+86
                ),
                outline=negro,
                width=14
            )

            d.rectangle(
                (
                    cx+ox+31,
                    cy+oy+31,
                    cx+ox+54,
                    cy+oy+54
                ),
                fill=negro
            )

        for ox, oy in (
            (16, 18),
            (39, 41),
            (85, 61),
            (35, 97),
            (107, 101),
            (-30, 115),
            (-5, 69),
            (102, -12)
        ):
            d.rectangle(
                (
                    cx+ox,
                    cy+oy,
                    cx+ox+17,
                    cy+oy+17
                ),
                fill=negro
            )

    # ======================================
    # WIFI
    # ======================================

    elif icono == "wifi":
        for radio in (115, 165, 205):
            d.arc(
                (
                    cx-radio, cy-radio,
                    cx+radio, cy+radio
                ),
                207,
                333,
                fill=acento,
                width=24
            )

        d.ellipse(
            (
                cx-24, cy+91,
                cx+24, cy+139
            ),
            fill=blanco
        )

    # ======================================
    # TRIÁNGULO DE ADVERTENCIA
    # ======================================

    elif icono == "alerta":
        d.polygon(
            (
                (cx, cy-202),
                (cx+208, cy+166),
                (cx-208, cy+166)
            ),
            fill=sombra
        )

        d.line(
            (
                cx, cy-184,
                cx+190, cy+155,
                cx-190, cy+155,
                cx, cy-184
            ),
            fill=acento,
            width=18,
            joint="curve"
        )

        d.rounded_rectangle(
            (
                cx-17, cy-82,
                cx+17, cy+58
            ),
            radius=10,
            fill=(251, 184, 74, 255)
        )

        d.ellipse(
            (
                cx-21, cy+99,
                cx+21, cy+141
            ),
            fill=(251, 184, 74, 255)
        )

    # ======================================
    # ESCUDO
    # ======================================

    else:
        d.polygon(
            (
                (cx, cy-210),
                (cx+184, cy-125),
                (cx+149, cy+105),
                (cx, cy+217),
                (cx-149, cy+105),
                (cx-184, cy-125)
            ),
            fill=sombra
        )

        d.line(
            (
                cx, cy-188,
                cx+160, cy-108,
                cx+129, cy+90,
                cx, cy+185,
                cx-129, cy+90,
                cx-160, cy-108,
                cx, cy-188
            ),
            fill=acento,
            width=15,
            joint="curve"
        )

        d.line(
            (
                cx-95, cy-5,
                cx-24, cy+65,
                cx+103, cy-73
            ),
            fill=blanco,
            width=28,
            joint="curve"
        )


# ==========================================
# AB-16: GENERAR MINIATURA
# ==========================================

def crear_miniatura_alerta(
    texto,
    apoyo,
    icono,
    tema
):
    """
    Miniatura vertical 1080 x 1920.

    Frase principal completa.
    Icono relacionado con el riesgo.
    Colores de Alerta Binaria.
    """

    semilla = int(
        hashlib.sha256(
            normalizar(tema).encode()
        ).hexdigest()[:8],
        16
    )

    azul1 = (5, 16, 33)
    azul2 = (7, 48, 65)
    acento = (74, 255, 161, 255)

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO),
        azul1
    )

    d = ImageDraw.Draw(
        imagen,
        "RGBA"
    )

    # ======================================
    # DEGRADADO
    # ======================================

    for y in range(ALTO):
        k = y / max(1, ALTO-1)

        col = tuple(
            round(
                azul1[i]*(1-k)
                + azul2[i]*k
            )
            for i in range(3)
        )

        d.line(
            (0, y, ANCHO, y),
            fill=col,
            width=1
        )

    # ======================================
    # REJILLA DIGITAL
    # ======================================

    for x in range(0, ANCHO, 72):
        d.line(
            (x, 0, x, ALTO),
            fill=(61, 181, 168, 30),
            width=2
        )

    for y in range(0, ALTO, 72):
        d.line(
            (0, y, ANCHO, y),
            fill=(61, 181, 168, 30),
            width=2
        )

    rnd = random.Random(semilla)

    for _ in range(40):
        x = rnd.randrange(40, 1040)
        y = rnd.randrange(160, 1790)

        d.ellipse(
            (
                x-4, y-4,
                x+4, y+4
            ),
            fill=(107, 237, 203, 95)
        )

    # ======================================
    # MARCA DEL CANAL
    # ======================================

    d.rounded_rectangle(
        (70, 95, 1010, 235),
        radius=49,
        fill=(2, 27, 40, 237),
        outline=acento,
        width=6
    )

    d.text(
        (540, 164),
        "ALERTA BINARIA",
        font=fuente(70),
        fill=(235, 255, 255, 255),
        anchor="mm"
    )

    # ======================================
    # ICONO PRINCIPAL
    # ======================================

    pintar_icono_alerta(
        d,
        icono,
        (540, 650),
        acento
    )

    # ======================================
    # FONDO DEL TITULAR
    # ======================================

    d.rounded_rectangle(
        (54, 1045, 1026, 1500),
        radius=42,
        fill=(3, 18, 32, 245),
        outline=(68, 210, 183, 200),
        width=4
    )

    # ======================================
    # TITULAR SIN PALABRAS CORTADAS
    # ======================================

    texto = limpiar(texto).upper()

    letra = None
    lineas = None

    for tam in range(160, 74, -5):
        f = fuente(tam)

        candidatas = ajustar_lineas(
            texto,
            d,
            f,
            865
        )

        if (
            len(candidatas) <= 3
            and max(
                d.textbbox(
                    (0, 0),
                    s,
                    font=f
                )[2]
                for s in candidatas
            ) <= 865
        ):
            letra = f
            lineas = candidatas
            break

    if lineas is None:
        raise ValueError(
            "El texto de miniatura es demasiado largo"
        )

    salto = letra.size + 22

    y = (
        1260
        - ((len(lineas)-1)*salto)/2
    )

    for n, linea in enumerate(lineas):
        d.text(
            (
                540,
                int(y+n*salto)
            ),
            linea,
            font=letra,
            fill=(255, 255, 255, 255),
            anchor="mm",
            stroke_width=5,
            stroke_fill=(2, 14, 25, 255)
        )

    # ======================================
    # MENSAJE SECUNDARIO
    # ======================================

    d.rounded_rectangle(
        (70, 1540, 1010, 1675),
        radius=32,
        fill=(3, 25, 39, 245),
        outline=acento,
        width=4
    )

    apoyo = limpiar(apoyo).upper()

    for tam in range(55, 32, -2):
        f = fuente(tam)

        if d.textbbox(
            (0, 0),
            apoyo,
            font=f
        )[2] <= 850:
            break

    d.text(
        (540, 1607),
        apoyo,
        font=f,
        fill=acento,
        anchor="mm"
    )

    # ======================================
    # PIE DE MINIATURA
    # ======================================

    d.text(
        (540, 1815),
        "APRENDE A PROTEGERTE",
        font=fuente(37),
        fill=(201, 232, 236, 255),
        anchor="mm"
    )

    # ======================================
    # GUARDAR JPEG
    # ======================================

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
    # GENERAR PRESENTACIÓN SEGÚN CANAL
    # ======================================

    if args.canal == "dato_nebular":
        titulo = generar_titulo_dato_nebular(
            tema,
            guion
        )

        texto_miniatura = generar_texto_miniatura(
            tema,
            config
        )

    else:
        titulo = titulo_alerta(
            tema,
            guion,
            config
        )

        (
            texto_miniatura,
            apoyo_alerta,
            icono_alerta,
            _
        ) = contenido_alerta(
            tema,
            guion
        )

    # ======================================
    # GUARDAR TÍTULO
    # ======================================

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    TITULO.write_text(
        titulo,
        encoding="utf-8"
    )

    # ======================================
    # GUARDAR MINIATURA
    # ======================================

    if args.canal == "dato_nebular":
        crear_miniatura(
            texto_miniatura,
            config
        )

    else:
        crear_miniatura_alerta(
            texto_miniatura,
            apoyo_alerta,
            icono_alerta,
            tema
        )

    # ======================================
    # MOSTRAR RESULTADO
    # ======================================

    print("==============================")
    print("PRESENTACIÓN GENERADA")
    print("==============================")

    print(
        "Canal:",
        config["nombre"]
    )

    print(
        "Título:",
        titulo
    )

    print(
        "Texto miniatura:",
        texto_miniatura
    )

    print(
        "Archivo:",
        MINIATURA
    )

    print(
        "Resolución:",
        ANCHO,
        "x",
        ALTO
    )


if __name__ == "__main__":
    main()
