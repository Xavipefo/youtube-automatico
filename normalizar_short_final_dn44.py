#!/usr/bin/env python3
"""DN-44: exportar 720x1280 DESPUÉS de insertar recursos y auditar.

El montaje interno trabaja a 540x960. Exportar antes rompe la mezcla
multimedia DN-39 y la auditoría Fase 18. Esta herramienta solo hace la
exportación final, preserva audio y comprueba resolución/duración.
"""
import argparse
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VIDEO = ROOT / "videos/short.mp4"
FORMATO = ROOT / "videos/formato_nebular.json"
AUDITORIA = ROOT / "videos/auditoria_visual_fase18.json"


def sondar(ruta):
    info = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration:stream=codec_type,width,height",
        "-of", "json", str(ruta)
    ], capture_output=True, text=True, check=True, timeout=20)
    data = json.loads(info.stdout)
    video = next((s for s in data["streams"]
                  if s.get("codec_type") == "video"), None)
    audio = next((s for s in data["streams"]
                  if s.get("codec_type") == "audio"), None)
    if not video or not audio:
        raise RuntimeError("DN-44: falta pista de vídeo o audio")
    return (int(video["width"]), int(video["height"]),
            float(data["format"]["duration"]))


def exportar(video=VIDEO, formato=FORMATO, auditoria=AUDITORIA):
    video, formato, auditoria = map(Path, (video, formato, auditoria))
    if os.getenv("CANAL", "dato_nebular") != "dato_nebular":
        raise RuntimeError("DN-44: exportación reservada a Dato Nebular")
    plan = json.loads(formato.read_text(encoding="utf-8"))
    revision = json.loads(auditoria.read_text(encoding="utf-8"))
    if plan.get("formato") != "cientifico":
        raise RuntimeError("DN-44: no se permite exportar respaldo clásico")
    if (revision.get("estado") not in ("CORRECTO", "REVISADO_CON_AVISOS")
            or revision.get("bloqueos")):
        raise RuntimeError("DN-44: la auditoría visual no ha aprobado el vídeo")
    ancho, alto, duracion = sondar(video)
    if (ancho, alto) != (540, 960):
        raise RuntimeError(
            f"DN-44: el montaje interno debe ser 540x960; es {ancho}x{alto}"
        )
    temporal = video.with_name("short_dn44_final.tmp.mp4")
    try:
        subprocess.run([
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-y", "-i", str(video),
            "-vf", "scale=720:1280:flags=lanczos,setsar=1",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p", "-c:a", "copy",
            "-movflags", "+faststart", str(temporal)
        ], check=True, timeout=120)
        if not temporal.is_file() or temporal.stat().st_size < 20000:
            raise RuntimeError("DN-44: MP4 final incompleto")
        w, h, nueva = sondar(temporal)
        if (w, h) != (720, 1280) or abs(duracion - nueva) > 0.5:
            raise RuntimeError("DN-44: salida o sincronización no válidas")
        os.replace(temporal, video)
        print(
            "DN-44: exportación final a 720x1280 correcta;"
            " audio original conservado; reescalado, no render nativo.",
            flush=True
        )
    finally:
        temporal.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--canal", choices=("dato_nebular",), required=True)
    parser.parse_args()
    exportar()


if __name__ == "__main__":
    main()
