"""Bloqueo conservador de material sexual y ajeno a la narración.

No sustituye un detector visual: sin verificación de píxeles independiente
la subida se bloquea, incluso si los metadatos parecen correctos.
"""
import json
from pathlib import Path

PROHIBIDOS = ("nude", "nudity", "naked", "topless", "breast", "porn", "erotic",
              "desnuda", "desnudo", "pecho descubierto", "sexo explícito",
              "lingerie", "bikini", "underwear", "boudoir")

def validar_evidencia(ruta, canal, formato):
    ruta = Path(ruta)
    if not ruta.is_file():
        return ["SEGURIDAD: falta análisis visual de píxeles obligatorio"]
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["SEGURIDAD: evidencia visual ilegible"]
    errores = []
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
