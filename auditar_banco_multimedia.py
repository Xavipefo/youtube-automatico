"""Audita imágenes locales, registra hallazgos por hash y falla ante errores."""
import argparse
import json
from pathlib import Path
from seguridad_cuarentena import bloquear, huella, exigir_no_cuarentena
from analizar_seguridad_multimedia import CLASES, UMBRAL
import math

def auditar(raiz, registro, detector):
    raiz = Path(raiz)
    if not raiz.is_dir() or not Path(registro).is_dir():
        raise ValueError("Banco o registro no disponible")
    resultados = []
    for archivo in sorted(raiz.rglob("*")):
        if not archivo.is_file() or archivo.suffix.lower() not in {".jpg",".jpeg",".png",".webp",".bmp"}:
            continue
        digest = huella(archivo)
        try:
            exigir_no_cuarentena(archivo, registro)
            detecciones = detector.detect(str(archivo))
            if not isinstance(detecciones, list):
                raise ValueError("Detector invalido")
            hallazgos = []
            for d in detecciones:
                score = float(d["score"])
                if not math.isfinite(score) or not 0 <= score <= 1:
                    raise ValueError("Score invalido")
                if d["class"] in CLASES and score >= UMBRAL:
                    hallazgos.append(d["class"])
            if huella(archivo) != digest:
                raise ValueError("Archivo modificado")
            if hallazgos:
                bloquear(archivo, registro, "Desnudez detectada")
            estado = "bloqueado" if hallazgos else "requiere_revision_semantica"
        except Exception as exc:
            estado = "error_o_cuarentena"
        resultados.append({"archivo": str(archivo.relative_to(raiz)), "sha256": digest, "estado": estado})
    if not resultados:
        raise ValueError("Banco sin imagenes auditables")
    return resultados

def main():
    p = argparse.ArgumentParser()
    for nombre in ("banco","registro","salida"):
        p.add_argument("--"+nombre, required=True)
    a = p.parse_args()
    from nudenet import NudeDetector
    resultados = auditar(a.banco, a.registro, NudeDetector())
    Path(a.salida).write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    if any(r["estado"] != "requiere_revision_semantica" for r in resultados):
        raise SystemExit(2)

if __name__ == "__main__":
    main()
