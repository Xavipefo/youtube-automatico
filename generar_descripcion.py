
import argparse
import os
import re
import unicodedata
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
CARPETA = RAIZ / "guiones"

GUION = CARPETA / "guion.txt"
TEMA = CARPETA / "tema_actual.txt"
TITULO = CARPETA / "titulo.txt"
SALIDA = CARPETA / "descripcion.txt"

CONFIGURACIONES = {
    "dato_nebular": {
        "nombre": "Dato Nebular",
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
                "universo", "nebulosa",
            ],
            "#Biologia": [
                "animal", "celula", "adn",
                "genetica", "bacteria",
            ],
            "#Fisica": [
                "gravedad", "energia", "atomo",
                "magnetismo", "radiacion",
            ],
            "#Tecnologia": [
                "robot", "inteligencia artificial",
                "microchip",
            ],
            "#Naturaleza": [
                "volcan", "oceano", "terremoto",
            ],
            "#CuerpoHumano": [
                "cerebro", "corazon", "pulmon",
                "sangre", "musculo",
            ],
        },
    },
    "alerta_binaria": {
        "nombre": "Alerta Binaria",
        "introduccion": (
            "Protege tu privacidad y aprende a reconocer "
            "las amenazas digitales.\n"
            "Suscríbete a Alerta Binaria para descubrir "
            "nuevos consejos de ciberseguridad."
        ),
        "hashtags": [
            "#Shorts", "#Ciberseguridad",
            "#SeguridadDigital",
        ],
        "categorias": {
            "#EstafasOnline": [
                "estafa", "fraude", "phishing",
                "smishing", "engaño",
            ],
            "#Privacidad": [
                "privacidad", "datos personales",
                "rastreo", "permisos",
            ],
            "#ProteccionDigital": [
                "contraseña", "autenticacion",
                "verificacion", "seguridad",
            ],
            "#InteligenciaArtificial": [
                "inteligencia artificial",
                "deepfake", "chatbot",
            ],
            "#Malware": [
                "malware", "ransomware",
                "virus", "troyano",
            ],
            "#WhatsApp": [
                "whatsapp",
            ],
        },
    },
}

PATRONES_INTERNOS = [
    r"eres un experto",
    r"tu tarea es",
    r"tema obligatorio",
    r"reglas obligatorias",
    r"devuelve solamente",
    r"devuelve unicamente",
    r"no incluyas",
    r"no inventes",
    r"guion original en espanol",
    r"youtube short sobre",
    r"como modelo de lenguaje",
    r"llama\.cpp",
    r"prompt eval",
]


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD", texto.casefold()
    )
    return "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


def leer(ruta):
    if not ruta.is_file():
        raise FileNotFoundError(
            f"No existe el archivo: {ruta}"
        )

    contenido = ruta.read_text(
        encoding="utf-8"
    ).strip()

    if not contenido:
        raise ValueError(
            f"El archivo está vacío: {ruta}"
        )

    return contenido


def comprobar_guion(guion):
    texto = normalizar(guion)

    for patron in PATRONES_INTERNOS:
        if re.search(patron, texto):
            raise ValueError(
                "El guion contiene instrucciones internas: "
                + patron
            )

    if re.search(r"<think>|<\|", guion, re.I):
        raise ValueError(
            "El guion contiene etiquetas del modelo"
        )

    if len(guion.split()) < 30:
        raise ValueError(
            "El guion es demasiado corto"
        )


def dividir_frases(guion):
    texto = " ".join(guion.split())

    return [
        frase.strip()
        for frase in re.split(
            r"(?<=[.!?])\s+",
            texto,
        )
        if frase.strip()
    ]


def es_frase_valida(frase, config):
    palabras = frase.split()

    if not 6 <= len(palabras) <= 38:
        return False

    texto = normalizar(frase)

    if any(
        re.search(patron, texto)
        for patron in PATRONES_INTERNOS
    ):
        return False

    exclusiones = [
        "suscribete",
        "sigue a dato nebular",
        "sigue a alerta binaria",
        "descubre mas consejos",
        "no te pierdas",
    ]

    if any(
        expresion in texto
        for expresion in exclusiones
    ):
        return False

    if (
        normalizar(config["nombre"])
        in texto
    ):
        return False

    if "<" in frase or ">" in frase:
        return False

    return True


def crear_resumen(tema, guion, config):
    frases = [
        frase
        for frase in dividir_frases(guion)
        if es_frase_valida(frase, config)
    ]

    if not frases:
        raise ValueError(
            "No hay frases válidas para el resumen"
        )

    # Seleccionamos frases del guion validado,
    # sin generar afirmaciones nuevas con IA.
    resumen = frases[0]

    if len(frases) > 1:
        segunda = frases[1]

        if len(
            (resumen + " " + segunda).split()
        ) <= 48:
            resumen += " " + segunda

    return resumen


def generar_hashtags(tema, titulo, guion, config):
    contenido = normalizar(
        tema + " " + titulo + " " + guion
    )

    etiquetas = list(config["hashtags"])

    for etiqueta, palabras in (
        config["categorias"].items()
    ):
        if any(
            normalizar(palabra) in contenido
            for palabra in palabras
        ):
            etiquetas.append(etiqueta)

    # Evitamos descripciones saturadas
    # de etiquetas.
    etiquetas = list(
        dict.fromkeys(etiquetas)
    )[:6]

    return " ".join(etiquetas)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=sorted(CONFIGURACIONES),
        default=None,
    )

    args = parser.parse_args()

    canal_entorno = os.environ.get(
        "CANAL", ""
    ).strip()

    if (
        args.canal
        and canal_entorno
        and args.canal != canal_entorno
    ):
        raise RuntimeError(
            "El canal solicitado no coincide "
            "con el workflow"
        )

    canal = (
        args.canal
        or canal_entorno
        or "dato_nebular"
    )

    config = CONFIGURACIONES[canal]

    guion = leer(GUION)
    tema = leer(TEMA)

    titulo = (
        TITULO.read_text(
            encoding="utf-8"
        ).strip()
        if TITULO.is_file()
        else tema
    )

    if not titulo:
        titulo = tema

    comprobar_guion(guion)

    resumen = crear_resumen(
        tema, guion, config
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

    if len(descripcion) > 2200:
        raise ValueError(
            "La descripción supera los "
            "2200 caracteres de Instagram"
        )

    SALIDA.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    SALIDA.write_text(
        descripcion,
        encoding="utf-8",
    )

    print("Canal:", config["nombre"])
    print("Tema:", tema)
    print("\nDESCRIPCIÓN FINAL:\n")
    print(descripcion)
    print("Archivo guardado:", SALIDA)


if __name__ == "__main__":
    main()
