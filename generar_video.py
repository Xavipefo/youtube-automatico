
import os
import re
import subprocess
import textwrap
import wave
from pathlib import Path

GUION = Path("guiones/guion.txt")
AUDIO = Path("audio/narracion.wav")
SALIDA = Path("videos/short.mp4")
SUBTITULOS = Path("videos/subtitulos.srt")

SALIDA.parent.mkdir(parents=True, exist_ok=True)

if not GUION.exists() or not AUDIO.exists():
    raise FileNotFoundError(
        "Falta el guion o la narracion"
    )

texto = GUION.read_text(encoding="utf-8").strip()

if not texto:
    raise ValueError("El guion esta vacio")

# Obtener la duracion de la narracion
with wave.open(str(AUDIO), "rb") as wav:
    duracion = wav.getnframes() / wav.getframerate()

# Dividir el texto en grupos de palabras
palabras = texto.split()
grupos = [
    palabras[i:i + 6]
    for i in range(0, len(palabras), 6)
]

def tiempo_srt(segundos):
    horas = int(segundos // 3600)
    minutos = int((segundos % 3600) // 60)
    seg = int(segundos % 60)
    miliseg = round((segundos % 1) * 1000)

    if miliseg == 1000:
        seg += 1
        miliseg = 0

    return (
        f"{horas:02}:{minutos:02}:"
        f"{seg:02},{miliseg:03}"
    )

# Subtitulos con tiempos aproximados
total_palabras = len(palabras)
posicion = 0

with open(SUBTITULOS, "w", encoding="utf-8") as f:
    for indice, grupo in enumerate(grupos, 1):
        inicio = duracion * posicion / total_palabras
        posicion += len(grupo)
        fin = duracion * posicion / total_palabras

        f.write(f"{indice}\n")
        f.write(
            f"{tiempo_srt(inicio)} --> "
            f"{tiempo_srt(fin)}\n"
        )
        f.write(" ".join(grupo) + "\n\n")

# Crear fondo vertical animado y subtitulos
filtro = (
    "drawbox=x=0:y=0:w=iw:h=ih:"
    "color=0x111827:t=fill,"
    "drawbox="
    "x='(w-180)/2+60*sin(t/3)':"
    "y='h*0.25+80*cos(t/4)':"
    "w=180:h=180:"
    "color=0x164E63@0.55:t=fill,"
    "drawtext="
    "text='CURIOSIDADES CIENTIFICAS':"
    "fontcolor=0x67E8F9:"
    "fontsize=42:"
    "x=(w-text_w)/2:y=240,"
    "drawtext="
    "text='SABIAS QUE...':"
    "fontcolor=white:"
    "fontsize=75:"
    "x=(w-text_w)/2:y=680,"
    "subtitles=videos/subtitulos.srt:"
    "force_style='FontName=DejaVu Sans,"
    "FontSize=19,"
    "PrimaryColour=&H0000FFFF,"
    "OutlineColour=&H00000000,"
    "BorderStyle=1,"
    "Outline=2,"
    "Alignment=2,"
    "MarginV=350'"
)

comando = [
    "ffmpeg", "-y",
    "-f", "lavfi",
    "-i", "color=c=0x111827:s=1080x1920:r=25",
    "-i", str(AUDIO),
    "-filter_complex", f"[0:v]{filtro}[v]",
    "-map", "[v]",
    "-map", "1:a:0",
    "-c:v", "libx264",
    "-preset", "ultrafast",
    "-crf", "28",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac",
    "-b:a", "128k",
    "-t", str(duracion),
    "-movflags", "+faststart",
    str(SALIDA)
]

print("Generando video vertical...")

subprocess.run(
    comando,
    check=True,
    timeout=600
)

print("Video generado:", SALIDA)
print("Duracion:", round(duracion, 2), "segundos")
