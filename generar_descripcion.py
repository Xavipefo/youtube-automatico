
import re
import subprocess
import unicodedata
from pathlib import Path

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


def leer(ruta):
    if ruta.is_file():
        return ruta.read_text(encoding="utf-8").strip()
    return ""


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


def limpiar(texto):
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

    texto = re.sub(r"<\|[^>]+\|>", "", texto)

    texto = re.sub(
        r"^(resumen|descripcion|respuesta)\s*:\s*",
        "",
        texto.strip(),
        flags=re.IGNORECASE,
    )

    texto = re.sub(r"#[\w]+", "", texto)

    return " ".join(texto.strip().strip('"').split())


def generar_resumen(tema, titulo, guion):
    prompt = f"""
/no_think

Eres el redactor de Dato Nebular.

Escribe un resumen en español para la descripcion
de un video corto de divulgacion cientifica.

TEMA:
{tema}

TITULO:
{titulo}

GUION:
{guion[:2500]}

INSTRUCCIONES:
- Resume de que trata exactamente este video.
- Escribe solamente una o dos frases.
- Entre 20 y 45 palabras aproximadamente.
- No repitas la introduccion del canal.
- No incluyas llamadas a suscribirse.
- No incluyas hashtags.
- No inventes informacion.
- No escribas explicaciones adicionales.
- Devuelve exclusivamente el resumen.

/no_think
""".strip()

    comando = [
        str(LLAMA),
        "-m", str(MODELO),
        "-p", prompt,
        "-n", "110",
        "-c", "4096",
        "--temp", "0.4",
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
            "Error al generar el resumen: "
            + resultado.stderr[-500:]
        )

    resumen = limpiar(resultado.stdout)

    palabras = resumen.split()

    if not 12 <= len(palabras) <= 65:
        raise ValueError(
            "El resumen no tiene una longitud valida."
        )

    if "como modelo" in normalizar(resumen):
        raise ValueError("Respuesta no valida de la IA.")

    return resumen


def resumen_alternativo(titulo, guion):
    # Si Qwen3 falla, crear un resumen breve
    # utilizando el contenido real del guion.
    frases = re.split(r"(?<=[.!?])\s+", guion)

    frases = [
        frase.strip()
        for frase in frases
        if len(frase.split()) >= 5
    ]

    resumen = " ".join(frases[:2])

    if len(resumen.split()) > 55:
        resumen = " ".join(frases[:1])

    if not resumen:
        resumen = titulo

    return resumen[:450].strip()


def generar_hashtags(tema, titulo, guion):
    contenido = normalizar(
        tema + " " + titulo + " " + guion[:1000]
    )

    etiquetas = [
        "#Shorts",
        "#Ciencia",
        "#Curiosidades",
    ]

    categorias = {
        "#Astronomia": [
            "galaxia", "planeta", "estrella",
            "agujero negro", "universo",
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
        if any(palabra in contenido for palabra in palabras):
            etiquetas.append(etiqueta)

    # Hashtag específico a partir del tema.
    palabras_tema = re.findall(
        r"[a-z0-9]+",
        normalizar(tema),
    )

    if palabras_tema:
        # Evitar etiquetas demasiado largas.
        if len(palabras_tema) <= 3:
            etiqueta_tema = "#" + "".join(
                palabra.capitalize()
                for palabra in palabras_tema
            )

            if etiqueta_tema.lower() not in {
                etiqueta.lower() for etiqueta in etiquetas
            }:
                etiquetas.append(etiqueta_tema)

    return " ".join(etiquetas[:7])


def main():
    guion = leer(GUION)
    tema = leer(TEMA)
    titulo = leer(TITULO)

    if not guion:
        raise RuntimeError("No se encontro el guion.")

    if not tema:
        tema = titulo or "Curiosidad cientifica"

    if not titulo:
        titulo = tema

    print("Tema:", tema, flush=True)
    print("Generando resumen especifico...", flush=True)

    try:
        resumen = generar_resumen(
            tema,
            titulo,
            guion,
        )

        print(
            "Resumen generado con Qwen3.",
            flush=True,
        )

    except Exception as error:
        print(
            "AVISO: Se utilizara el resumen alternativo:",
            error,
            flush=True,
        )

        resumen = resumen_alternativo(
            titulo,
            guion,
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

    print("\nDESCRIPCION FINAL:\n", flush=True)
    print(descripcion, flush=True)


if __name__ == "__main__":
    main()
