
import os
import subprocess
import wave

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

# Informar de la duracion real sin alterar la narracion.
with wave.open(RUTA_AUDIO, "rb") as archivo_audio:
    frecuencia = archivo_audio.getframerate()
    if frecuencia <= 0:
        raise RuntimeError("Frecuencia del audio invalida")
    duracion = archivo_audio.getnframes() / frecuencia

print(f"Duracion del audio: {duracion:.1f} segundos")
print(f"Palabras narradas: {len(guion.split())}")

if os.environ.get("CANAL", "dato_nebular").strip() == "dato_nebular":
    if duracion > 40:
        print("AVISO: La narracion supera los 40 segundos")
