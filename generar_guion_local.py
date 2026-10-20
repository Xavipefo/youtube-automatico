
import argparse
import json
import random
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "guiones"

FRASES = {
    "dato_nebular": [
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
    ],
    "alerta_binaria": [
        "Suscríbete a Alerta Binaria para protegerte de las amenazas digitales.",
        "Sigue a Alerta Binaria para aprender a proteger tu privacidad.",
        "No te pierdas las próximas alertas. Suscríbete a Alerta Binaria.",
        "Descubre más consejos de seguridad digital en Alerta Binaria."
    ]
}


def leer_lista(ruta):
    datos = json.loads(ruta.read_text(encoding="utf-8"))

    if not isinstance(datos, list):
        raise ValueError(f"{ruta} debe contener una lista JSON")

    if not all(isinstance(x, str) for x in datos):
        raise ValueError(f"{ruta} debe contener textos")

    return datos


def configuracion(canal):
    if canal is None:
        # Compatibilidad con Dato Nebular original
        return (
            "dato_nebular",
            RAIZ / "temas.json",
            RAIZ / "historial_temas.json",
            None
        )

    ruta = RAIZ / "canales" / canal / "config.json"

    datos = json.loads(ruta.read_text(encoding="utf-8"))

    if datos.get("id") != canal:
        raise ValueError(
            f"ID de canal incorrecto en {ruta}"
        )

    temas = RAIZ / datos["temas"]
    historial = RAIZ / datos["historial"]
    prompt = RAIZ / "canales" / canal / "prompt.txt"

    return canal, temas, historial, prompt


def limpiar_guion(texto):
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
            r"^\*{0,2}(Inicio|Iniciar|Explicar|Final|Narración)\*{0,2}\s*:\s*",
            "",
            linea,
            flags=re.IGNORECASE
        )

        linea = linea.replace("**", "").strip()

        if linea:
            lineas.append(linea)

    return " ".join(lineas).strip()


def crear_prompt(tema, ruta_prompt):
    if ruta_prompt is None:
        # Prompt original de Dato Nebular
        return f"""/no_think
Escribe solamente la narracion de un YouTube Short de curiosidades cientificas en español.
Tema: {tema}
Reglas obligatorias:
- Aproximadamente 100 a 120 palabras.
- Empieza con una pregunta interesante.
- Explica el fenomeno de manera sencilla.
- Termina con una frase sorprendente.
- No incluyas titulos, etiquetas, notas ni comentarios.
- No repitas estas instrucciones ni inventes datos cientificos.
- No incluyas peticiones de suscripcion ni menciones Dato Nebular.
- Escribe unicamente el texto para narrar."""

    plantilla = ruta_prompt.read_text(encoding="utf-8")

    if "{tema}" not in plantilla:
        raise ValueError(
            f"Falta {{tema}} en {ruta_prompt}"
        )

    return "/no_think\n" + plantilla.replace(
        "{tema}", tema
    )


def generar(tema, ruta_prompt):
    resultado = subprocess.run(
        [
            str(RAIZ / "llama.cpp/build/bin/llama-cli"),
            "-m",
            str(RAIZ / "modelo.gguf"),
            "-p",
            crear_prompt(tema, ruta_prompt),
            "-n",
            "350",
            "-c",
            "2048",
            "--temp",
            "0.5",
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings"
        ],
        cwd=RAIZ,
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
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=sorted(FRASES),
        default=None,
        help="Selecciona el canal"
    )

    args = parser.parse_args()

    canal, ruta_temas, ruta_historial, ruta_prompt = (
        configuracion(args.canal)
    )

    temas = leer_lista(ruta_temas)
    historial = leer_lista(ruta_historial)

    utilizados = set(historial)

    disponibles = [
        tema for tema in temas
        if tema not in utilizados
    ]

    print(
        f"Canal: {canal} | "
        f"Temas: {len(temas)} | "
        f"Disponibles: {len(disponibles)}"
    )

    if not disponibles:
        raise RuntimeError(
            "No quedan temas disponibles."
        )

    tema = random.choice(disponibles)

    print("Tema seleccionado:", tema)

    guion = generar(tema, ruta_prompt)

    if len(guion.split()) < 40:
        raise RuntimeError(
            "El guion generado es demasiado corto."
        )

    frase = random.choice(FRASES[canal])

    partes = [
        p.strip()
        for p in re.split(r"(?<=[.!?])\s+", guion)
        if p.strip()
    ]

    if len(partes) >= 2:
        partes.insert(-1, frase)
        guion = " ".join(partes)
    else:
        guion = guion.rstrip() + " " + frase

    SALIDA.mkdir(exist_ok=True)

    (SALIDA / "guion.txt").write_text(
        guion,
        encoding="utf-8"
    )

    (SALIDA / "tema_actual.txt").write_text(
        tema,
        encoding="utf-8"
    )

    print(
        "Guion generado correctamente. "
        "Palabras:",
        len(guion.split())
    )

    print(guion)


if __name__ == "__main__":
    main()
