"""Lote semanal explícito, sin publicación pública."""
import argparse,base64,json,os,subprocess
from pathlib import Path
from despacho_resistente_dn111 import enviar_lote

def historial():
    ruta="canales/alerta_binaria/historial_temas.json"
    r=subprocess.run(["gh","api",f"repos/{os.environ['GH_REPO']}/contents/{ruta}?ref=main"],check=True,capture_output=True,text=True)
    return set(json.loads(base64.b64decode(json.loads(r.stdout)["content"])))
def ejecutar(dia):
    p=json.loads(Path("canales/alerta_binaria/plan_semana_14_20_diciembre_2026.json").read_text())
    temas=[s["tema"] for s in p["slots"] if s["fecha"]==dia]
    if len(temas)!=3 or len(set(temas))!=3 or p["publicacion_automatica"] or p["privacidad"]!="private":
        raise RuntimeError("Plan incorrecto")
    temas=[t for t in temas if t not in historial()]
    if not temas:
        print("Ya registrados; no duplicar",flush=True)
        return
    enviar_lote({"canal":"alerta_binaria","formato":"short","workflow":"alerta_binaria_publicar.yml","input_key":"tema_prueba","temas":temas})
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--dia",required=True)
    ejecutar(p.parse_args().dia)
