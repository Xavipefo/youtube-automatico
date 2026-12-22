"""Registro local de cuarentena por contenido; no elimina originales."""
import hashlib
import json
import os
from pathlib import Path
import tempfile

def huella(archivo):
    with Path(archivo).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def bloquear(archivo, registro, motivo):
    registro = Path(registro)
    registro.mkdir(parents=True, exist_ok=True)
    digest = huella(archivo)
    destino = registro / (digest + ".json")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=registro, delete=False) as f:
        temporal = f.name
        json.dump({"sha256": digest, "motivo": str(motivo)}, f)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(temporal, destino)
    finally:
        Path(temporal).unlink(missing_ok=True)
    return digest

def exigir_no_cuarentena(archivo, registro):
    registro = Path(registro)
    if not registro.is_dir():
        raise ValueError("Registro de cuarentena no disponible")
    digest = huella(archivo)
    if (registro / (digest + ".json")).exists():
        raise ValueError("Recurso en cuarentena: " + digest)
    return digest
