
import os
import random
import re
import subprocess

# =====================================
# 1. CONFIGURACION
# =====================================

MODELO = "modelo.gguf"
EJECUTABLE = "./llama.cpp/build/bin/llama-cli"
ARCHIVO_GUION = "guiones/guion.txt"

MAX_INTENTOS = 3

# =====================================
# 2. TEMAS PARA LOS VIDEOS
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
# 3. INSTRUCCIONES PARA QWEN3
# =====================================

prompt = f"""
Escribe un guion original para un video de
YouTube sobre el siguiente tema:

{tema}

REQUISITOS:

- Escribe aproximadamente 150 palabras.
- Intenta mantenerte entre 130 y 180 palabras.
- No alargues el texto innecesariamente.
- Utiliza español de España.
- Empieza con una frase sorprendente.
- Explica el tema de forma sencilla.
- Mantén la atención del espectador.
- Utiliza información científicamente correcta.
- No inventes datos ni cifras.
- Termina con una pregunta interesante.
- No incluyas títulos ni encabezados.
- No incluyas listas ni numeraciones.
- No incluyas instrucciones.
- No incluyas comentarios adicionales.
- No incluyas indicaciones para editar el vídeo.
- No escribas introducciones como
  "Aquí tienes el guion".
- Escribe únicamente las palabras que
  debe pronunciar el narrador.

Devuelve exclusivamente el texto de la narración.
"""

# =====================================
# 4. LIMPIAR RESPUESTA
# =====================================

def limpiar_guion(texto):

    # Eliminar bloques de razonamiento
    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.DOTALL | re.IGNORECASE
    )

    # Rechazar razonamientos incompletos
    if re.search(r"<think>", texto, re.IGNORECASE):
        return ""

    # Eliminar etiquetas especiales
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

    # Normalizar espacios
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip().strip('"')

# =====================================
# 5. VALIDAR GUION
# =====================================

def guion_valido(texto):

    if not texto.strip():
        print("El guion esta vacio", flush=True)
        return False

    palabras = len(texto.split())

    print(
        f"Palabras generadas: {palabras}",
        flush=True
    )

    instrucciones = [
        "escribe un guion",
        "requisitos:",
        "no incluyas",
        "devuelve exclusivamente",
        "loading model",
        "available commands",
        "/no_think",
        "<|im_start|>",
        "<think>"
    ]

    texto_minusculas = texto.lower()

    for instruccion in instrucciones:
        if instruccion in texto_minusculas:
            print(
                "Instrucciones detectadas:",
                instruccion,
                flush=True
            )
            return False

    # Comprobar que termina con puntuacion
    if texto[-1] not in ".?!":
        print(
            "El guion parece incompleto",
            flush=True
        )
        return False

    return True

# =====================================
# 6. GENERAR GUION CON QWEN3
# =====================================

guion = None

for intento in range(1, MAX_INTENTOS + 1):

    print(
        f"Generando guion. Intento "
        f"{intento}/{MAX_INTENTOS}",
        flush=True
    )

    try:
        resultado = subprocess.run(
            [
                EJECUTABLE,
                "-m", MODELO,
                "-p", prompt,
                "--single-turn",
                "--reasoning", "off",
                "--no-display-prompt",
                "--no-show-timings",
                "--simple-io",
                "-n", "450",
                "-c", "2048",
                "--temp", "0.6"
            ],
            capture_output=True,
            text=True,
            timeout=300
        )

    except subprocess.TimeoutExpired:
        print(
            "Tiempo de espera agotado",
            flush=True
        )
        continue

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

    print(
        "Vista previa del guion:",
        texto[:500],
        flush=True
    )

    if guion_valido(texto):
        guion = texto
        break

    print(
        "Guion no valido. Reintentando...",
        flush=True
    )

# =====================================
# 7. COMPROBAR RESULTADO
# =====================================

if not guion:
    raise RuntimeError(
        "No se pudo generar un guion valido "
        "despues de 3 intentos"
    )

# =====================================
# 8. GUARDAR GUION
# =====================================

os.makedirs("guiones", exist_ok=True)

with open(
    ARCHIVO_GUION,
    "w",
    encoding="utf-8"
) as archivo:
    archivo.write(guion)

print("\nGUION GENERADO CORRECTAMENTE")
print("Tema:", tema)
print("Palabras:", len(guion.split()))
print("-----------------------------")
print(guion)
