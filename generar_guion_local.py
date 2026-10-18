
import os
import random
import re
import subprocess

temas = [
    "Por que los pulpos tienen tres corazones",
    "Por que el cielo es azul",
    "Como funcionan los agujeros negros",
    "Por que los flamencos son rosas",
    "Como se forman los rayos",
    "Por que flotan los barcos",
    "Como funcionan los satelites",
    "Por que la Luna siempre muestra la misma cara",
    "Por que los gatos ronronean",
    "Como se forman los arcoiris"
]

tema = random.choice(temas)

prompt = f"""
/no_think
Escribe solamente la narracion de un YouTube Short
de curiosidades cientificas en español.

Tema: {tema}

Reglas obligatorias:
- Aproximadamente 100 a 130 palabras.
- Empieza con una pregunta interesante.
- Explica el fenomeno de manera sencilla.
- Termina con una frase sorprendente.
- No incluyas titulos.
- No incluyas etiquetas como Inicio o Final.
- No incluyas notas ni comentarios.
- No repitas estas instrucciones.
- No inventes datos cientificos.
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
    raise RuntimeError(resultado.stderr[-2000:])

texto = resultado.stdout.strip()

# Eliminar etiquetas internas de razonamiento
texto = re.sub(
    r"<think>.*?</think>",
    "",
    texto,
    flags=re.DOTALL
)

# Eliminar posibles instrucciones copiadas
if "/no_think" in texto:
    texto = texto.split("/no_think")[-1]

# Eliminar encabezados y comentarios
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

guion = " ".join(lineas).strip()

if len(guion.split()) < 40:
    raise RuntimeError(
        "El guion generado es demasiado corto "
        "o no se ha podido limpiar correctamente"
    )

os.makedirs("guiones", exist_ok=True)

with open(
    "guiones/guion.txt",
    "w",
    encoding="utf-8"
) as archivo:
    archivo.write(guion)

print("Tema:", tema)
print("Guion limpio:")
print(guion)
print("Palabras:", len(guion.split()))
