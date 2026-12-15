"""Ejecuta los slots explícitos del plan, sin publicar ni duplicar subidas.
Un fallo definitivo de producción permite preparar los demás Shorts; el
control final impide iniciar largos hasta registrar los 42 Shorts del lote de fin de año.
Una solicitud ambigua siempre detiene el flujo.
"""
import argparse
import base64
import json
import os
import subprocess
from pathlib import Path
from despacho_resistente_dn111 import enviar_lote

PLAN = Path(__file__).with_name("plan_finano_28_03_2026.json")
FLUJOS = {
    ("alerta_binaria","short"): ("alerta_binaria_publicar.yml","tema_prueba"),
    ("dato_nebular","short"): ("dato_nebular_publicar.yml","tema_prueba"),
    ("alerta_binaria","largo"): ("alerta_binaria_largos.yml","tema_id"),
    ("dato_nebular","largo"): ("dato_nebular_documentales.yml","tema_id"),
}

def slots(canal=None, formato=None):
    data = json.loads(PLAN.read_text(encoding="utf-8"))
    if data["publicacion_automatica"] is not False:
        raise ValueError("Solo se permite contenido privado")
    return [x for x in data["slots"] if (canal is None or x["canal"]==canal) and (formato is None or x["formato"]==formato)]

def clave(s):
    return s["tema"] if s["formato"]=="short" else s["tema_id"]

def historial(canal, formato):
    nombre = "historial_temas.json" if formato=="short" else "historial_largos.json"
    ruta = f'repos/{os.environ["GH_REPO"]}/contents/canales/{canal}/{nombre}?ref=main'
    r = subprocess.run(["gh","api",ruta],check=True,text=True,capture_output=True)
    data = json.loads(base64.b64decode(json.loads(r.stdout)["content"]))
    if not isinstance(data,list):
        raise ValueError("Historial inválido; no iniciar")
    return {x if isinstance(x,str) else x.get("id") for x in data}

def comprobar(formato):
    faltan = []
    for canal in ("alerta_binaria","dato_nebular"):
        hist = historial(canal,formato)
        faltan.extend(x for x in slots(canal,formato) if clave(x) not in hist)
    if faltan:
        raise RuntimeError("Pendientes sin registro confirmado: "+json.dumps(faltan,ensure_ascii=False))
    print("Todos los slots registrados:",formato,len(slots(formato=formato)),flush=True)

def producir(canal,formato,inicio,cantidad):
    if formato=="largo":
        comprobar("short")
    previstos = slots(canal,formato)[inicio:inicio+cantidad]
    if len(previstos)!=cantidad:
        raise ValueError("Segmento no coincide con el plan")
    hist = historial(canal,formato)
    pendientes = [clave(s) for s in previstos if clave(s) not in hist]
    print("Pendientes de este segmento:",pendientes,flush=True)
    if pendientes:
        flujo,entrada = FLUJOS[(canal,formato)]
        try:
            enviar_lote({"canal":canal,"formato":formato,"workflow":flujo,"input_key":entrada,"temas":pendientes})
        except RuntimeError as exc:
            # Solo el error explícito de resultados definitivos es recuperable.
            # No ocultar estados inciertos, errores de API ni de subida.
            if formato!="short" or "vídeos no completados; revisar sin repetir automáticamente:" not in str(exc):
                raise
            print("::warning::"+str(exc),flush=True)
    hist=historial(canal,formato)
    faltan=[clave(s) for s in previstos if clave(s) not in hist]
    print("Registrados:",cantidad-len(faltan),"/",cantidad,"Pendientes:",faltan,flush=True)
    if faltan and formato=="largo":
        raise RuntimeError("Documental sin registro confirmado")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--canal",choices=("alerta_binaria","dato_nebular"))
    p.add_argument("--formato",choices=("short","largo"),required=True)
    p.add_argument("--inicio",type=int,default=0)
    p.add_argument("--cantidad",type=int,default=1)
    p.add_argument("--comprobar",action="store_true")
    a=p.parse_args()
    if a.comprobar:
        comprobar(a.formato)
    else:
        if not a.canal or a.inicio<0 or a.cantidad<1:
            p.error("Segmento inválido")
        producir(a.canal,a.formato,a.inicio,a.cantidad)
