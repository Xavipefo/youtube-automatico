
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
    "Como funcionan los satelites",
    "Por que el espacio es silencioso",
    "Como se producen los terremotos",
    "Por que los flamencos son rosas",
    "Que pasaria si la Tierra dejara de girar"
]

tema = random.choice(temas)

# =====================================
# 2. INSTRUCCIONES PARA QWEN3
# =====================================

prompt = f"""<|im_start|>system
Eres un guionista profesional de YouTube Shorts.
Responde siempre en español.
Escribe solamente el texto que debe pronunciar
el narrador, sin titulos ni explicaciones.
No muestres razonamientos internos.
<|im_end|>
<|im_start|>user
/no_think
Escribe un guion sobre: {tema}.

El guion debe tener entre 70 y 90 palabras.
Empieza con una frase sorprendente.
Explica el tema de forma sencilla y entretenida.
Termina con una pregunta interesante.

No incluyas instrucciones, titulos ni comentarios.
Devuelve exclusivamente la narracion.
<|im_end|>
<|im_start|>assistant
"""

# =====================================
# 3. LIMPIAR RESPUESTA
# =====================================

def limpiar_guion(texto):

    # Eliminar razonamiento de Qwen3
    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.DOTALL
    )

    # Eliminar prefijos de razonamiento
    if "</think>" in texto:
        texto = texto.split("</think>")[-1]

    # Eliminar etiquetas de conversación
    texto = re.sub(
        r"<\|[^>]+\|>",
        "",
        texto
    )

    # Eliminar encabezados
    texto = re.sub(
        r"^(Guion|Narrador|Texto|Narracion):\s*",
        "",
        texto.strip(),
        flags=re.IGNORECASE
    )

    return texto.strip().strip('"')

# =====================================
# 4. VALIDAR GUION
# =====================================

def guion_valido(texto):

    palabras = len(texto.split())

    if palabras < 60 or palabras > 110:
        print(
            f"Longitud incorrecta: {palabras} palabras"
        )
        return False

    instrucciones = [
        "escribe un guion",
        "no incluyas",
        "devuelve exclusivamente",
        "eres un guionista",
        "/no_think",
        "loading model",
        "available commands",
        "build:"
    ]

    for instruccion in instrucciones:
        if instruccion in texto.lower():
            print("Instrucciones detectadas")
            return False

    if "<think>" in texto.lower():
        return False

    return True

# =====================================
# 5. GENERAR GUION CON QWEN3
# =====================================

guion = None

for intento in range(1, 4):

    print(f"Intento {intento}/3", flush=True)

    resultado = subprocess.run(
        [
            "./llama.cpp/build/bin/llama-completion",
            "-m", "modelo.gguf",
            "-p", prompt,
            "-n", "450",
            "-c", "2048",
            "--temp", "0.7",
            "--no-display-prompt",
            "--simple-io",
            "--no-warmup"
        ],
        capture_output=True,
        text=True,
        timeout=180
    )

    if resultado.returncode != 0:
        print(
            "Error de Qwen3:",
            resultado.stderr[-1000:],
            flush=True
        )
        continue

    texto = limpiar_guion(resultado.stdout)

    if guion_valido(texto):
        guion = texto
        break

    print(
        "Respuesta no valida. Reintentando...",
        flush=True
    )

# =====================================
# 6. COMPROBAR RESULTADO
# =====================================

if not guion:
    raise RuntimeError(
        "No se pudo generar un guion valido "
        "despues de 3 intentos"
    )

# =====================================
# 7. GUARDAR GUION
# =====================================

os.makedirs("guiones", exist_ok=True)

ruta = "guiones/guion.txt"

with open(
    ruta,
    "w",
    encoding="utf-8"
) as archivo:
    archivo.write(guion)

print("\nGUION GENERADO CORRECTAMENTE")
print("Tema:", tema)
print("Palabras:", len(guion.split()))
print("-----------------------------")
print(guion)
