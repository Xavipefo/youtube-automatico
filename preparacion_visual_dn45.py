#!/usr/bin/env python3
"""DN-104: preselección visual ANTES de modelos, voz y render.

Verifica fotos reales y licencias en Wikimedia Commons, guarda las mismas
imágenes para el render y permite saltar temporalmente temas automáticos
sin recursos. No modifica la cola ni marca temas como publicados.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent
CACHE = RAIZ / "videos" / "imagenes_dn45_preflight"
MANIFEST = CACHE / "manifest.json"
INFORME = RAIZ / "videos" / "preflight_visual_dn45.json"
MAX_TEMAS = 5


def candidatos(tema_explicito="", limite=MAX_TEMAS):
    from cola_editorial import pendientes
    from generar_guion_local import configuracion, leer_lista
    temas_path, historial_path, _ = configuracion("dato_nebular")
    temas = leer_lista(temas_path)
    historial = leer_lista(historial_path)
    if tema_explicito:
        if tema_explicito not in temas or tema_explicito in historial:
            raise ValueError("Tema explícito inexistente o ya publicado; no duplicar")
        return [tema_explicito]
    lista = pendientes("dato_nebular", "short", temas, historial)
    if not lista:
        raise RuntimeError("Sin temas científicos pendientes")
    return lista[:limite]


def guardar(tema, fotos):
    CACHE.mkdir(parents=True, exist_ok=True)
    registros = []
    for i, foto in enumerate(fotos):
        nombre = f"dn45_preflight_{i:02}.png"
        ruta = CACHE / nombre
        foto["imagen"].save(ruta, format="PNG")
        registros.append({
            "archivo": nombre,
            "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest(),
            "atribucion": foto["atribucion"],
            "consulta": foto["consulta"],
            "pistas": foto["pistas"],
        })
    data = {"version": "DN-104", "tema": tema, "fotos": registros}
    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def cargar(tema):
    """Solo acepta las fotos exactas y atributos verificados en el preflight."""
    from montar_imagenes_dn45 import MIN_FOTOS, validar_titulo
    if not MANIFEST.is_file():
        return None
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if data.get("version") != "DN-104" or data.get("tema") != tema:
        return None
    registros = data.get("fotos")
    if not isinstance(registros, list) or not MIN_FOTOS <= len(registros) <= 6:
        raise RuntimeError("DN-104: manifiesto visual incompleto")
    fotos, fuentes = [], set()
    for registro in registros:
        nombre = registro.get("archivo", "")
        if not isinstance(nombre, str) or not nombre.startswith("dn45_preflight_") or "/" in nombre:
            raise RuntimeError("DN-104: archivo de imagen inválido")
        ruta = CACHE / nombre
        if not ruta.is_file() or hashlib.sha256(ruta.read_bytes()).hexdigest() != registro.get("sha256"):
            raise RuntimeError("DN-104: imagen modificada desde la verificación")
        atrib = registro.get("atribucion", {})
        pistas = registro.get("pistas", ())
        fuente = atrib.get("fuente", "")
        if (fuente in fuentes or not fuente.startswith("https://commons.wikimedia.org/")
                or not atrib.get("licencia") or not atrib.get("autor")
                or not isinstance(pistas, list) or not pistas
                or not validar_titulo(tema, atrib.get("titulo", ""), pistas)):
            raise RuntimeError("DN-104: fuente, metadatos o tema no verificables")
        with Image.open(ruta) as original:
            if min(original.size) < 280:
                raise RuntimeError("DN-104: resolución insuficiente")
            imagen = original.convert("RGB")
        fotos.append({"imagen": imagen, "atribucion": atrib,
                      "consulta": registro.get("consulta", ""), "pistas": pistas})
        fuentes.add(fuente)
    return fotos


def preparar(tema_manual="", limite=MAX_TEMAS, buscar=None):
    """Seleccionar el primer tema con >=3 fotos reales y originales verificadas.

    Un tema explícito jamás se sustituye. Los automáticos sin cobertura se
    omiten SOLO EN ESTA EJECUCIÓN; no se pierden de la cola editorial.
    """
    from montar_imagenes_dn45 import buscar_banco
    INFORME.parent.mkdir(parents=True, exist_ok=True)
    intentos = []
    elegida = None
    for tema in candidatos(tema_manual, limite):
        try:
            fotos, incidencias = buscar_banco(tema, "", buscar=buscar)
            guardar(tema, fotos)
            elegida = tema
            intentos.append({"tema": tema, "estado": "verificado",
                             "fotos": len(fotos), "incidencias": incidencias[-4:]})
            break
        except (RuntimeError, ValueError, OSError, TimeoutError) as e:
            intentos.append({"tema": tema, "estado": "sin_cobertura",
                             "motivo": str(e)[:500]})
            print("DN-104: descartado temporalmente:", tema, str(e)[:200], flush=True)
    INFORME.write_text(json.dumps({
        "version": "DN-104", "seleccionado": elegida, "intentos": intentos,
        "publicacion_automatica": False
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    if not elegida:
        raise RuntimeError("DN-104: no hay tema con 3 fotografías verificadas; "
                           "se detiene antes del modelo, narración y YouTube")
    if os.getenv("GITHUB_ENV"):
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as salida:
            salida.write("DN_PREFLIGHT_TEMA=" + elegida + "\n")
    print("DN-104: tema visualmente apto:", elegida, flush=True)
    return elegida


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tema", default="")
    parser.add_argument("--max-temas", type=int, default=MAX_TEMAS)
    args = parser.parse_args()
    if not 1 <= args.max_temas <= MAX_TEMAS:
        parser.error("Número de candidatos fuera del límite")
    preparar(args.tema, args.max_temas)


if __name__ == "__main__":
    main()
