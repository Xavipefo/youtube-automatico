
import argparse
import re
import subprocess
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CARPETA_GUIONES = RAIZ / "guiones"

GUION = CARPETA_GUIONES / "guion.txt"
TEMA = CARPETA_GUIONES / "tema_actual.txt"
TITULO = CARPETA_GUIONES / "titulo.txt"
SALIDA = CARPETA_GUIONES / "descripcion.txt"

MODELO = RAIZ / "modelo.gguf"
LLAMA = RAIZ / "llama.cpp/build/bin/llama-cli"

CONFIGURACIONES = {
    "dato_nebular": {
        "nombre": "Dato Nebular",
        "enfoque": "divulgación científica",
        "introduccion": (
            "¿Te apasiona descubrir curiosidades científicas?\n"
            "Suscríbete a Dato Nebular para descubrir algo nuevo."
        ),
        "hashtags": [
            "#Shorts", "#Ciencia", "#Curiosidades"
        ],
        "categorias": {
            "#Astronomia": [
                "planeta", "estrella", "galaxia",
                "universo", "nebulosa"
            ],
            "#Biologia": [
                "animal", "celula", "adn",
                "genetica", "bacteria"
            ],
            "#Fisica": [
                "gravedad", "energia", "atomo",
                "magnetismo", "radiacion"
            ],
            "#Tecnologia": [
                "robot", "inteligencia artificial",
                "microchip"
            ],
            "#Naturaleza": [
                "volcan", "oceano", "terremoto"
            ],
            "#CuerpoHumano": [
                "cerebro", "corazon", "pulmon",
                "sangre", "musculo"
            ],
        },
    },
    "alerta_binaria": {
        "nombre": "Alerta Binaria",
        "enfoque": "ciberseguridad y protección digital",
        "introduccion": (
            "Protege tu privacidad y aprende a reconocer "
            "las amenazas digitales.\n"
            "Suscríbete a Alerta Binaria para descubrir "
            "nuevos consejos de ciberseguridad."
        ),
        "hashtags": [
            "#Shorts", "#Ciberseguridad",
            "#SeguridadDigital"
        ],
        "categorias": {
            "#EstafasOnline": [
                "estafa", "fraude", "phishing",
                "smishing", "engaño"
            ],
            "#Privacidad": [
                "privacidad", "datos personales",
                "rastreo", "permisos"
            ],
            "#ProteccionDigital": [
                "contraseña", "autenticacion",
                "verificacion", "seguridad"
            ],
            "#InteligenciaArtificial": [
                "inteligencia artificial",
                "deepfake", "chatbot"
            ],
            "#Hackers": [
                "hacker", "malware",
                "ransomware", "virus"
            ],
            "#WhatsApp": [
                "whatsapp"
            ],
        },
    },
}


def leer(ruta):
    if not ruta.is_file():
        raise FileNotFoundError(
            f"No existe el archivo: {ruta}"
        )

    return ruta.read_text(
        encoding="utf-8"
    ).strip()


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD", texto.lower()
    )

    return "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


def limpiar_respuesta(texto):
    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.DOTALL | re.IGNORECASE
    )

    texto = re.sub(
        r"<think>.*",
        "",
        texto,
        flags=re.DOTALL | re.IGNORECASE
    )

    texto = re.sub(
        r"<\|[^>]+\|>",
        "",
        texto
    )

    texto = re.sub(
        r"\x1b\[[0-9;]*m",
        "",
        texto
    )

    texto = re.split(
        r"\n(?:llama_perf_|prompt eval|eval time)",
        texto,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    texto = re.sub(
        r"(?<!\w)#[\w]+",
        "",
        texto
    )

    texto = re.sub(
        r"^(resumen|descripcion|respuesta)\s*:\s*",
        "",
        texto.strip(),
        flags=re.IGNORECASE
    )

    return " ".join(texto.split()).strip(' "\n')


def generar_resumen_ia(tema, titulo, guion, config):
    prompt = f"""/no_think

Escribe un resumen breve en español para un
YouTube Short sobre {config['enfoque']}.

TÍTULO:
{titulo}

TEMA:
{tema}

CONTENIDO:
{guion[:1800]}

REGLAS:
- Resume el contenido real del vídeo.
- Utiliza entre 20 y 40 palabras.
- Escribe una o dos frases.
- No inventes información.
- No añadas estadísticas inexistentes.
- No incluyas hashtags.
- No incluyas llamadas a suscribirse.
- No menciones otros canales.
- Devuelve solamente el resumen.
"""

    resultado = subprocess.run(
        [
            str(LLAMA),
            "-m", str(MODELO),
            "-p", prompt,
            "-n", "120",
            "-c", "4096",
            "--temp", "0.3",
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings"
        ],
        capture_output=True,
        text=True,
        timeout=180,
        check=False
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            resultado.stderr[-1000:]
        )

    resumen = limpiar_respuesta(resultado.stdout)

    if not 12 <= len(resumen.split()) <= 55:
        raise ValueError(
            "Resumen IA demasiado corto o largo"
        )

    prohibidos = [
        "llama.cpp",
        "tokens predicted",
        "como modelo",
        "instrucciones:",
        "devuelve solamente",
        "suscribete a dato nebular",
        "suscribete a alerta binaria",
    ]

    texto = normalizar(resumen)

    if any(p in texto for p in prohibidos):
        raise ValueError(
            "El resumen contiene texto no valido"
        )

    return resumen


def resumen_alternativo(titulo, guion):
    texto = re.sub(
        r"<[^>]+>", " ", guion
    )

    frases = re.split(
        r"(?<=[.!?])\s+",
        " ".join(texto.split())
    )

    validas = []

    for frase in frases:
        frase = frase.strip()
        normalizada = normalizar(frase)

        if not 6 <= len(frase.split()) <= 45:
            continue

        if any(p in normalizada for p in [
            "suscribete",
            "sigue a dato nebular",
            "sigue a alerta binaria",
            "no te pierdas las proximas"
        ]):
            continue

        validas.append(frase)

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

    return titulo.rstrip(".!?") + "."


def generar_hashtags(tema, titulo, guion, config):
    contenido = normalizar(
        tema + " " + titulo + " " + guion
    )

    etiquetas = list(config["hashtags"])

    for etiqueta, palabras in config["categorias"].items():
        if any(
            palabra in contenido
            for palabra in palabras
        ):
            etiquetas.append(etiqueta)

    return " ".join(
        dict.fromkeys(etiquetas)
    )[:500]


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=list(CONFIGURACIONES),
        default="dato_nebular"
    )

    args = parser.parse_args()
    config = CONFIGURACIONES[args.canal]

    guion = leer(GUION)
    tema = leer(TEMA)

    titulo = (
        TITULO.read_text(encoding="utf-8").strip()
        if TITULO.is_file()
        else tema
    )

    if not titulo:
        titulo = tema

    print("Canal:", config["nombre"])
    print("Tema:", tema)

    try:
        if not MODELO.is_file():
            raise FileNotFoundError(
                "No se encuentra modelo.gguf"
            )

        if not LLAMA.is_file():
            raise FileNotFoundError(
                "No se encuentra llama-cli"
            )

        resumen = generar_resumen_ia(
            tema, titulo, guion, config
        )

        print("Resumen generado con Qwen3")

    except Exception as error:
        print(
            "Aviso: usando resumen alternativo:",
            error
        )

        resumen = resumen_alternativo(
            titulo, guion
        )

    hashtags = generar_hashtags(
        tema, titulo, guion, config
    )

    descripcion = (
        config["introduccion"]
        + "\n\n"
        + resumen
        + "\n\n"
        + hashtags
        + "\n"
    )

    SALIDA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    SALIDA.write_text(
        descripcion,
        encoding="utf-8"
    )

    print("\nDESCRIPCION FINAL:\n")
    print(descripcion)
    print("Archivo guardado:", SALIDA)


if __name__ == "__main__":
    main()
