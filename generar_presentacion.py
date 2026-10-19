
import random
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


# ==========================================
# CONFIGURACION
# ==========================================

TEMA = Path("guiones/tema_actual.txt")
GUION = Path("guiones/guion.txt")
TITULO = Path("guiones/titulo.txt")
MINIATURA = Path("videos/miniatura.jpg")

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


# ==========================================
# FUNCIONES GENERALES
# ==========================================

def limpiar(texto):
    return re.sub(r"\s+", " ", texto).strip()


def fuente(tamano):
    for ruta in FUENTES:
        if Path(ruta).exists():
            return ImageFont.truetype(ruta, tamano)

    return ImageFont.load_default()


# ==========================================
# BUSCAR QWEN3 Y LLAMA.CPP
# ==========================================

def buscar_modelo():
    candidatos = [
        Path("modelo.gguf"),
        Path("modelos/modelo.gguf"),
        Path("models/modelo.gguf"),
    ]

    for ruta in candidatos:
        if ruta.is_file():
            return ruta

    for carpeta in [
        Path("modelos"),
        Path("models"),
        Path("."),
    ]:
        if carpeta.exists():
            modelos = sorted(carpeta.glob("*.gguf"))

            if modelos:
                return modelos[0]

    return None


def buscar_llama():
    candidatos = [
        Path("llama.cpp/build/bin/llama-cli"),
        Path("llama.cpp/build/bin/llama-completion"),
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
# TITULO DE RESPALDO
# ==========================================

def titulo_respaldo(tema):
    tema = limpiar(tema).rstrip(".!?")
    normalizado = tema.lower()

    if normalizado.startswith(("por qué ", "por que ")):
        titulo = "¿Por qué " + tema[8:] + "?"

    elif normalizado.startswith(("cómo ", "como ")):
        titulo = "¿Cómo " + tema[5:] + "?"

    elif normalizado.startswith(("qué ", "que ")):
        titulo = "¿Qué " + tema[4:] + "?"

    elif normalizado.startswith(("cuál ", "cual ")):
        titulo = "¿Cuál " + tema[5:] + "?"

    else:
        titulo = "La ciencia detrás de " + tema.lower()

    if len(titulo) > 65:
        titulo = titulo[:62].rsplit(" ", 1)[0] + "..."

    return titulo


# ==========================================
# GENERAR TITULO CON IA
# ==========================================

def generar_titulo(tema, guion):
    modelo = buscar_modelo()
    ejecutable = buscar_llama()

    if modelo is None or ejecutable is None:
        print("AVISO: IA no disponible.")
        return titulo_respaldo(tema)

    prompt = f"""
/no_think

Eres un experto en crear titulos atractivos
para YouTube Shorts de divulgacion cientifica.

TEMA:
{tema}

GUION:
{guion[:2500]}

INSTRUCCIONES:

- Genera UN SOLO titulo en español.
- Maximo 65 caracteres.
- Debe despertar mucha curiosidad.
- Prioriza preguntas intrigantes y sorprendentes.
- Utiliza lenguaje natural y correcto.
- Puedes añadir un emoji relacionado.
- No utilices "Descubre" ni "Sabias que".
- No reveles toda la respuesta.
- No inventes datos ni afirmaciones.
- El titulo debe corresponder al guion.
- No incluyas hashtags ni explicaciones.

Ejemplo de respuesta:
TITULO_FINAL: ¿Cómo sabe una brújula dónde está el norte?

Ahora responde con este formato exacto:
TITULO_FINAL: titulo generado
"""

    try:
        comando = [
            ejecutable,
            "-m", str(modelo.resolve()),
            "-p", prompt,
            "-n", "220",
            "-c", "4096",
            "--temp", "0.8",
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings",
        ]

        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=240,
        )

        if resultado.returncode != 0:
            raise RuntimeError(
                resultado.stderr[-1000:]
            )

        texto = resultado.stdout

        # Eliminar razonamiento interno de Qwen3
        texto = re.sub(
            r"<think>.*?</think>",
            "",
            texto,
            flags=re.DOTALL | re.IGNORECASE,
        )

        # Buscar solo el titulo marcado
        coincidencias = re.findall(
            r"(?im)^\s*TITULO_FINAL\s*:\s*(.+?)\s*$",
            texto,
        )

        for candidato in coincidencias:
            titulo = candidato.strip().strip('"“”')

            # Rechazar mensajes tecnicos
            prohibidos = (
                "loading",
                "model",
                "llama",
                "error",
                "titulo_final",
                "título_final",
            )

            if any(
                palabra in titulo.lower()
                for palabra in prohibidos
            ):
                continue

            if not 15 <= len(titulo) <= 65:
                continue

            if not re.search(
                r"[a-záéíóúñ]",
                titulo,
                re.IGNORECASE,
            ):
                continue

            print("Titulo generado con IA:", titulo)
            return titulo

        print(
            "AVISO: Qwen3 no devolvio "
            "un titulo valido."
        )

    except Exception as error:
        print(
            "AVISO: Error generando titulo:",
            error,
        )

    # Si falla la IA, usar respaldo
    titulo = titulo_respaldo(tema)

    print(
        "Titulo generado con respaldo:",
        titulo,
    )

    return titulo


# ==========================================
# TEXTO DE LA MINIATURA
# ==========================================

def generar_texto_miniatura(tema):
    palabras = limpiar(tema).split()

    ignorar = {
        "por", "que", "qué", "como", "cómo",
        "funcionan", "funciona", "se", "forman",
        "forma", "los", "las", "el", "la",
        "un", "una", "de", "del", "en",
        "es", "son", "para", "con",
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
            (0, 0),
            prueba,
            font=tipografia,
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


# ==========================================
# CREAR MINIATURA VERTICAL
# ==========================================

def crear_miniatura(texto):
    color1, color2 = random.choice(COLORES)

    imagen = Image.new("RGB", (ANCHO, ALTO))
    dibujo = ImageDraw.Draw(imagen, "RGBA")

    # Fondo degradado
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

    # Estrellas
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
                255,
                255,
                255,
                random.randint(60, 180),
            ),
        )

    # Planeta decorativo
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

    # Fondo del texto principal
    dibujo.rounded_rectangle(
        (45, 980, 1035, 1500),
        radius=45,
        fill=(0, 0, 0, 190),
    )

    # Ajustar tamaño del texto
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

    # Nombre del canal
    dibujo.rounded_rectangle(
        (90, 1640, 990, 1790),
        radius=35,
        fill=(0, 0, 0, 190),
    )

    nombre = "DATO NEBULAR"
    tipografia_nombre = fuente(65)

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
        fill=(255, 221, 75, 255),
    )

    # Guardar miniatura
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

    if not tema:
        raise RuntimeError("El tema esta vacio.")

    if len(guion.split()) < 40:
        raise RuntimeError(
            "El guion es demasiado corto."
        )

    # Generar titulo con IA o respaldo
    titulo = generar_titulo(tema, guion)

    # Generar texto para miniatura
    texto_miniatura = generar_texto_miniatura(tema)

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    TITULO.write_text(
        titulo,
        encoding="utf-8",
    )

    # Generar miniatura vertical
    crear_miniatura(texto_miniatura)

    print("==============================")
    print("PRESENTACION GENERADA")
    print("==============================")
    print("Titulo:", titulo)
    print("Texto miniatura:", texto_miniatura)
    print("Archivo miniatura:", MINIATURA)
    print("Resolucion:", ANCHO, "x", ALTO)


if __name__ == "__main__":
    main()
