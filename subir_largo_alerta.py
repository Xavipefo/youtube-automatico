#!/usr/bin/env python3
"""AB-50: subir únicamente en PRIVADO un documental validado a Alerta Binaria."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from googleapiclient.http import MediaFileUpload

from subir_youtube import obtener_cliente_youtube, verificar_canal
from subir_youtube_largo import buscar_publicacion_previa

BASE=Path(__file__).resolve().parent
TRABAJO=BASE/"videos_largos_alerta/trabajo"
HISTORIAL=BASE/"canales/alerta_binaria/historial_largos.json"
RESULTADO=TRABAJO/"youtube_largo_resultado.json"


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def comprobar_preparacion():
    # AB-90: si falta una de las tres parejas título/portada no se sube nada.
    from experimento_documentales_ab import validar_paquete
    validar_paquete(TRABAJO)
    rutas=[TRABAJO/"documental.mp4",TRABAJO/"titulo.txt",
           TRABAJO/"descripcion.txt",TRABAJO/"miniatura.jpg",
           TRABAJO/"control_calidad.json"]
    for ruta in rutas:
        if not ruta.is_file() or ruta.stat().st_size==0:
            raise RuntimeError("Falta archivo audiovisual: "+str(ruta))
    control=leer(rutas[-1])
    if (control.get("canal")!="alerta_binaria" or
        control.get("estado")!="apto_para_subida_privada" or
        control.get("privacidad")!="private" or
        control.get("revision_humana_pendiente") is not True or
        control.get("fotografias_distintas",0)<3 or
        control.get("chapters")!=7 or
        control.get("ancho")!=1280 or control.get("alto")!=720 or
        not 185 <= float(control.get("duracion_segundos",0)) <= 1020):
        raise RuntimeError("El documental no cumple las validaciones obligatorias")
    hist=leer(HISTORIAL) if HISTORIAL.is_file() else []
    if any((x if isinstance(x,str) else x.get("id"))==control["tema_id"] for x in hist):
        raise RuntimeError("Documental registrado anteriormente: "+control["tema_id"])
    if RESULTADO.exists():
        raise RuntimeError("Ya existe comprobante de subida. No duplicar en YouTube")
    return control


def comprobar_privacidad(youtube,video_id):
    respuesta=youtube.videos().list(part="status",id=video_id).execute()
    vids=respuesta.get("items",[])
    if len(vids)!=1 or vids[0].get("status",{}).get("privacyStatus")!="private":
        raise RuntimeError("YouTube no confirma que el vídeo esté en PRIVADO")


def subir():
    from seguridad_multimedia import exigir_evidencia
    exigir_evidencia(TRABAJO/"documental.mp4", "alerta_binaria", "largo")
    from seguridad_multimedia import exigir_miniatura
    exigir_miniatura(TRABAJO/"documental.mp4", TRABAJO/"miniatura.jpg", "alerta_binaria", "largo")
    control=comprobar_preparacion()
    youtube=obtener_cliente_youtube()
    verificar_canal(youtube,"alerta_binaria")
    titulo=(TRABAJO/"titulo.txt").read_text(encoding="utf-8").strip()
    descripcion=(TRABAJO/"descripcion.txt").read_text(encoding="utf-8").strip()
    marcador="AB-LARGO-"+control["tema_id"]
    previo,estado=buscar_publicacion_previa(youtube,marcador,titulo)
    if previo:
        if estado!="private":
            raise RuntimeError("Un vídeo con ese título/tema ya existe y no está privado")
        video_id=previo
        reutilizado=True
    else:
        cuerpo={
            "snippet":{
                "title":titulo[:100],
                "description":descripcion[:5000],
                "tags":[marcador,"Alerta Binaria","ciberseguridad","seguridad digital"],
                "categoryId":"27"
            },
            "status":{"privacyStatus":"private","selfDeclaredMadeForKids":False}
        }
        request=youtube.videos().insert(
            part="snippet,status",body=cuerpo,
            media_body=MediaFileUpload(str(TRABAJO/"documental.mp4"),
                mimetype="video/mp4",chunksize=8*1024*1024,resumable=True))
        respuesta=None
        while respuesta is None:
            _,respuesta=request.next_chunk()
        video_id=respuesta.get("id")
        if not video_id:
            raise RuntimeError("YouTube no devolvió un ID. Revisar Studio antes de reintentar")
        reutilizado=False
    comprobar_privacidad(youtube,video_id)
    miniatura=False
    try:
        from seguridad_multimedia import exigir_miniatura
        exigir_miniatura(TRABAJO/"documental.mp4", TRABAJO/"miniatura.jpg", "alerta_binaria", "largo")
        youtube.thumbnails().set(videoId=video_id,media_body=MediaFileUpload(
            str(TRABAJO/"miniatura.jpg"),mimetype="image/jpeg")).execute()
        miniatura=True
    except Exception as e:
        print("AVISO: miniatura no aplicada; comprobar manualmente:",str(e)[:200])
    resultado={
        "canal":"alerta_binaria","tema_id":control["tema_id"],"video_id":video_id,
        "url":"https://www.youtube.com/watch?v="+video_id,
        "privacidad_verificada":True,"privacidad":"private",
        "miniatura_aplicada":miniatura,"reutilizado":reutilizado,
        "subido_utc":datetime.now(timezone.utc).isoformat()
    }
    RESULTADO.write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Documental subido y PRIVADO verificado:",resultado["url"],flush=True)


def registrar():
    if not RESULTADO.is_file():
        raise RuntimeError("Falta comprobante de subida privada")
    resultado=leer(RESULTADO)
    if (resultado.get("canal")!="alerta_binaria" or
        resultado.get("privacidad_verificada") is not True or
        resultado.get("privacidad")!="private"):
        raise RuntimeError("Prohibido registrar subida sin privacidad confirmada")
    datos=leer(HISTORIAL) if HISTORIAL.is_file() else []
    if not isinstance(datos,list):
        raise RuntimeError("Historial de documentales corrupto")
    existente=[x for x in datos if (x if isinstance(x,str) else x.get("id"))==resultado["tema_id"]]
    if existente:
        if isinstance(existente[0],dict) and existente[0].get("video_id")==resultado["video_id"]:
            print("Registro ya existente, no duplicar")
            return
        raise RuntimeError("Conflicto con un documental anterior")
    datos.append({
        "id":resultado["tema_id"],"video_id":resultado["video_id"],
        "url":resultado["url"],"privacidad":"private",
        "fecha_utc":resultado["subido_utc"]
    })
    HISTORIAL.write_text(json.dumps(datos,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--registrar",action="store_true")
    args=p.parse_args()
    registrar() if args.registrar else subir()


if __name__=="__main__":
    main()
