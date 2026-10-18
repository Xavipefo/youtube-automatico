
import os
import subprocess

RUTA_GUION = "guiones/guion.txt"
RUTA_AUDIO = "audio/narracion.wav"

os.makedirs("audio", exist_ok=True)

with open(RUTA_GUION, "r", encoding="utf-8") as f:
    guion = f.read().strip()

if not guion:
    raise ValueError("El guion está vacío")

subprocess.run(
    [
        "piper",
        "--model", "voz/es_ES-sharvard-medium.onnx",
        "--output_file", RUTA_AUDIO
    ],
    input=guion,
    text=True,
    check=True,
    timeout=180
)

print("Narración generada correctamente")
print("Archivo:", RUTA_AUDIO)
