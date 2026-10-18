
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
    "Que pasaria si la Tierra dejara de girar",
    "Por que los gatos ronronean",
    "Como funciona el cerebro humano",
    "Por que existen las auroras boreales",
    "Como se forman los volcanes",
    "Que ocurriria si desapareciera la Luna"
]

tema = random.choice(temas)

# =====================================
# 2. CREAR INSTRUCCIONES
# =====================================

prompt = f"""
Escribe un guion original para un YouTube Short
sobre el siguiente tema: {tema}.

REQUISITOS:
- Idioma: español de España.
- Entre 70 y 90 palabras.
- Comienza con una frase que llame la atencion.
- Explica una curiosidad real y sorprendente.
- Utiliza un lenguaje sencillo y entretenido.
- Termina con una pregunta interesante.
- No inventes datos ni cifras.
- No incluyas titulos.
- No incluyas listas.
- No incluyas instrucciones.
- No incluyas comentarios adicionales.
- No incluyas indicaciones para editar el video.
- Escribe solamente las palabras del narrador.

Devuelve exclusivamente el texto de la narracion.
"""

# =====================================
# 3. LIMPIAR RESPUESTA
# =====================================

def limpiar_guion(texto):

    # Eliminar razonamientos completos
    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.DOTALL
    )

    # Si quedan razonamientos incompletos,
    # rechazar la respuesta
    if "<think>" in texto:
        return ""

    # Eliminar etiquetas especiales
    texto = re.sub(
        r"<\|[^>]+\|>",
        "",
        texto
    )

    # Eliminar posibles encabezados
    texto = re.sub(
        r"^(Guion|Narrador|Texto|Narracion):\s*",
        "",
        texto.strip(),
        flags=re.IGNORECASE
    )

    # Normalizar espacios
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip().strip('"')

# =====================================
# 4. VALIDAR RESPUESTA
# =====================================

def guion_valido(texto):

    if not texto:
        return False

    palabras = len(texto.split())

    print(
        f"Palabras generadas: {palabras}",
        flush=True
    )

    if palabras < 60 or palabras > 110:
        return False

    instrucciones = [
        "escribe un guion",
        "requisitos:",
        "no incluyas",
        "devuelve exclusivamente",
        "loading model",
        "available commands",
        "/no_think",
        "<|im_start|>"
    ]

    texto_minusculas = texto.lower()

    for instruccion in instrucciones:
        if instruccion in texto_minusculas:
            return False

    return True

# =====================================
# 5. GENERAR GUION
# =====================================

guion = None

for intento in range(1, 4):

    print(
        f"Generando guion. Intento {intento}/3",
        flush=True
    )

    resultado = subprocess.run(
        [
            "./llama.cpp/build/bin/llama-cli",
            "-m", "modelo.gguf",
            "-p", prompt,
            "--single-turn",
            "--reasoning", "off",
            "--no-display-prompt",
            "--no-show-timings",
            "--simple-io",
            "-n", "350",
            "-c", "2048",
            "--temp", "0.7"
        ],
        capture_output=True,
        text=True,
        timeout=300
    )

    if resultado.returncode != 0:
        print(
            "Error ejecutando Qwen3:",
            resultado.stderr[-1500:],
            flush=True
        )
        continue

    texto = limpiar_guion(
        resultado.stdout
    )

    if guion_valido(texto):
        guion = texto
        break

    print(
        "Guion no valido. Reintentando...",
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
