"""Bloqueo conservador de material sexual y ajeno a la narración.

No sustituye un detector visual: sin verificación de píxeles independiente
la subida se bloquea, incluso si los metadatos parecen correctos.
"""
import json
import hashlib
import hmac
import os
from pathlib import Path

PROHIBIDOS = ("nude", "nudity", "naked", "topless", "breast", "porn", "erotic",
              "desnuda", "desnudo", "pecho descubierto", "sexo explícito",
              "lingerie", "bikini", "underwear", "boudoir")

def validar_evidencia(ruta, canal, formato, video=None):
    ruta = Path(ruta)
    if not ruta.is_file():
        return ["SEGURIDAD: falta análisis visual de píxeles obligatorio"]
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["SEGURIDAD: evidencia visual ilegible"]
    if not isinstance(datos, dict):
        return ["SEGURIDAD: evidencia inválida"]
    errores = []
    clave = os.environ.get("MEDIA_QA_HMAC_KEY", "")
    firma = datos.get("firma")
    cuerpo = {k: v for k, v in datos.items() if k != "firma"}
    serial = json.dumps(cuerpo, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    if not clave or not isinstance(firma, str) or not hmac.compare_digest(
        firma, hmac.new(clave.encode(), serial, hashlib.sha256).hexdigest()
    ):
        errores.append("SEGURIDAD: evidencia sin firma válida")
    if video is None:
        errores.append("SEGURIDAD: archivo final no identificado")
    else:
        try:
            with Path(video).open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            if digest != datos.get("video_sha256"):
                errores.append("SEGURIDAD: hash del vídeo no coincide")
        except OSError:
            errores.append("SEGURIDAD: vídeo final inaccesible")
    if datos.get("canal") != canal or datos.get("formato") != formato:
        errores.append("SEGURIDAD: evidencia de otro canal o formato")
    if datos.get("analisis_pixeles_real") is not True:
        errores.append("SEGURIDAD: no hay análisis real de píxeles")
    if datos.get("resultado") != "aprobado":
        errores.append("SEGURIDAD: material no aprobado")
    if not datos.get("modelo") or not datos.get("video_sha256"):
        errores.append("SEGURIDAD: falta trazabilidad del modelo o vídeo")
    escenas = datos.get("escenas")
    if not isinstance(escenas, list) or not escenas:
        errores.append("SEGURIDAD: no hay escenas examinadas")
    else:
        for i, escena in enumerate(escenas):
            if not isinstance(escena, dict) or not escena.get("sha256"):
                errores.append(f"SEGURIDAD: escena {i} sin hash")
                continue
            if escena.get("sexual_inapropiado") is not False:
                errores.append(f"SEGURIDAD: escena {i} sin descarte de desnudez")
            if escena.get("relevante_para_narracion") is not True:
                errores.append(f"SEGURIDAD: escena {i} sin relevancia confirmada")
            texto = str(escena.get("descripcion", "")).casefold()
            if any(x in texto for x in PROHIBIDOS):
                errores.append(f"SEGURIDAD: escena {i} con descripción prohibida")
    return errores


def exigir_evidencia(video, canal, formato):
    video = Path(video)
    errores = validar_evidencia(video.parent / "informe_seguridad_multimedia.json", canal, formato, video)
    if errores:
        raise RuntimeError("; ".join(errores))


def exigir_miniatura(video, miniatura, canal, formato):
    exigir_evidencia(video, canal, formato)
    datos = json.loads((Path(video).parent / "informe_seguridad_multimedia.json").read_text(encoding="utf-8"))
    with Path(miniatura).open("rb") as archivo:
        digest = hashlib.file_digest(archivo, "sha256").hexdigest()
    portadas = datos.get("miniaturas", [])
    if not isinstance(portadas, list) or not any(isinstance(p, dict) and p.get("sha256") == digest and p.get("sexual_inapropiado") is False and p.get("relevante_para_narracion") is True for p in portadas):
        raise RuntimeError("SEGURIDAD: miniatura sin evidencia visual firmada")
