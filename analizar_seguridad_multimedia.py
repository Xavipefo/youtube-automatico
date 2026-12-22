"""Detector local de píxeles. No autoriza subidas por sí solo."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import tempfile

CLASES = {"FEMALE_BREAST_EXPOSED", "FEMALE_GENITALIA_EXPOSED",
          "MALE_GENITALIA_EXPOSED", "BUTTOCKS_EXPOSED", "ANUS_EXPOSED"}
UMBRAL = 0.25

def analizar(video, detector):
    import cv2
    video = Path(video)
    with video.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise ValueError("Vídeo ilegible")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total <= 0:
        cap.release()
        raise ValueError("Número de fotogramas desconocido")
    n = 0
    hallazgos = []
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ruta = str(Path(tmp) / "frame.png")
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                if not cv2.imwrite(ruta, frame):
                    raise IOError("No se pudo extraer fotograma")
                detecciones = detector.detect(ruta)
                if not isinstance(detecciones, list):
                    raise ValueError("Respuesta inválida del detector")
                for d in detecciones:
                    score = float(d["score"])
                    if not math.isfinite(score) or not 0 <= score <= 1:
                        raise ValueError("Puntuación inválida")
                    if d["class"] in CLASES and score >= UMBRAL:
                        hallazgos.append({"fotograma": n, "clase": d["class"], "score": score})
                n += 1
    finally:
        cap.release()
    if n != total:
        raise ValueError(f"Decodificación incompleta: {n}/{total}")
    with video.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise ValueError("Vídeo modificado durante análisis")
    return {"video_sha256": digest, "fotogramas_analizados": n,
            "detector": "NudeNet", "umbral": UMBRAL, "hallazgos": hallazgos,
            "estado": "bloqueado" if hallazgos else "requiere_revision_semantica"}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--video", required=True)
    p.add_argument("--salida", required=True)
    a = p.parse_args()
    salida = Path(a.salida)
    salida.unlink(missing_ok=True)
    from nudenet import NudeDetector
    resultado = analizar(a.video, NudeDetector())
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    if resultado["hallazgos"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
