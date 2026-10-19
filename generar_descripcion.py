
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


def leer(ruta, alternativa=""):
    if ruta.is_file():
        return ruta.read_text(encoding="utf-8").strip()
    return alternativa


def normalizar(texto):
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(
        letra for letra in texto
        if unicodedata.category(letra) != "Mn"
    )


def limpiar_respuesta(texto):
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

    texto = re.sub(
        r"<\|[^>]+\|>",
        "",
        texto,
    )

    texto = texto.strip()

    # Evitar encabezados innecesarios.
    texto = re.sub(
        r"^(descripcion|respuesta|caption)\s*:\s*",
        "",
        texto,
        flags=re.IGNORECASE,
    )

    return texto.strip().strip('"')


def generar_con_ia(tema, titulo, guion):
    prompt = f"""
Eres el redactor de Dato Nebular, un canal de
divulgacion cientifica en videos cortos.

Escribe en espanol una descripcion atractiva
para publicar este video en redes sociales.

TEMA:
{tema}

TITULO:
{titulo}

GUION:
{guion[:2500]}

REGLAS:
- Usa exclusivamente informacion del guion.
- No inventes datos cientificos.
- Empieza con una frase que despierte curiosidad.
- Escribe entre 35 y 65 palabras.
- Utiliza un tono natural y divulgativo.
- Incluye uno o dos emojis como maximo.
- Termina invitando a seguir a Dato Nebular.
- No incluyas hashtags.
- No escribas explicaciones ni encabezados.
- Devuelve solamente la descripcion final.

/no_think
""".strip()

    comando = [
        str(LLAMA),
        "-m", str(MODELO),
        "-p", prompt,
        "-n", "180",
        "-c", "4096",
        "--temp", "0.7",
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
            "Qwen3 no pudo generar la descripcion: "
            + resultado.stderr[-600:]
        )

    descripcion = limpiar_respuesta(resultado.stdout)

    # Quitar hashtags inesperados: los generaremos
    # por separado para controlar su cantidad.
    descripcion = re.sub(
        r"(?<!\w)#[\w]+",
        "",
        descripcion,
    ).strip()

    if not 60 <= len(descripcion) <= 650:
        raise ValueError(
            "La descripcion generada tiene "
            "una longitud inadecuada."
        )

    if (
        "no puedo" in normalizar(descripcion)
        or "como modelo" in normalizar(descripcion)
    ):
        raise ValueError(
            "Qwen3 no devolvio una descripcion valida."
        )

    return descripcion


def descripcion_alternativa(tema, titulo):
    asunto = titulo or tema

    return (
        f"🌌 {asunto}\n\n"
        "Descubre esta curiosidad cientifica "
        "y aprende algo nuevo con Dato Nebular.\n\n"
        "🚀 Siguenos para descubrir mas datos "
        "sobre ciencia, naturaleza y el universo."
    )


def generar_hashtags(tema, titulo):
    contenido = normalizar(tema + " " + titulo)

    categorias = {
        "Astronomia": [
            "planeta", "estrella", "galaxia", "universo",
            "agujero negro", "luna", "sol", "telescopio",
            "nebulosa", "asteroide", "saturno", "jupiter",
            "marte", "espacio", "cosmos",
        ],
        "Biologia": [
            "celula", "adn", "genetica", "organismo",
            "evolucion", "microbio", "bacteria",
        ],
        "CuerpoHumano": [
            "cerebro", "corazon", "ojo", "pupila",
            "sangre", "pulmon", "hueso", "piel",
            "cuerpo humano", "neurona",
        ],
        "Animales": [
            "animal", "pulpo", "tiburon", "delfin",
            "ballena", "abeja", "hormiga", "gato",
            "perro", "pinguino", "elefante",
        ],
        "Tecnologia": [
            "robot", "inteligencia artificial",
            "ordenador", "chip", "internet",
            "satelite", "gps", "laser", "dron",
        ],
        "Fisica": [
            "gravedad", "energia", "atomo",
            "particula", "luz", "cuantica",
            "electricidad", "magnetismo",
        ],
        "Naturaleza": [
            "volcan", "terremoto", "oceano",
            "montana", "clima", "huracan",
            "tormenta", "bosque", "tsunami",
        ],
    }

    hashtags = [
        "#DatoNebular",
        "#Ciencia",
        "#Curiosidades",
    ]

    for etiqueta, palabras in categorias.items():
        if any(palabra in contenido for palabra in palabras):
            hashtags.append("#" + etiqueta)

    # Etiqueta especifica del tema.
    concepto = normalizar(tema)

    for prefijo in [
        "que tiene de sorprendente",
        "como se estudia",
        "como funciona",
    ]:
        if concepto.startswith(prefijo):
            concepto = concepto[len(prefijo):].strip()

    concepto = re.sub(
        r"^(el|la|los|las|un|una)\s+",
        "",
        concepto,
    )

    palabras = re.findall(r"[a-z0-9]+", concepto)

    if 1 <= len(palabras) <= 3:
        etiqueta_tema = "#" + "".join(
            palabra.capitalize()
            for palabra in palabras
        )

        if etiqueta_tema.lower() not in {
            h.lower() for h in hashtags
        }:
            hashtags.append(etiqueta_tema)

    hashtags.extend([
        "#DatosCuriosos",
        "#DivulgacionCientifica",
        "#Shorts",
    ])

    # Eliminar duplicados y limitar a 8.
    resultado = []
    vistos = set()

    for hashtag in hashtags:
        clave = hashtag.lower()

        if clave not in vistos:
            vistos.add(clave)
            resultado.append(hashtag)

    return resultado[:8]


def main():
    guion = leer(GUION)
    tema = leer(TEMA)
    titulo = leer(TITULO, tema)

    if not guion:
        raise RuntimeError("No existe un guion valido.")

    if not tema:
        raise RuntimeError("No existe el tema actual.")

    print("Generando descripcion para:", tema, flush=True)

    try:
        if not MODELO.is_file() or not LLAMA.is_file():
            raise FileNotFoundError(
                "No se encontro Qwen3 o llama-cli."
            )

        descripcion = generar_con_ia(
            tema,
            titulo,
            guion,
        )

        print(
            "Descripcion generada con Qwen3.",
            flush=True,
        )

    except Exception as error:
        print(
            "AVISO: Usando descripcion alternativa:",
            error,
            flush=True,
        )

        descripcion = descripcion_alternativa(
            tema,
            titulo,
        )

    hashtags = generar_hashtags(tema, titulo)

    texto_final = (
        descripcion.strip()
        + "\n\n"
        + " ".join(hashtags)
        + "\n"
    )

    SALIDA.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    SALIDA.write_text(
        texto_final,
        encoding="utf-8",
    )

    print("\nDESCRIPCION FINAL:\n", flush=True)
    print(texto_final, flush=True)
    print("Guardada en:", SALIDA, flush=True)


if __name__ == "__main__":
    main()
