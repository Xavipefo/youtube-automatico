#!/usr/bin/env python3
"""DN-45: rechazar Shorts sin suficientes fotografías temáticas verificadas.

No suple la revisión humana: la relevancia se comprueba mediante
títulos y metadatos de las fuentes, no mediante visión artificial.
"""
import argparse
import json
from pathlib import Path

from montar_imagenes_dn45 import MIN_FOTOS, MAX_PLANO, validar_titulo

RAIZ = Path(__file__).resolve().parent
VIDEO = RAIZ / "videos"


def comprobar(informe=VIDEO/"informe_imagenes_dn45.json", 
              mezcla=VIDEO/"informe_clips_nebular.json",
              formato=VIDEO/"formato_nebular.json"):
    informes=[Path(x) for x in (informe,mezcla,formato)]
    if any(not x.is_file() for x in informes):
        raise RuntimeError("DN-45: falta informe obligatorio de imágenes")
    data,final,base=[
        json.loads(p.read_text(encoding="utf-8"))
        for p in informes
    ]
    if data.get("canal")!="dato_nebular" or data.get("fase")!="DN-45":
        raise RuntimeError("DN-45: informe de otro canal o versión")
    if data.get("modo")!="imagen_primero" or base.get("formato")!="cientifico":
        raise RuntimeError("DN-45: no se ha usado el montaje fotográfico")
    if final.get("modo")!="DN-45":
        raise RuntimeError("DN-45: mezcla no corresponde al motor de imágenes")
    fotos=data.get("fotos",[])
    planos=data.get("plan",[])
    if (not isinstance(fotos,list) or len(fotos)<MIN_FOTOS or
            len({f.get("fuente") for f in fotos})<MIN_FOTOS):
        raise RuntimeError("DN-45: menos de tres fotografías distintas")
    if (not isinstance(planos,list) or len(planos)<8 or
            len(planos)!=data.get("escenas_totales") or
            len(planos)!=len(base.get("escenas",[]))):
        raise RuntimeError("DN-45: faltan escenas visuales")
    if float(data.get("cobertura_visual",0))<0.95:
        raise RuntimeError("DN-45: más del 5% del vídeo carece de fotografía")
    if (float(data.get("plano_max_segundos",999))>MAX_PLANO+.06
            or not all(0<float(p.get("duracion",0))<=MAX_PLANO+.06
                       for p in planos)):
        raise RuntimeError("DN-45: planos demasiado largos")
    fuentes={f["fuente"] for f in fotos}
    for i,p in enumerate(planos):
        if p.get("fuente") not in fuentes or p.get("origen") not in ("commons_foto","generado_localmente","inaturalist_foto"):
            raise RuntimeError(f"DN-45: plano {i+1} no tiene fotografía verificada")
        registro=next(f for f in fotos if f.get("fuente")==p["fuente"])
        if (p.get("origen") != registro.get("origen","commons_foto")
                or p.get("titulo") != registro.get("titulo")
                or not __import__("visuales_evidencia_dn109").validar(
                    data["tema"], registro, registro.get("pistas", []))):
            # El buscador ya verifica el título, pero repetir en QA impide
            # que un informe adulterado pase silenciosamente.
            raise RuntimeError(f"DN-45: título fuera de tema en plano {i+1}")
        ruta=(RAIZ / str(p.get("archivo",""))).resolve()
        if (not ruta.is_relative_to(RAIZ.resolve()) or
                not ruta.is_file() or ruta.stat().st_size < 5000):
            raise RuntimeError(f"DN-45: imagen {i+1} inexistente o demasiado pequeña")
    for f in fotos:
        if not f.get("licencia") or not f.get("autor") or not f.get("fuente"):
            raise RuntimeError("DN-45: foto sin metadatos o atribución")
    return {
        "imagenes_unicas":len(fotos),
        "planos":len(planos),
        "duracion":data["duracion"],
        "cobertura_visual":data["cobertura_visual"],
        "estado":"apto_para_revision_privada",
        "nota":"La relación semántica es heurística. No sustituye la revisión humana.",
    }


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--canal",choices=("dato_nebular",),required=True)
    parser.parse_args()
    resultado=comprobar()
    print("DN-45: banco de fotografías aprobado para prueba PRIVADA:",
          json.dumps(resultado,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
