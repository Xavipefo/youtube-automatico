# generar_presentacion.py — AB-27
# Alerta Binaria: títulos, miniaturas e iconos específicos.
# Dato Nebular: conserva su lógica de generación.

import argparse
import random
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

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
        "NFD", texto.casefold()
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
            modelos = sorted(carpeta.glob("*.gguf"))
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

    for nombre in ["llama-cli", "llama-completion"]:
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
        titulo = config["respaldo"] + tema.lower()

    if len(titulo) > 65:
        titulo = titulo[:62].rsplit(" ", 1)[0] + "..."

    return titulo


def validar_titulo(titulo, tema):
    titulo = limpiar(titulo).strip('"“”')

    if not 12 <= len(titulo) <= 65:
        return False

    if not re.search(
        r"[a-záéíóúñ]", titulo, re.IGNORECASE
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

    if any(frase in texto for frase in prohibidos):
        return False

    if any(
        simbolo in titulo
        for simbolo in ["<", ">", "{", "}", "#", "*"]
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
    modelo = buscar_modelo()
    ejecutable = buscar_llama()
    respaldo = titulo_respaldo(tema, config)

    if modelo is None or ejecutable is None:
        print("AVISO: IA no disponible.")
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
            check=False,
        )

        if resultado.returncode != 0:
            raise RuntimeError(resultado.stderr[-1000:])

        texto = re.sub(
            r"<think>.*?</think>",
            "",
            resultado.stdout,
            flags=re.DOTALL | re.IGNORECASE,
        )

        if re.search(r"<think>", texto, re.IGNORECASE):
            raise ValueError("Razonamiento incompleto")

        coincidencias = re.findall(
            r"(?im)^\s*TITULO_FINAL\s*:\s*(.+?)\s*$",
            texto,
        )

        if len(coincidencias) != 1:
            raise ValueError("Título no identificado")

        titulo = coincidencias[0].strip().strip('"“”')

        if not validar_titulo(titulo, tema):
            raise ValueError("Título no válido")

        return titulo

    except Exception as error:
        print("Título de IA rechazado:", error)
        return respaldo


# ==========================================
# DATO NEBULAR: LÓGICA ORIGINAL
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
        r"[a-z0-9]+", normalizar(texto)
    )
    siglas = {"sol", "adn", "arn", "gps", "dns"}

    return {
        token
        for token in tokens
        if (len(token) >= 4 or token in siglas)
        and token not in PALABRAS_GENERICAS
    }


def mismo_asunto(titulo, tema):
    asunto = palabras_clave(tema)
    titulo_palabras = palabras_clave(titulo)

    if not asunto:
        return True

    for a in asunto:
        for b in titulo_palabras:
            if a == b or (
                len(a) >= 6
                and len(b) >= 6
                and a[:5] == b[:5]
            ):
                return True

    return False


def titulo_respaldo_nebular(tema):
    tema = limpiar(tema).strip("¿?¡! .")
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

    if titulo.startswith("¿") != titulo.endswith("?"):
        return False

    if titulo.startswith("¡") != titulo.endswith("!"):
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

    if any(frase in texto for frase in publicidad):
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
            "Título de respaldo:", respaldo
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
            check=False,
        )

        if resultado.returncode != 0:
            raise RuntimeError(resultado.stderr[-1000:])

        texto = re.sub(
            r"<think>.*?</think>",
            "",
            resultado.stdout,
            flags=re.DOTALL | re.IGNORECASE,
        )

        if re.search(r"</?think>", texto, re.IGNORECASE):
            raise ValueError(
                "Qwen3 devolvió razonamiento incompleto"
            )

        coincidencias = re.findall(
            r"(?im)^\s*TITULO_FINAL\s*:\s*(.+?)\s*$",
            texto,
        )

        if len(coincidencias) != 1:
            raise ValueError("No se identificó un único título")

        titulo = limpiar(
            coincidencias[0]
        ).strip('"“”')

        if not validar_titulo_nebular(titulo, tema):
            raise ValueError(
                "Título rechazado por calidad"
            )

        print(
            "Título de Dato Nebular generado con IA:",
            titulo
        )

        return titulo

    except Exception as error:
        print("Título de IA rechazado:", error)
        return respaldo


# ==========================================
# MINIATURAS ORIGINALES DE DATO NEBULAR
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
        if palabra.lower().strip("¿?¡!.,")
        not in ignorar
    ]

    texto = " ".join(relevantes[:5])

    if not texto:
        texto = config["miniatura_respaldo"]

    return texto.upper().strip("¿?¡!., ")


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


def dibujar_degradado(dibujo, color1, color2):
    for y in range(ALTO):
        t = y / (ALTO - 1)

        color = tuple(
            int(color1[i] * (1 - t) + color2[i] * t)
            for i in range(3)
        )

        dibujo.line(
            (0, y, ANCHO, y),
            fill=color,
            width=1,
        )


def decorar_espacio(dibujo):
    for _ in range(130):
        x = random.randint(0, ANCHO - 1)
        y = random.randint(0, ALTO - 1)
        radio = random.randint(1, 4)

        dibujo.ellipse(
            (
                x - radio,
                y - radio,
                x + radio,
                y + radio,
            ),
            fill=(
                255, 255, 255,
                random.randint(60, 180)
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
    verde = (74, 255, 161, 105)
    verde_suave = (74, 255, 161, 40)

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
        x = random.randint(40, 1030)
        y = random.randint(80, 900)
        largo = random.randint(50, 190)
        direccion = random.choice([-1, 1])

        final_x = max(
            20, min(1060, x + direccion * largo)
        )

        dibujo.line(
            [(x, y), (final_x, y)],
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
            fill=(74, 255, 161, 180),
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


def crear_miniatura(texto, config):
    color1, color2 = random.choice(config["colores"])

    imagen = Image.new(
        "RGB", (ANCHO, ALTO)
    )

    dibujo = ImageDraw.Draw(imagen, "RGBA")

    dibujar_degradado(
        dibujo, color1, color2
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
        tipografia = fuente(tamano)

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
    altura_total = len(lineas) * altura_linea
    y = 1240 - altura_total // 2

    for linea in lineas:
        caja = dibujo.textbbox(
            (0, 0),
            linea,
            font=tipografia,
        )

        ancho_texto = caja[2] - caja[0]
        x = (ANCHO - ancho_texto) // 2

        dibujo.text(
            (x, y),
            linea,
            font=tipografia,
            fill=(255, 255, 255, 255),
            stroke_width=7,
            stroke_fill=(0, 0, 0, 255),
        )

        y += altura_linea

    dibujo.rounded_rectangle(
        (90, 1640, 990, 1790),
        radius=35,
        fill=(0, 0, 0, 190),
    )

    nombre = config["nombre"]
    tamano_nombre = 65
    tipografia_nombre = fuente(tamano_nombre)

    while tamano_nombre > 30:
        caja = dibujo.textbbox(
            (0, 0),
            nombre,
            font=tipografia_nombre,
        )

        if caja[2] - caja[0] <= 830:
            break

        tamano_nombre -= 3
        tipografia_nombre = fuente(tamano_nombre)

    caja = dibujo.textbbox(
        (0, 0),
        nombre,
        font=tipografia_nombre,
    )

    x = (ANCHO - (caja[2] - caja[0])) // 2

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
# AB-27: CATEGORÍAS
# ==========================================

# Cada regla:
# (ID, términos, texto principal, texto secundario,
#  icono, título de YouTube)

REGLAS_AB27 = [
    (
        "chats_desconocidos",
        (
            "chat con desconocidos",
            "chats de desconocidos",
            "chats con desconocidos",
            "conversaciones con desconocidos",
            "hablar con desconocidos",
            "te escribe un desconocido",
            "mensajes de desconocidos",
            "personas que no conoces",
            "perfiles desconocidos",
        ),
        "¿QUIÉN TE ESCRIBE?",
        "OJO CON DESCONOCIDOS",
        "chat",
        "¿Te escribe un desconocido? Revisa estas señales",
    ),
    (
        "codigos",
        (
            "codigo de verificacion",
            "codigos de verificacion",
            "codigo de confirmacion",
            "codigos de confirmacion",
            "codigo temporal",
            "codigos temporales",
            "codigo de acceso",
            "doble factor",
            "dos factores",
            "2fa",
            "mfa",
            "otp",
        ),
        "PROTEGE TU CÓDIGO",
        "NO LO COMPARTAS",
        "candado",
        "Códigos de verificación: qué debes comprobar",
    ),
    (
        "proveedor",
        (
            "proveedor falso",
            "proveedores falsos",
            "proveedor fraudulento",
            "proveedores fraudulentos",
        ),
        "PROVEEDOR FALSO",
        "COMPRUEBA SU IDENTIDAD",
        "alerta",
        "¿Es un proveedor falso? Señales que debes revisar",
    ),
    (
        "enlace",
        (
            "enlace sospechoso",
            "link sospechoso",
            "enlace fraudulento",
            "enlace falso",
            "pulsaste un enlace",
            "abriste un enlace",
        ),
        "ENLACE SOSPECHOSO",
        "COMPRUEBA ANTES DE PULSAR",
        "enlace",
        "¿Has recibido un enlace sospechoso? Qué revisar",
    ),
    (
        "sms",
        (
            "sms falso",
            "sms fraudulento",
            "smishing",
            "mensaje de texto fraudulento",
            "mensaje de texto falso",
            "mensaje falso por sms",
            "sms del banco",
        ),
        "SMS SOSPECHOSO",
        "NO SIGAS EL ENLACE",
        "movil",
        "Cómo reconocer un SMS que podría ser fraudulento",
    ),
    (
        "phishing",
        (
            "phishing",
            "correo falso",
            "correo fraudulento",
            "correo sospechoso",
            "email sospechoso",
            "email falso",
            "correo electronico falso",
        ),
        "CORREO SOSPECHOSO",
        "REVISA EL REMITENTE",
        "correo",
        "Cómo reconocer un correo de phishing",
    ),
    (
        "qr",
        (
            "codigo qr",
            "codigos qr",
            "quishing",
            "qr fraudulento",
            "qr falso",
        ),
        "QR SOSPECHOSO",
        "REVISA A DÓNDE TE LLEVA",
        "qr",
        "Códigos QR sospechosos: qué debes comprobar",
    ),
    (
        "llamada",
        (
            "vishing",
            "llamada sospechosa",
            "llamada falsa",
            "llamada fraudulenta",
            "llamada que suplanta",
            "suplantacion telefonica",
            "te llaman del banco",
        ),
        "LLAMADA SOSPECHOSA",
        "VERIFICA QUIÉN LLAMA",
        "movil",
        "Llamadas sospechosas: cómo comprobar su origen",
    ),
    (
        "empleo",
        (
            "empleo fraudulento",
            "oferta de empleo falsa",
            "oferta de empleo fraudulenta",
            "ofertas de empleo fraudulentas",
            "oferta de trabajo falsa",
            "estafa de empleo",
            "ofertas de trabajo fraudulentas",
        ),
        "OFERTA DE EMPLEO",
        "DESCONFÍA DE LAS PRISAS",
        "alerta",
        "Ofertas de empleo falsas: señales de alerta",
    ),
    (
        "tienda",
        (
            "tienda online falsa",
            "tiendas online falsas",
            "tienda falsa",
            "estafas en tiendas online",
            "tienda online fraudulenta",
            "comercio falso",
            "web de compras falsa",
            "compras online fraudulentas",
        ),
        "TIENDA SOSPECHOSA",
        "REVISA ANTES DE PAGAR",
        "alerta",
        "Cómo identificar una tienda online sospechosa",
    ),
    (
        "paqueteria",
        (
            "estafa de paqueteria",
            "paquete falso",
            "mensaje de paqueteria",
            "entrega de paquete falsa",
            "repartidor falso",
        ),
        "PAQUETE SOSPECHOSO",
        "REVISA EL SEGUIMIENTO",
        "movil",
        "Mensajes de paquetería falsos: cómo reconocerlos",
    ),
    (
        "suplantacion",
        (
            "suplantacion",
            "identidad falsa",
            "robo de identidad",
            "se hacen pasar por",
            "se hace pasar por",
        ),
        "IDENTIDAD FALSA",
        "VERIFICA POR OTRO CANAL",
        "alerta",
        "Suplantación de identidad: qué señales revisar",
    ),
    (
        "contrasenas",
        (
            "contrasena",
            "contrasenas",
            "password",
            "passkey",
            "gestor de contrasenas",
            "gestor de claves",
            "clave de acceso",
        ),
        "CONTRASEÑA SEGURA",
        "NO REUTILICES CLAVES",
        "candado",
        "Cómo proteger tus contraseñas de forma práctica",
    ),
    (
        "wifi",
        (
            "wifi",
            "wi fi",
            "router",
            "red publica",
            "red inalambrica",
            "punto de acceso",
        ),
        "WIFI PÚBLICA",
        "VERIFICA LA RED",
        "wifi",
        "Redes wifi públicas: qué debes comprobar",
    ),
    (
        "malware",
        (
            "malware",
            "ransomware",
            "troyano",
            "virus informatico",
            "software malicioso",
            "archivo malicioso",
        ),
        "ARCHIVO PELIGROSO",
        "EVITA DESCARGAS DUDOSAS",
        "alerta",
        "Archivos sospechosos: cómo reducir los riesgos",
    ),
    (
        "sesiones",
        (
            "token de sesion",
            "tokens de sesion",
            "robo de sesion",
            "cookie de sesion",
            "secuestro de sesion",
            "sesion comprometida",
        ),
        "SESIÓN EN RIESGO",
        "PROTEGE TUS ACCESOS",
        "candado",
        "Sesiones y accesos: riesgos que debes conocer",
    ),
    (
        "copias",
        (
            "backup",
            "copia de seguridad",
            "copias de seguridad",
            "respaldo de datos",
        ),
        "COPIA DE SEGURIDAD",
        "PROTEGE TUS ARCHIVOS",
        "escudo",
        "Copias de seguridad: errores que conviene evitar",
    ),
    (
        "privacidad",
        (
            "privacidad",
            "datos personales",
            "datos privados",
            "permisos de aplicaciones",
            "permisos de apps",
            "rastreadores",
        ),
        "PROTEGE TUS DATOS",
        "REVISA QUÉ COMPARTES",
        "escudo",
        "Cómo proteger tus datos personales en internet",
    ),
    (
        "actualizaciones",
        (
            "actualizacion",
            "actualizaciones",
            "parche de seguridad",
            "parches de seguridad",
            "vulnerabilidad",
        ),
        "ACTUALIZA TU EQUIPO",
        "REVISA LOS PARCHES",
        "candado",
        "Por qué actualizar tus dispositivos es importante",
    ),
    (
        "videollamadas",
        (
            "videollamada",
            "videoconferencia",
            "reunion virtual",
            "reuniones virtuales",
            "zoom",
            "teams",
        ),
        "VIDEOLLAMADA SEGURA",
        "CONTROLA EL ACCESO",
        "chat",
        "Videollamadas: cómo comprobar quién participa",
    ),
    (
        "redes",
        (
            "redes sociales",
            "perfil falso",
            "cuenta falsa en redes",
            "instagram falso",
            "tiktok falso",
        ),
        "PERFIL SOSPECHOSO",
        "REVISA QUIÉN ESTÁ DETRÁS",
        "chat",
        "Perfiles falsos: señales que debes comprobar",
    ),
    (
        "estafa",
        (
            "estafa",
            "fraude",
            "fraudulento",
            "engano",
            "estafador",
        ),
        "POSIBLE ESTAFA",
        "NO TE DEJES PRESIONAR",
        "alerta",
        "Posibles estafas: señales para protegerte",
    ),
]


STOP_AB27 = {
    "que", "como", "para", "por",
    "del", "con", "sobre", "este",
    "esta", "estos", "estas",
    "ante", "tras", "los", "las",
    "una", "uno", "unos", "unas",
    "consejos", "principiantes",
    "practicas", "conviene",
    "utilizar", "usar", "evitar",
    "comprobar", "detectar",
    "reconocer", "identificar",
    "tener", "hacer", "aprende",
    "aprender", "explicacion",
    "seguridad", "digital",
    "internet", "mejorar",
    "riesgos", "riesgo",
    "tiene", "tienen",
    "puede", "pueden",
}


# ==========================================
# AB-27: DETECTAR CATEGORÍA
# ==========================================

def norm_ab27(texto):
    return re.sub(
        r"[^a-z0-9]+",
        " ",
        normalizar(str(texto)),
    ).strip()


def coincide_ab27(texto, clave):
    return (
        " " + norm_ab27(clave) + " "
    ) in (
        " " + norm_ab27(texto) + " "
    )


def identificar_ab27(tema):
    tema_n = norm_ab27(tema)
    puntos = []

    for regla in REGLAS_AB27:
        claves = [
            k for k in regla[1]
            if coincide_ab27(tema_n, k)
        ]

        if claves:
            puntos.append(
                (
                    max(
                        len(norm_ab27(k).split()) * 10
                        + len(k) / 20
                        for k in claves
                    ),
                    regla,
                )
            )

    if puntos:
        puntos.sort(key=lambda x: -x[0])
        return puntos[0][1]

    return None


def portada_ab27(tema):
    regla = identificar_ab27(tema)

    if regla:
        titulo = regla[5]
        apoyo = regla[3]

        if regla[0] == "enlace" and any(
            coincide_ab27(tema, clave)
            for clave in (
                "pulsaste un enlace",
                "abriste un enlace",
                "has pulsado un enlace",
            )
        ):
            titulo = (
                "¿Has pulsado un enlace sospechoso? "
                "Qué revisar"
            )
            apoyo = "NO INTRODUZCAS TUS DATOS"

        return (
            regla[0],
            regla[2],
            apoyo,
            regla[4],
            titulo,
        )

    # Tema sin categoría: utilizar su propio vocabulario.

    palabras = [
        p
        for p in re.findall(
            r"[\wÁÉÍÓÚÜÑáéíóúüñ]+",
            tema,
            flags=re.UNICODE,
        )
        if norm_ab27(p) not in STOP_AB27
    ]

    portada = " ".join(palabras[:4]).upper()

    while len(portada) > 32 and len(portada.split()) > 1:
        portada = " ".join(portada.split()[:-1])

    if not portada:
        portada = "ALERTA DIGITAL"

    tema_limpio = limpiar(tema).strip("¿?¡! .")

    if not tema_limpio:
        titulo = (
            "Consejos de ciberseguridad "
            "para el día a día"
        )

    elif len(tema_limpio) <= 65:
        titulo = tema_limpio[0].upper() + tema_limpio[1:]

    else:
        trozos = tema_limpio.split()

        while trozos and len(" ".join(trozos)) > 65:
            trozos.pop()

        titulo = (
            " ".join(trozos).rstrip(" ,;:")
            or "Consejos de ciberseguridad"
        )

    return (
        "tema_sin_categoria",
        portada,
        "REVISA ESTAS SEÑALES",
        "escudo",
        titulo,
    )


# ==========================================
# AB-27: AJUSTAR TEXTOS
# ==========================================

def ajustar_ab27(
    draw,
    texto,
    caja,
    max_tam=150,
    minimo=32,
    max_lineas=3,
):
    x1, y1, x2, y2 = caja
    ancho = x2 - x1
    alto = y2 - y1

    for tam in range(max_tam, minimo - 1, -2):
        f = fuente(tam)
        lineas = []
        actual = ""

        for palabra in texto.split():
            prueba = (actual + " " + palabra).strip()

            b = draw.textbbox(
                (0, 0),
                prueba,
                font=f,
            )

            if actual and b[2] - b[0] > ancho:
                lineas.append(actual)
                actual = palabra
            else:
                actual = prueba

        if actual:
            lineas.append(actual)

        paso = round(tam * 1.20)

        alto_texto = (
            (len(lineas) - 1) * paso
            + tam * 1.15
        )

        cabe_ancho = all(
            draw.textbbox(
                (0, 0),
                linea,
                font=f,
            )[2] <= ancho
            for linea in lineas
        )

        if (
            0 < len(lineas) <= max_lineas
            and alto_texto <= alto
            and cabe_ancho
        ):
            return f, lineas, paso

    raise ValueError(
        "AB-27: texto demasiado largo: " + texto
    )


# ==========================================
# AB-27: ICONOS
# ==========================================

def icono_ab27(d, icono, cx, cy, acento):
    blanco = (239, 252, 252, 255)

    d.ellipse(
        (
            cx - 235,
            cy - 235,
            cx + 235,
            cy + 235,
        ),
        fill=(10, 52, 67, 255),
        outline=acento,
        width=10,
    )

    if icono == "chat":
        d.rounded_rectangle(
            (
                cx - 112, cy - 192,
                cx + 112, cy + 193,
            ),
            radius=29,
            fill=(17, 62, 79, 255),
            outline=blanco,
            width=11,
        )

        d.rounded_rectangle(
            (
                cx - 92, cy - 150,
                cx + 92, cy + 124,
            ),
            radius=16,
            fill=(27, 90, 103, 255),
        )

        d.rounded_rectangle(
            (
                cx - 72, cy - 105,
                cx + 53, cy - 32,
            ),
            radius=17,
            fill=acento,
        )

        d.rounded_rectangle(
            (
                cx - 40, cy - 4,
                cx + 78, cy + 65,
            ),
            radius=17,
            fill=blanco,
        )

        d.text(
            (cx - 9, cy - 68),
            "…",
            font=fuente(56),
            fill=(12, 40, 51),
            anchor="mm",
        )

        d.text(
            (cx + 17, cy + 29),
            "?",
            font=fuente(56),
            fill=(12, 40, 51),
            anchor="mm",
        )

    elif icono == "movil":
        d.rounded_rectangle(
            (
                cx - 111, cy - 187,
                cx + 111, cy + 187,
            ),
            radius=30,
            fill=(17, 62, 79, 255),
            outline=blanco,
            width=11,
        )

        d.rounded_rectangle(
            (
                cx - 88, cy - 145,
                cx + 88, cy + 108,
            ),
            radius=15,
            fill=(32, 89, 109, 255),
            outline=acento,
            width=7,
        )

        for p in (-65, -22, 21):
            d.line(
                (
                    cx - 54, cy + p,
                    cx + 49, cy + p,
                ),
                fill=blanco,
                width=8,
            )

        d.ellipse(
            (
                cx - 9, cy + 144,
                cx + 9, cy + 162,
            ),
            fill=acento,
        )

    elif icono == "correo":
        d.rounded_rectangle(
            (
                cx - 185, cy - 117,
                cx + 185, cy + 128,
            ),
            radius=30,
            fill=(22, 74, 91, 255),
            outline=acento,
            width=12,
        )

        d.line(
            (
                cx - 164, cy - 100,
                cx, cy + 36,
                cx + 164, cy - 100,
            ),
            fill=blanco,
            width=14,
            joint="curve",
        )

    elif icono == "candado":
        d.arc(
            (
                cx - 110, cy - 177,
                cx + 110, cy + 44,
            ),
            180,
            360,
            fill=acento,
            width=23,
        )

        d.rounded_rectangle(
            (
                cx - 149, cy - 17,
                cx + 149, cy + 153,
            ),
            radius=32,
            fill=(24, 77, 87, 255),
            outline=blanco,
            width=11,
        )

        d.ellipse(
            (
                cx - 17, cy + 33,
                cx + 17, cy + 67,
            ),
            fill=acento,
        )

        d.rectangle(
            (
                cx - 9, cy + 55,
                cx + 9, cy + 113,
            ),
            fill=acento,
        )

    elif icono == "qr":
        d.rounded_rectangle(
            (
                cx - 163, cy - 163,
                cx + 163, cy + 163,
            ),
            radius=15,
            fill=blanco,
            outline=acento,
            width=10,
        )

        for xx, yy in (
            (-130, -130),
            (53, -130),
            (-130, 53),
        ):
            d.rectangle(
                (
                    cx + xx,
                    cy + yy,
                    cx + xx + 79,
                    cy + yy + 79,
                ),
                outline=(13, 53, 65),
                width=12,
            )

            d.rectangle(
                (
                    cx + xx + 28,
                    cy + yy + 28,
                    cx + xx + 52,
                    cy + yy + 52,
                ),
                fill=(13, 53, 65),
            )

        for xx, yy in (
            (6, 6),
            (40, 18),
            (71, 56),
            (20, 82),
            (86, 100),
        ):
            d.rectangle(
                (
                    cx + xx,
                    cy + yy,
                    cx + xx + 17,
                    cy + yy + 17,
                ),
                fill=(13, 53, 65),
            )

    elif icono == "wifi":
        for radio in (85, 135, 185):
            d.arc(
                (
                    cx - radio,
                    cy - radio,
                    cx + radio,
                    cy + radio,
                ),
                210,
                330,
                fill=acento,
                width=22,
            )

        d.ellipse(
            (
                cx - 23, cy + 81,
                cx + 23, cy + 127,
            ),
            fill=blanco,
        )

    elif icono == "enlace":
        for desplazamiento in (-66, 66):
            d.rounded_rectangle(
                (
                    cx + desplazamiento - 95,
                    cy - 62,
                    cx + desplazamiento + 95,
                    cy + 61,
                ),
                radius=54,
                outline=acento,
                width=22,
            )

        d.line(
            (
                cx - 61, cy + 6,
                cx + 61, cy + 6,
            ),
            fill=blanco,
            width=19,
        )

    elif icono == "alerta":
        d.polygon(
            (
                (cx, cy - 181),
                (cx + 193, cy + 162),
                (cx - 193, cy + 162),
            ),
            fill=(24, 70, 78, 255),
        )

        d.line(
            (
                cx, cy - 169,
                cx + 177, cy + 150,
                cx - 177, cy + 150,
                cx, cy - 169,
            ),
            fill=acento,
            width=18,
            joint="curve",
        )

        d.rounded_rectangle(
            (
                cx - 15, cy - 60,
                cx + 15, cy + 65,
            ),
            radius=9,
            fill=(250, 199, 94, 255),
        )

        d.ellipse(
            (
                cx - 19, cy + 101,
                cx + 19, cy + 139,
            ),
            fill=(250, 199, 94, 255),
        )

    else:
        pts = (
            (cx, cy - 191),
            (cx + 165, cy - 110),
            (cx + 139, cy + 84),
            (cx, cy + 193),
            (cx - 139, cy + 84),
            (cx - 165, cy - 110),
        )

        d.polygon(
            pts,
            fill=(24, 81, 83, 255),
        )

        d.line(
            pts + (pts[0],),
            fill=acento,
            width=16,
            joint="curve",
        )

        d.line(
            (
                cx - 82, cy - 5,
                cx - 25, cy + 52,
                cx + 91, cy - 67,
            ),
            fill=blanco,
            width=25,
            joint="curve",
        )


# ==========================================
# AB-27: CREAR MINIATURA
# ==========================================

def crear_miniatura_ab27(
    principal,
    apoyo,
    icono,
    tema,
):
    acento = (69, 243, 168, 255)
    tono1 = (5, 16, 32)
    tono2 = (7, 49, 62)

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO),
    )

    d = ImageDraw.Draw(
        imagen,
        "RGBA",
    )

    # Degradado.

    for y in range(ALTO):
        p = y / max(1, ALTO - 1)

        color = tuple(
            round(
                tono1[k] * (1 - p)
                + tono2[k] * p
            )
            for k in range(3)
        )

        d.line(
            (0, y, ANCHO, y),
            fill=color,
        )

    # Rejilla.

    for x in range(0, ANCHO, 72):
        d.line(
            (x, 0, x, ALTO),
            fill=(61, 171, 153, 30),
            width=2,
        )

    for y in range(0, ALTO, 72):
        d.line(
            (0, y, ANCHO, y),
            fill=(61, 171, 153, 30),
            width=2,
        )

    # Nombre del canal.

    d.rounded_rectangle(
        (70, 102, 1010, 232),
        radius=41,
        fill=(3, 26, 39, 245),
        outline=acento,
        width=5,
    )

    d.text(
        (ANCHO // 2, 166),
        "ALERTA BINARIA",
        font=fuente(66),
        fill=(241, 254, 255),
        anchor="mm",
    )

    # Icono principal.

    icono_ab27(
        d,
        icono,
        ANCHO // 2,
        647,
        acento,
    )

    # Recuadro del titular.

    d.rounded_rectangle(
        (55, 1045, 1025, 1500),
        radius=41,
        fill=(3, 18, 32, 252),
        outline=(61, 203, 173, 225),
        width=5,
    )

    titular = limpiar(principal).upper()

    f, filas, paso = ajustar_ab27(
        d,
        titular,
        (113, 1115, 967, 1435),
        max_tam=146,
        minimo=36,
        max_lineas=3,
    )

    ycentro = 1275

    for i, linea in enumerate(filas):
        y = round(
            ycentro
            + (
                i - (len(filas) - 1) / 2
            ) * paso
        )

        d.text(
            (540, y),
            linea,
            font=f,
            anchor="mm",
            fill=(255, 255, 255),
            stroke_width=5,
            stroke_fill=(1, 14, 22),
        )

    # Recuadro secundario.

    d.rounded_rectangle(
        (75, 1540, 1005, 1685),
        radius=28,
        fill=(3, 23, 38, 250),
        outline=acento,
        width=4,
    )

    apoyo = limpiar(apoyo).upper()

    f, filas, paso = ajustar_ab27(
        d,
        apoyo,
        (121, 1566, 959, 1657),
        max_tam=58,
        minimo=28,
        max_lineas=2,
    )

    for i, linea in enumerate(filas):
        y = round(
            1613
            + (
                i - (len(filas) - 1) / 2
            ) * paso
        )

        d.text(
            (540, y),
            linea,
            font=f,
            anchor="mm",
            fill=acento,
        )

    # Pie de la miniatura.

    d.text(
        (540, 1812),
        "APRENDE A PROTEGERTE",
        font=fuente(35),
        fill=(210, 236, 237),
        anchor="mm",
    )

    MINIATURA.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    imagen.save(
        MINIATURA,
        format="JPEG",
        quality=93,
        optimize=True,
    )


# ==========================================
# AB-27: PRESENTACIÓN ALERTA BINARIA
# ==========================================

def main_alerta_ab27(tema, guion):
    (
        identificador,
        titular,
        apoyo,
        icono,
        titulo,
    ) = portada_ab27(tema)

    if not validar_titulo(titulo, tema):
        raise ValueError(
            "AB-27: no se pudo generar "
            "un título válido: " + titulo
        )

    crear_miniatura_ab27(
        titular,
        apoyo,
        icono,
        tema,
    )

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    TITULO.write_text(
        titulo,
        encoding="utf-8",
    )

    print(
        "AB-27: categoría:",
        identificador,
        "| título:",
        titulo,
        "| portada:",
        titular,
        "| archivo:",
        MINIATURA,
        flush=True,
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

    guion_normalizado = normalizar(guion)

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

    if args.canal == "alerta_binaria":
        return main_alerta_ab27(
            tema, guion
        )

    # Dato Nebular continúa usando
    # su generación original.

    titulo = generar_titulo_dato_nebular(
        tema, guion
    )

    texto_miniatura = generar_texto_miniatura(
        tema, config
    )

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    TITULO.write_text(
        titulo,
        encoding="utf-8",
    )

    crear_miniatura(
        texto_miniatura,
        config,
    )

    print("==============================")
    print("PRESENTACION GENERADA")
    print("==============================")
    print("Canal:", config["nombre"])
    print("Título:", titulo)
    print("Texto miniatura:", texto_miniatura)
    print("Archivo:", MINIATURA)
    print("Resolución:", ANCHO, "x", ALTO)


if __name__ == "__main__":
    main()
