"""Mapa temporal conservador; no certifica la transcripción del audio."""
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path

def guardar_mapa(video, subtitulos, salida):
    salida = Path(salida)
    salida.unlink(missing_ok=True)
    datos = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
        "-show_entries", "stream=avg_frame_rate,nb_read_frames", "-of", "json", str(video)
    ]))
    stream = datos["streams"][0]
    fps = float(Fraction(stream["avg_frame_rate"]))
    total = int(stream["nb_read_frames"])
    if not math.isfinite(fps) or fps <= 0 or total <= 0:
        raise ValueError("Tiempo de video invalido")
    intervalos = [(float(a), float(b), str(t).strip()) for a,b,t in subtitulos]
    if not intervalos or any(not math.isfinite(a) or not math.isfinite(b) or a >= b or not t for a,b,t in intervalos):
        raise ValueError("Subtitulos invalidos")
    mapa = []
    for n in range(total):
        instante = n / fps
        textos = [t for a,b,t in intervalos if a <= instante < b]
        if not textos:
            raise ValueError("Fotograma sin narracion temporal: " + str(n))
        texto = " ".join(textos)
        if mapa and mapa[-1]["narracion"] == texto:
            mapa[-1]["fin"] = n + 1
        else:
            mapa.append({"inicio": n, "fin": n+1, "narracion": texto})
    salida.write_text(json.dumps(mapa, ensure_ascii=False), encoding="utf-8")
