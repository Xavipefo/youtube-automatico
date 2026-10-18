
import os
import random
import re
import subprocess

# =====================================
# 1. TEMAS PARA LOS VIDEOS
# =====================================

temas = [
    "Por que el cielo es azul",
    "Como funcionan los agujeros negros",
    "Por que los pulpos tienen tres corazones",
    "Como se forman los rayos",
    "Por que flotan los barcos",
    "Como funcionan los satelites"
]

tema = random.choice(temas)

# =====================================
# 2. INSTRUCCIONES PARA LA IA
# =====================================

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

# =====================================
# 3. EJECUTAR QWEN3
# =====================================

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
    raise RuntimeError(
        "Error al ejecutar Qwen3:\n"
        + resultado.stderr[-2000:]
    )

# =====================================
# 4. LIMPIAR LA RESPUESTA
# =====================================

guion = resultado.stdout.strip()

print("===== SALIDA ORIGINAL DE QWEN3 =====", flush=True)
print(repr(resultado.stdout[:5000]), flush=True)
print("===== FIN DE SALIDA ORIGINAL =====", flush=True)

# Eliminar el prompt si aparece
if prompt.strip() in guion:
    guion = guion.split(
        prompt.strip(), 1
    )[-1].strip()

# Eliminar bloques de razonamiento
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

# Eliminar etiquetas de conversación
guion = re.sub(
    r"<\|[^>]+\|>",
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

# =====================================
# 5. COMPROBAR EL GUION
# =====================================

if not guion:
    raise RuntimeError(
        "La IA no ha generado un guion"
    )

# Detectar instrucciones no deseadas
instrucciones = [
    "REGLAS:",
    "/no_think",
    "Escribe un guion original",
    "No incluyas titulos",
    "Escribe SOLO las palabras"
]

for instruccion in instrucciones:
    if instruccion.lower() in guion.lower():
        raise RuntimeError(
            "La salida contiene instrucciones "
            "del prompt"
        )

# Comprobar longitud
palabras = len(guion.split())

if palabras < 50 or palabras > 120:
    raise RuntimeError(
        f"Longitud incorrecta: {palabras} palabras"
    )

# =====================================
# 6. GUARDAR EL GUION
# =====================================

os.makedirs("guiones", exist_ok=True)

with open(
    "guiones/guion.txt",
    "w",
    encoding="utf-8"
) as archivo:
    archivo.write(guion)

print("Guion generado correctamente")
print("Tema:", tema)
print("Numero de palabras:", palabras)
print("-----------------------------")
print(guion)
