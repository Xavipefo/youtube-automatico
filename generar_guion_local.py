
import os
import random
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
Escribe un guion para un YouTube Short en español.

Tema: {tema}

Requisitos:
- Entre 70 y 90 palabras.
- Un inicio que despierte curiosidad.
- Explicacion sencilla y entretenida.
- Un final interesante.
- Sin titulos ni indicaciones de escenas.
- No inventes datos.
- Devuelve solamente el guion.
"""

resultado = subprocess.run(
    [
        "./llama.cpp/build/bin/llama-cli",
        "-m", "modelo.gguf",
        "-p", prompt,
        "-n", "220",
        "-c", "2048",
        "--temp", "0.7",
        "--no-display-prompt"
    ],
    capture_output=True,
    text=True,
    timeout=180
)

if resultado.returncode != 0:
    raise RuntimeError(resultado.stderr[-2000:])

guion = resultado.stdout.strip()

if not guion:
    raise RuntimeError("La IA no ha generado texto")

os.makedirs("guiones", exist_ok=True)

with open("guiones/guion.txt", "w", encoding="utf-8") as f:
    f.write(guion)

print("Guion generado:")
print(guion)
