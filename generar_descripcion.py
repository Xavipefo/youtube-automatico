
import re
import subprocess
import unicodedata
from pathlib import Path

# ==========================================
# CONFIGURACION
# ==========================================

GUION = Path("guiones/guion.txt")
TEMA = Path("guiones/tema_actual.txt")
TITULO = Path("guiones/titulo.txt")
SALIDA = Path("guiones/descripcion.txt")

MODELO = Path("modelo.gguf")
LLAMA = Path("llama.cpp/build/bin/llama-cli")

BASE = (
    "¿Te apasiona descubrir curiosidades científicas?\n"
    "Suscríbete a Dato Nebular para descubrir algo nuevo."
)


# ==========================================
# LEER ARCHIVOS
# ==========================================

def leer(ruta):
    if ruta.is_file():
        return ruta.read_text(
            encoding="utf-8"
        ).strip()
    return ""


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        texto.lower()
    )

    return "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


# ==========================================
# LIMPIAR RESPUESTA DE QWEN3
# ==========================================

def limpiar_respuesta(texto):
    # Eliminar razonamiento interno.
    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.DOTALL | re.IGNORECASE,
    )

    texto = re.sub(
        r"<think>.*",
        "",
        texto,
        flags=re.DOTALL | re.IGNORECASE,
    )

    # Eliminar tokens especiales.
    texto = re.sub(
        r"<\|[^>]+\|>",
        "",
        texto,
    )

    # Eliminar secuencias ANSI.
    texto = re.sub(
        r"\x1b\[[0-9;]*m",
        "",
        texto,
    )

    texto = texto.strip()

    # Quitar encabezados si aparecen.
    texto = re.sub(
        r"^(resumen|descripcion|respuesta)\s*:\s*",
        "",
        texto,
        flags=re.IGNORECASE,
    )

    # Quitar posibles hashtags.
    texto = re.sub(
        r"(?<!\w)#[\w]+",
        "",
        texto,
    )

    # Unificar espacios.
    texto = " ".join(texto.split())

    return texto.strip().strip('"')


# ==========================================
# VALIDAR RESUMEN
# ==========================================

def validar_resumen(resumen, guion):
    if not resumen:
        return False

    texto = normalizar(resumen)

    prohibidos = [
        "truncated",
        "tokens predicted",
        "prompt tokens",
        "generation time",
        "llama.cpp",
        "como modelo",
        "no puedo",
        "instrucciones:",
        "guion:",
        "tema:",
        "titulo:",
        "de curiosidades cientificas en espanol",
        "suscribete a dato nebular",
        "devuelve exclusivamente",
    ]

    if any(
        expresion in texto
        for expresion in prohibidos
    ):
        return False

    palabras = resumen.split()

    if not 12 <= len(palabras) <= 55:
        return False

    # Comprobar que tenga contenido relacionado
    # con el guion.
    palabras_guion = set(
        re.findall(
            r"[a-záéíóúñü]{5,}",
            normalizar(guion),
        )
    )

    palabras_resumen = set(
        re.findall(
            r"[a-záéíóúñü]{5,}",
            texto,
        )
    )

    coincidencias = (
        palabras_guion & palabras_resumen
    )

    if len(coincidencias) < 2:
        return False

    # Rechazar respuestas con varias lineas
    # de instrucciones o listas.
    if re.search(
        r"(^|\s)\d+[.)]\s",
        resumen,
    ):
        return False

    return True


# ==========================================
# GENERAR RESUMEN CON QWEN3
# ==========================================

def generar_resumen_ia(tema, titulo, guion):
    prompt = f"""
/no_think

Escribe un resumen breve en español
del siguiente video científico.

TÍTULO:
{titulo}

TEMA:
{tema}

CONTENIDO:
{guion[:1800]}

REGLAS:
Escribe una o dos frases.
Utiliza entre 20 y 40 palabras.
Explica de qué trata el video.
No copies la introducción del canal.
No incluyas hashtags.
No incluyas llamadas a suscribirse.
No inventes información.
Devuelve solamente el resumen.

/no_think
""".strip()

    comando = [
        str(LLAMA),
        "-m", str(MODELO),
        "-p", prompt,
        "-n", "120",
        "-c", "4096",
        "--temp", "0.3",
        "--no-display-prompt",
    ]

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            "Qwen3 ha fallado: "
            + resultado.stderr[-500:]
        )

    respuesta = resultado.stdout

    # Conservar solamente el texto anterior
    # a posibles estadisticas de llama.cpp.
    respuesta = re.split(
        r"\n(?:llama_perf_|prompt eval|eval time)",
        respuesta,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]

    resumen = limpiar_respuesta(respuesta)

    if not validar_resumen(resumen, guion):
        raise ValueError(
            "Qwen3 devolvio un resumen no valido."
        )

    return resumen


# ==========================================
# RESUMEN ALTERNATIVO
# ==========================================

def generar_resumen_alternativo(
    titulo,
    guion
):
    # Eliminar posibles etiquetas y encabezados.
    texto = re.sub(
        r"<[^>]+>",
        " ",
        guion,
    )

    texto = re.sub(
        r"\([^)]*truncated[^)]*\)",
        "",
        texto,
        flags=re.IGNORECASE,
    )

    texto = " ".join(texto.split())

    # Separar frases del guion.
    frases = re.split(
        r"(?<=[.!?])\s+",
        texto,
    )

    prohibidos = [
        "suscribete",
        "dato nebular",
        "curiosidades cientificas en espanol",
        "la ciencia esta llena de sorpresas",
        "truncated",
    ]

    validas = []

    for frase in frases:
        frase = frase.strip()

        if not 6 <= len(frase.split()) <= 45:
            continue

        normalizada = normalizar(frase)

        if any(
            expresion in normalizada
            for expresion in prohibidos
        ):
            continue

        validas.append(frase)

    # Elegir hasta dos frases del contenido real.
    if validas:
        resumen = validas[0]

        if (
            len(validas) > 1
            and len(
                (resumen + " " + validas[1]).split()
            ) <= 50
        ):
            resumen += " " + validas[1]

        return resumen

    # Ultimo recurso: usar el titulo.
    return (
        f"Descubre esta curiosidad científica: "
        f"{titulo.rstrip('.!?')}."
    )


# ==========================================
# GENERAR HASHTAGS
# ==========================================

def generar_hashtags(tema, titulo, guion):
    contenido = normalizar(
        tema + " " + titulo + " " + guion
    )

    etiquetas = [
        "#Shorts",
        "#Ciencia",
        "#Curiosidades",
    ]

    categorias = {
        "#Astronomia": [
            "planeta", "estrella", "galaxia",
            "universo", "agujero negro",
            "nebulosa", "asteroide",
        ],
        "#CuerpoHumano": [
            "diafragma", "pulmon", "corazon",
            "cerebro", "sangre", "respiracion",
            "musculo", "hueso",
        ],
        "#Biologia": [
            "celula", "adn", "genetica",
            "bacteria", "evolucion",
        ],
        "#Animales": [
            "pulpo", "tiburon", "delfin",
            "ballena", "abeja", "hormiga",
        ],
        "#Fisica": [
            "gravedad", "energia", "atomo",
            "particula", "magnetismo",
            "rayos x", "radiacion",
        ],
        "#Medicina": [
            "rayos x", "radiografia",
            "medicina", "diagnostico",
        ],
        "#Tecnologia": [
            "robot", "inteligencia artificial",
            "ordenador", "microchip",
        ],
        "#Naturaleza": [
            "volcan", "terremoto", "oceano",
            "huracan", "tsunami",
        ],
        "#Respiracion": [
            "diafragma", "respiracion",
            "inhalacion", "exhalacion",
        ],
    }

    for etiqueta, palabras in categorias.items():
        if any(
            palabra in contenido
            for palabra in palabras
        ):
            etiquetas.append(etiqueta)

    # Etiqueta específica para los rayos X.
    if "rayos x" in contenido:
        etiquetas.append("#RayosX")

    # Eliminar duplicados.
    resultado = []
    vistos = set()

    for etiqueta in etiquetas:
        clave = etiqueta.lower()

        if clave not in vistos:
            vistos.add(clave)
            resultado.append(etiqueta)

    return " ".join(resultado[:7])


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():
    guion = leer(GUION)
    tema = leer(TEMA)
    titulo = leer(TITULO)

    if not guion:
        raise RuntimeError(
            "No se encontro un guion valido."
        )

    if not tema:
        tema = titulo or "Curiosidad cientifica"

    if not titulo:
        titulo = tema

    print(
        "Generando descripcion para:",
        titulo,
        flush=True,
    )

    try:
        if not MODELO.is_file():
            raise FileNotFoundError(
                "No se encontro modelo.gguf."
            )

        if not LLAMA.is_file():
            raise FileNotFoundError(
                "No se encontro llama-cli."
            )

        resumen = generar_resumen_ia(
            tema,
            titulo,
            guion,
        )

        print(
            "Resumen generado correctamente con Qwen3.",
            flush=True,
        )

    except Exception as error:
        print(
            "AVISO: Resumen IA rechazado:",
            error,
            flush=True,
        )

        resumen = generar_resumen_alternativo(
            titulo,
            guion,
        )

        print(
            "Utilizando resumen alternativo.",
            flush=True,
        )

    hashtags = generar_hashtags(
        tema,
        titulo,
        guion,
    )

    descripcion = (
        BASE
        + "\n\n"
        + resumen
        + "\n\n"
        + hashtags
        + "\n"
    )

    SALIDA.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    SALIDA.write_text(
        descripcion,
        encoding="utf-8",
    )

    print(
        "\nDESCRIPCION FINAL:\n",
        flush=True,
    )

    print(descripcion, flush=True)

    print(
        "Archivo guardado:",
        SALIDA,
        flush=True,
    )


if __name__ == "__main__":
    main()
