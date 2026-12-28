"""Auditoría integral experimental. No sube ni genera vídeos."""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile
import math
from analizar_seguridad_multimedia import analizar
from seguridad_coherencia import Coherencia
from seguridad_cuarentena import bloquear, exigir_no_cuarentena, huella

def auditar(video, escenas, registro, canal, formato, detector, coherencia):
    import cv2
    digest = exigir_no_cuarentena(video, registro)
    resultado = analizar(video, detector)
    if resultado["video_sha256"] != digest:
        raise ValueError("Archivo modificado")
    if resultado["hallazgos"]:
        bloquear(video, registro, "desnudez detectada")
        raise ValueError("Contenido sexual detectado")
    total = resultado["fotogramas_analizados"]
    if not isinstance(escenas, list) or not escenas:
        raise ValueError("Falta mapa de narración")
    cursor = 0
    for e in escenas:
        if type(e["inicio"]) is not int or type(e["fin"]) is not int or e["inicio"] != cursor or not cursor < e["fin"] <= total:
            raise ValueError("Cobertura de escenas inválida")
        if not isinstance(e["narracion"], str) or not e["narracion"].strip():
            raise ValueError("Narración ausente")
        cursor = e["fin"]
    if cursor != total:
        raise ValueError("Escenas no cubren vídeo completo")
    cap = cv2.VideoCapture(str(video))
    informes = []
    try:
        with tempfile.TemporaryDirectory() as tmp:
            imagen = str(Path(tmp) / "frame.png")
            for e in escenas:
                hashes = hashlib.sha256()
                minimo = 1.0
                for _ in range(e["inicio"], e["fin"]):
                    ok, frame = cap.read()
                    if not ok or not cv2.imwrite(imagen, frame):
                        raise ValueError("Fotograma inaccesible")
                    hashes.update(bytes.fromhex(huella(imagen)))
                    evaluacion = coherencia.evaluar(imagen, e["narracion"])
                    score = float(evaluacion["similitud"])
                    if not math.isfinite(score) or not evaluacion["relevante_para_narracion"]:
                        raise ValueError("Escena incoherente")
                    minimo = min(minimo, score)
                informes.append({"sha256": hashes.hexdigest(), "inicio": e["inicio"], "fin": e["fin"],
                    "narracion_sha256": hashlib.sha256(e["narracion"].encode()).hexdigest(),
                    "sexual_inapropiado": False, "relevante_para_narracion": True, "similitud_minima": minimo})
            if cap.read()[0]:
                raise ValueError("Fotogramas adicionales")
    finally:
        cap.release()
    if huella(video) != digest:
        raise ValueError("Vídeo modificado durante auditoría")
    return {"canal": canal, "formato": formato, "video_sha256": digest,
            "analisis_pixeles_real": True, "modelo": "NudeNet + CLIP multilingüe",
            "fotogramas_analizados": total, "escenas": informes,
            "resultado": "requiere_revision_humana"}

def firmar(datos, clave):
    if not clave or "firma" in datos:
        raise ValueError("Firma inválida")
    serial = json.dumps(datos, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return dict(datos, firma=hmac.new(clave.encode(), serial, hashlib.sha256).hexdigest())

def auditar_miniatura(imagen, narracion, registro, detector, coherencia):
    digest = exigir_no_cuarentena(imagen, registro)
    detecciones = detector.detect(str(imagen))
    if not isinstance(detecciones, list):
        raise ValueError("Detector inválido")
    from analizar_seguridad_multimedia import CLASES, UMBRAL
    for d in detecciones:
        score = float(d["score"])
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Puntuación inválida")
        if d["class"] in CLASES and score >= UMBRAL:
            bloquear(imagen, registro, "Miniatura inapropiada")
            raise ValueError("Miniatura inapropiada")
    resultado = coherencia.evaluar(imagen, narracion)
    if not resultado["relevante_para_narracion"] or huella(imagen) != digest:
        raise ValueError("Miniatura incoherente o modificada")
    return {"sha256": digest, "sexual_inapropiado": False,
            "relevante_para_narracion": True, "similitud": resultado["similitud"]}

def main():
    p = argparse.ArgumentParser()
    for nombre in ("video", "escenas", "registro", "canal", "formato", "salida"):
        p.add_argument("--" + nombre, required=True)
    p.add_argument('--miniatura', action='append', required=True)
    a = p.parse_args()
    salida = Path(a.salida)
    salida.unlink(missing_ok=True)
    from nudenet import NudeDetector
    escenas = json.loads(Path(a.escenas).read_text(encoding="utf-8"))
    detector, coherencia = NudeDetector(), Coherencia()
    datos = auditar(a.video, escenas, a.registro, a.canal, a.formato, detector, coherencia)
    narracion = " ".join(e["narracion"] for e in escenas)
    datos["miniaturas"] = [auditar_miniatura(p, narracion, a.registro, detector, coherencia) for p in a.miniatura]
    salida.write_text(json.dumps(firmar(datos, os.environ.get("MEDIA_QA_HMAC_KEY")), ensure_ascii=False), encoding="utf-8")
    # Hasta calibración y revisión independiente, nunca aprobar automáticamente.
    raise SystemExit(3)

if __name__ == "__main__":
    main()
