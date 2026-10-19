
import json
import os
import random
import re
import subprocess
from pathlib import Path

ARCHIVO_TEMAS = Path("temas.json")
ARCHIVO_HISTORIAL = Path("historial_temas.json")
ARCHIVO_GUION = Path("guiones/guion.txt")
ARCHIVO_TEMA_ACTUAL = Path("guiones/tema_actual.txt")


# Frases de suscripcion para Dato Nebular
FRASES_SUSCRIPCION = [
    "Suscríbete a Dato Nebular para descubrir más curiosidades.",
    "Si te gusta la ciencia, suscríbete a Dato Nebular.",
    "Sigue a Dato Nebular para no perderte nuevas curiosidades.",
    "¿Te gustan estos datos? Suscríbete para descubrir más.",
    "Si quieres aprender algo nuevo cada día, suscríbete a Dato Nebular.",
    "No te pierdas las próximas curiosidades. ¡Suscríbete a Dato Nebular!",
    "¿Conocías este dato? Suscríbete para descubrir muchos más.",
    "La ciencia está llena de sorpresas. ¡Suscríbete a Dato Nebular!",
    "Si esto te ha sorprendido, sigue a Dato Nebular.",
    "Descubre algo sorprendente cada día. ¡Suscríbete!"
]


def cargar_lista(ruta):
    if not ruta.exists():
        raise FileNotFoundError(
            f"No se encuentra el archivo: {ruta}"
        )

    with ruta.open("r", encoding="utf-8") as archivo:
        datos = json.load(archivo)

    if not isinstance(datos, list):
        raise ValueError(
            f"El archivo {ruta} debe contener una lista JSON."
        )

    return datos


def limpiar_guion(texto):
    # Eliminar bloques de razonamiento de Qwen3
    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.DOTALL | re.IGNORECASE
    )

    # Eliminar razonamiento incompleto
    if "<think>" in texto.lower():
        texto = re.sub(
            r"<think>.*",
            "",
            texto,
            flags=re.DOTALL | re.IGNORECASE
        )

    if "/no_think" in texto:
        texto = texto.split("/no_think")[-1]

    lineas = []

    for linea in texto.splitlines():
        linea = linea.strip()

        if not linea:
            continue

        if linea.startswith((
            "Escribe solamente",
            "Tema:",
            "Reglas obligatorias:",
            "- ",
            "Guion para",
            "**Guion",
            "Nota:",
            "(Nota:",
            "[ Prompt:",
            "Exiting",
            ">"
        )):
            continue

        linea = re.sub(
            r"^\*{0,2}(Inicio|Iniciar|Explicar|Final|Narración)"
            r"\*{0,2}\s*:\s*",
            "",
            linea,
            flags=re.IGNORECASE
        )

        linea = linea.replace("**", "").strip()

        if linea:
            lineas.append(linea)

    return " ".join(lineas).strip()


def agregar_suscripcion(guion):
    """
    Inserta siempre una frase de suscripcion
    antes de la ultima frase del guion.
    """

    frase = random.choice(FRASES_SUSCRIPCION)

    # Separar el guion en frases
    partes = re.split(
        r"(?<=[.!?])\s+",
        guion
    )

    partes = [
        parte.strip()
        for parte in partes
        if parte.strip()
    ]

    # Insertar antes de la ultima frase
    if len(partes) >= 2:
        partes.insert(-1, frase)
        guion_final = " ".join(partes)
    else:
        guion_final = guion.rstrip() + " " + frase

    return guion_final, frase


def generar_guion(tema):
    prompt = f"""
/no_think
Escribe solamente la narracion de un YouTube Short
de curiosidades cientificas en español.

Tema: {tema}

Reglas obligatorias:
- Aproximadamente 100 a 120 palabras.
- Empieza con una pregunta interesante.
- Explica el fenomeno de manera sencilla.
- Termina con una frase sorprendente.
- No incluyas titulos.
- No incluyas etiquetas como Inicio o Final.
- No incluyas notas ni comentarios.
- No repitas estas instrucciones.
- No inventes datos cientificos.
- No incluyas peticiones de suscripcion.
- No menciones Dato Nebular.
- Escribe unicamente el texto para narrar.
"""

    resultado = subprocess.run(
        [
            "./llama.cpp/build/bin/llama-cli",
            "-m", "modelo.gguf",
            "-p", prompt,
            "-n", "350",
            "-c", "2048",
            "--temp", "0.5",
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings"
        ],
        capture_output=True,
        text=True,
        timeout=180
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            resultado.stderr[-2000:]
        )

    return limpiar_guion(resultado.stdout.strip())


def main():
    temas = cargar_lista(ARCHIVO_TEMAS)
    historial = cargar_lista(ARCHIVO_HISTORIAL)

    if not temas:
        raise RuntimeError(
            "El catalogo de temas esta vacio."
        )

    # Excluir los temas utilizados
    utilizados = set(historial)

    disponibles = [
        tema
        for tema in temas
        if tema not in utilizados
    ]

    print("Temas totales:", len(temas))
    print("Temas utilizados:", len(utilizados))
    print("Temas disponibles:", len(disponibles))

    if not disponibles:
        raise RuntimeError(
            "No quedan temas nuevos. "
            "Amplia temas.json antes de continuar."
        )

    # Seleccionar un tema nuevo
    tema = random.choice(disponibles)

    print("Tema seleccionado:", tema)

    # Generar guion con Qwen3
    guion = generar_guion(tema)

    if len(guion.split()) < 40:
        raise RuntimeError(
            "El guion generado es demasiado corto "
            "o no se ha podido limpiar correctamente."
        )

    # Añadir siempre una frase de suscripcion
    guion, frase_suscripcion = agregar_suscripcion(
        guion
    )

    # Guardar guion y tema
    os.makedirs("guiones", exist_ok=True)

    ARCHIVO_GUION.write_text(
        guion,
        encoding="utf-8"
    )

    ARCHIVO_TEMA_ACTUAL.write_text(
        tema,
        encoding="utf-8"
    )

    print()
    print("Guion generado correctamente.")
    print("Tema:", tema)
    print("Frase de suscripcion:", frase_suscripcion)
    print("Palabras:", len(guion.split()))
    print("Guion final:")
    print(guion)


if __name__ == "__main__":
    main()
