"""Recupera cuatro Shorts AB que fallaron en AB-35, solo tras test editorial."""
import json
import os
import subprocess
import base64
from pathlib import Path
from despacho_resistente_dn111 import enviar_lote

TITULOS=(
 "Cinco ajustes de seguridad para tu nuevo móvil de Reyes",
 "Qué debes borrar antes de devolver un dispositivo electrónico",
 "Cómo detectar extensiones de navegador que recopilan demasiados datos",
 "Cómo comprobar los permisos de una aplicación de teclado",
)

def historial():
    repo=os.environ.get("GH_REPO")
    if repo!="Xavipefo/youtube-automatico":
        raise RuntimeError("AB-RECUPERAR: repo no autorizado")
    r=subprocess.run(["gh","api",f"repos/{repo}/contents/canales/alerta_binaria/historial_temas.json?ref=main"],
        check=True,capture_output=True,text=True)
    data=json.loads(base64.b64decode(json.loads(r.stdout)["content"]))
    if not isinstance(data,list):
        raise RuntimeError("AB-RECUPERAR: historial inválido")
    return set(x if isinstance(x,str) else x.get("id") for x in data)

def lanzar():
    plan=json.loads(Path("planes/manifest_short_2027_01_04_10.json").read_text(encoding="utf-8"))
    catalogo=json.loads(Path("canales/alerta_binaria/temas.json").read_text(encoding="utf-8"))
    titles={s["tema"] for s in plan["slots"] if s["canal"]=="alerta_binaria"
             and s["estado"]=="pendiente_preflight"}
    if (len(TITULOS)!=len(set(TITULOS)) or
        any(x not in titles or x not in catalogo for x in TITULOS) or
        plan["privacidad"]!="private" or plan["publicacion_automatica"] is not False
        or plan["publicidad"] is not False or plan["afiliacion"] is not False):
        raise RuntimeError("AB-RECUPERAR: título o privacidad no autorizados")
    faltan=[x for x in TITULOS if x not in historial()]
    print("AB-RECUPERAR: faltan tras contrastar historial",len(faltan),flush=True)
    if faltan:
        try:
            enviar_lote({"canal":"alerta_binaria","formato":"short","workflow":"alerta_binaria_publicar.yml",
                        "input_key":"tema_prueba","temas":faltan})
        except RuntimeError as err:
            if "vídeos no completados; revisar sin repetir automáticamente:" not in str(err):
                raise
            print("::warning::"+str(err),flush=True)
    print("AB-RECUPERAR: confirmados",sum(t in historial() for t in TITULOS),"/",len(TITULOS),flush=True)

if __name__=="__main__":
    lanzar()
