#!/usr/bin/env python3
"""AB-42: conservar el grupo del minijuego y el vídeo YouTube de cada prueba.

Solo registra vídeos con subida YT privada y verificada. Nunca publica
contenido ni cambia estados de privacidad.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
REGISTRO=ROOT/"canales/alerta_binaria/experimento_ab42.json"
ENSAYO=ROOT/"videos/experimento_ab42.json"
YOUTUBE=ROOT/"guiones/youtube_resultado.json"
TITULO=ROOT/"guiones/titulo.txt"


def registrar(registro=REGISTRO,ensayo=ENSAYO,youtube=YOUTUBE,
             titulo=TITULO,run_id=None):
    ensayo=json.loads(Path(ensayo).read_text(encoding="utf-8"))
    youtube=json.loads(Path(youtube).read_text(encoding="utf-8"))
    if youtube.get("canal")!="alerta_binaria" or not youtube.get("subido"):
        raise ValueError("AB-42: no existe subida confirmada de Alerta Binaria")
    if (youtube.get("privacidad_real")!="private" or
            youtube.get("privacidad_verificada") is not True):
        raise ValueError("AB-42: no se registra vídeo sin privacidad verificada")
    if ensayo.get("version")!="AB-42":
        raise ValueError("AB-42: el ensayo no se corresponde con esta versión")
    video_id=str(youtube.get("video_id") or "").strip()
    if not video_id:
        raise ValueError("AB-42: resultado de YouTube sin ID")
    ruta=Path(registro)
    datos=json.loads(ruta.read_text(encoding="utf-8"))
    regs=datos["registros"]
    if any(r.get("youtube_id")==video_id for r in regs):
        print("AB-42: vídeo ya registrado",video_id)
        return datos
    fila={
        "fecha_creacion_utc":datetime.now(timezone.utc).isoformat(),
        "youtube_id":video_id,
        "url":youtube.get("url","https://www.youtube.com/watch?v="+video_id),
        "tema":ensayo.get("tema",""),
        "titulo":Path(titulo).read_text(encoding="utf-8").strip(),
        "grupo":ensayo.get("grupo"),
        "variante":ensayo.get("variante"),
        "modo_elegido":ensayo.get("solicitud"),
        "asignacion":ensayo.get("asignacion"),
        "segundos":ensayo.get("duracion_s"),
        "fotos_diferentes":ensayo.get("fotografias_unicas"),
        "fotogramas_escenas":ensayo.get("escenas"),
        "privacidad":"private",
        "run_id":str(run_id or os.environ.get("GITHUB_RUN_ID","")),
        "fecha_publica":None,
        "visualizaciones_48h":None,
        "se_quedaron_pct_48h":None,
        "duracion_media_s_48h":None,
        "porcentaje_medio_visto_48h":None,
        "suscriptores_48h":None,
    }
    regs.append(fila)
    ruta.write_text(json.dumps(datos,ensure_ascii=False,indent=2)+"\n",
                    encoding="utf-8")
    print("AB-42: vídeo privado registrado para comparación",
          video_id,fila["grupo"],fila["variante"],flush=True)
    return datos


if __name__=="__main__":
    registrar()
