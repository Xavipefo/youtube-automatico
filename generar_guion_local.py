
import os
import random
import re
import subprocess

temas = [
    "Por que el cielo es azul",
    "Como funcionan los agujeros negros",
    "Por que los pulpos tienen tres corazones",
    "Como se forman los rayos",
    "Por que flotan los barcos",
    "Como funcionan los satelites"
]

tema = random.choice(temas)

prompt = f"""
/no_think

Escribe un guion original para un YouTube Short
en español sobre este tema: {tema}

REGLAS:
- Escribe entre 70 y 90 palabras.
- Empieza con una frase sorprendente.
- Explica la curiosidad de forma sencilla.
- Termina con una pregunta interesante.
- No incluyas titulos.
- No incluyas instrucciones.
- No incluyas comentarios.
- No repitas estas reglas.
- Escribe SOLO las palabras que debe decir
  el narrador del video.
"""

resultado = subprocess.run(
    [
        "./llama.cpp/build/bin/llama-cli",
        "-m", "modelo.gguf",
        "-p", prompt,
        "-n", "250",
        "-c", "2048",
        "--temp", "0.7",
        "--no-display-prompt",
        "--simple-io"
    ],
    capture_output=True,
    text=True,
    timeout=180
)

if resultado.returncode != 0:
    raise RuntimeError(resultado.stderr[-2000:])

guion = resultado.stdout.strip()

# Eliminar bloques de razonamiento si aparecen
guion = re.sub(
    r"<think>.*?</think>",
    "",
    guion,
    flags=re.DOTALL
).strip()

# Eliminar etiquetas residuales
guion = re.sub(
    r"</?think>",
    "",
    guion
).strip()

# Eliminar posibles encabezados
guion = re.sub(
    r"^(Guion|Narrador|Texto):\s*",
    "",
    guion,
    flags=re.IGNORECASE
).strip()

if not guion:
    raise RuntimeError("La IA no ha generado un guion")

# Evitar guardar accidentalmente el prompt
if "REGLAS:" in guion or "/no_think" in guion:
    raise RuntimeError(
        "La salida contiene instrucciones del prompt"
    )

os.makedirs("guiones", exist_ok=True)

with open(
    "guiones/guion.txt",
    "w",
    encoding="utf-8"
) as archivo:
    archivo.write(guion)

print("Guion generado correctamente:")
print(guion)
