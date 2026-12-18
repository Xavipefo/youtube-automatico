"""Recupera dos Shorts AB con fotos Commons/Pexels aprobadas en AB-80."""
import base64
import json
import os
import subprocess
from pathlib import Path
from despacho_resistente_dn111 import enviar_lote

TITULOS=(
    "Cómo configurar una consola infantil de forma segura",
    "Por qué debes separar los dispositivos IoT de tu red principal",
)

def historial():
    repo=os.environ.get("GH_REPO")
    if repo!="Xavipefo/youtube-automatico":raise RuntimeError("AB-FOTOS: repo ajeno")
    rr=subprocess.run(["gh","api",f"repos/{repo}/contents/canales/alerta_binaria/historial_temas.json?ref=main"],
        check=True,capture_output=True,text=True)
    data=json.loads(base64.b64decode(json.loads(rr.stdout)["content"]))
    if not isinstance(data,list):raise RuntimeError("AB-FOTOS: historial inválido")
    return set(x if isinstance(x,str) else x.get("id") for x in data)

def lanzar():
    plan=json.loads(Path("planes/manifest_short_2027_01_04_10.json").read_text(encoding="utf-8"))
    catalogo=json.loads(Path("canales/alerta_binaria/temas.json").read_text(encoding="utf-8"))
    aprobados={x["tema"] for x in plan["slots"] if x["canal"]=="alerta_binaria" and x["estado"]=="pendiente_preflight"}
    if (len(TITULOS)!=2 or not all(t in aprobados and t in catalogo for t in TITULOS)
        or plan["privacidad"]!="private" or plan["publicacion_automatica"] is not False
        or plan["publicidad"] is not False or plan["afiliacion"] is not False):
        raise RuntimeError("AB-FOTOS: plan no autorizado")
    pending=[t for t in TITULOS if t not in historial()]
    if pending:
        try:
            enviar_lote({"canal":"alerta_binaria","formato":"short","workflow":"alerta_binaria_publicar.yml",
                        "input_key":"tema_prueba","temas":pending})
        except RuntimeError as err:
            if "vídeos no completados; revisar sin repetir automáticamente:" not in str(err):raise
            print("::warning::"+str(err),flush=True)
    print("AB-FOTOS: completados",len(set(TITULOS)&historial()),"/2",flush=True)

if __name__=="__main__":
    lanzar()
