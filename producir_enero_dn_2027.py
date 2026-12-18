"""Lote privado DN 4–10 enero 2027: 21 Shorts exactos y sin duplicados.

Lanzamiento secuencial con ID de solicitud comprobado por GitHub Actions.
No incluye vídeos largos, contenido AB, publicación, programación ni publicidad.
"""
import argparse
import base64
import json
import os
import subprocess
from pathlib import Path
from despacho_resistente_dn111 import enviar_lote

PLAN=Path(__file__).with_name("plan_shorts_dn_04_10_enero_2027.json")
CATALOGO=Path(__file__).parent/"canales/dato_nebular/temas.json"
CONFIG=Path(__file__).parent/"canales/dato_nebular/config.json"

def cargar():
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    catalogo=json.loads(CATALOGO.read_text(encoding="utf-8"))
    config=json.loads(CONFIG.read_text(encoding="utf-8"))
    if (plan.get("periodo")!="2027-01-04/2027-01-10" or plan.get("zona")!="Europe/Madrid"
        or plan.get("solo_shorts") is not True or plan.get("privacidad")!="private"
        or plan.get("publicacion_automatica") is not False
        or plan.get("programacion_automatica") is not False
        or plan.get("publicidad") is not False or plan.get("afiliacion") is not False
        or config.get("id")!="dato_nebular"):
        raise ValueError("DN-ENERO: manifiesto o privacidad incumplidos")
    slots=plan.get("slots",[])
    if (len(slots)!=21 or not all(s["canal"]=="dato_nebular"
                                   and s["formato"]=="short"
                                   and s["publicacion_automatica"] is False
                                   and s["privacidad"]=="private"
                                   and s["fecha"].startswith("2027-01-")
                                   for s in slots)):
        raise ValueError("DN-ENERO: deben existir exactamente 21 Shorts privados")
    titles=[s["tema"] for s in slots]
    if len(set(titles))!=21 or not all(x in catalogo for x in titles):
        raise ValueError("DN-ENERO: temas ausentes o repetidos")
    return titles

def historial():
    repo=os.environ.get("GH_REPO")
    if repo!="Xavipefo/youtube-automatico":
        raise RuntimeError("DN-ENERO: repo no autorizado")
    ruta=f"repos/{repo}/contents/canales/dato_nebular/historial_temas.json?ref=main"
    result=subprocess.run(["gh","api",ruta],capture_output=True,text=True,check=True)
    data=json.loads(base64.b64decode(json.loads(result.stdout)["content"]))
    if not isinstance(data,list):
        raise RuntimeError("DN-ENERO: historial remoto inválido")
    return set(x if isinstance(x,str) else x.get("id") for x in data)

def lanzar(inicio,cantidad):
    titles=cargar()
    if inicio not in (0,7,14) or cantidad!=7:
        raise ValueError("DN-ENERO: solo lotes fijos y verificables de 7")
    segmento=titles[inicio:inicio+cantidad]
    confirmados=historial()
    pendientes=[x for x in segmento if x not in confirmados]
    print("DN-ENERO:",inicio,cantidad,"ya registrados:",len(segmento)-len(pendientes),
          "pendientes:",json.dumps(pendientes,ensure_ascii=False),flush=True)
    if pendientes:
        try:
            enviar_lote({"canal":"dato_nebular","formato":"short",
                         "workflow":"dato_nebular_publicar.yml",
                         "input_key":"tema_prueba","temas":pendientes})
        except RuntimeError as err:
            if "vídeos no completados; revisar sin repetir automáticamente:" not in str(err):
                raise
            print("::warning::"+str(err),flush=True)
    finales=historial()
    fallos=[x for x in segmento if x not in finales]
    print("DN-ENERO:",cantidad-len(fallos),"/",cantidad,"registrados",flush=True)
    if fallos:
        print("::warning::Pendientes de inspección de logs: "+json.dumps(fallos,ensure_ascii=False),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--validar",action="store_true")
    parser.add_argument("--inicio",type=int,default=0)
    parser.add_argument("--cantidad",type=int,default=7)
    a=parser.parse_args()
    if a.validar:
        print("DN-ENERO: ",len(cargar()),"títulos únicos privados verificados en catálogo",flush=True)
    else:
        lanzar(a.inicio,a.cantidad)
