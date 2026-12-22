"""Mapa temporal conservador; no certifica la transcripción del audio."""
import json
import math
from pathlib import Path

def guardar_mapa(video, subtitulos, salida):
    import cv2
    salida = Path(salida)
    salida.unlink(missing_ok=True)
    cap = cv2.VideoCapture(str(video))
    try:
        if not cap.isOpened():
            raise ValueError("Video ilegible")
        fps = float(cap.get(cv2.CAP_PROP_FPS))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        cap.release()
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
