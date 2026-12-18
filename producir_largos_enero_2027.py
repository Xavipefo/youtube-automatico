"""Documentales privados aprobados enero 2027, tras 21 Shorts DN.

El flujo DN/AB nunca incluye Píxel Feroz ni activa publicaciones públicas.
El documental de AB exige también 19 Shorts AB no-CES del calendario.
"""
import base64
import json
import os
import subprocess
import argparse
from despacho_resistente_dn111 import enviar_lote
from producir_enero_dn_2027 import cargar as lista_dn

TITULOS={"dato_nebular":("enero-2027-estrella-belen","enero-2027-oceanos-hielo"),
         "alerta_binaria":("enero-2027-hogar-inteligente-privacidad",)}
FLUJOS={"dato_nebular":"dato_nebular_documentales.yml",
        "alerta_binaria":"alerta_binaria_largos.yml"}

def leer_repo(path):
    repo=os.environ.get("GH_REPO","")
    if repo!="Xavipefo/youtube-automatico":
        raise RuntimeError("LARGOS-ENERO: repo no autorizado")
    r=subprocess.run(["gh","api",f"repos/{repo}/contents/{path}?ref=main"],
                     check=True,capture_output=True,text=True)
    data=json.loads(base64.b64decode(json.loads(r.stdout)["content"]))
    if not isinstance(data,list):
        raise RuntimeError("LARGOS-ENERO: historial no válido")
    return data

def verificar_shorts(canal):
    dni=lista_dn()
    dnh=set(x if isinstance(x,str) else x.get("id")
            for x in leer_repo("canales/dato_nebular/historial_temas.json"))
    faltan=[x for x in dni if x not in dnh]
    if faltan:
        raise RuntimeError("LARGOS-ENERO: faltan Shorts DN registrados: "+repr(faltan))
    if canal=="alerta_binaria":
        from pathlib import Path
        plan=json.loads(Path("planes/manifest_short_2027_01_04_10.json").read_text(encoding="utf-8"))
        ab=[x["tema"] for x in plan["slots"] if x["canal"]=="alerta_binaria"
            and x["estado"]=="pendiente_preflight"]
        if len(ab)!=19:
            raise RuntimeError("LARGOS-ENERO: plan de 19 Shorts AB incompleto")
        historicos=set(x if isinstance(x,str) else x.get("id")
                       for x in leer_repo("canales/alerta_binaria/historial_temas.json"))
        faltan=[x for x in ab if x not in historicos]
        if faltan:
            raise RuntimeError("LARGOS-ENERO: faltan Shorts AB registrados: "+repr(faltan))
    print("LARGOS-ENERO: barrera 21 Shorts DN verificados",
          "y 19 Shorts AB verificados" if canal=="alerta_binaria" else "",flush=True)

def lanzar(canal,indice):
    if canal not in TITULOS or indice not in range(len(TITULOS[canal])):
        raise ValueError("LARGOS-ENERO: documental fuera del calendario")
    verificar_shorts(canal)
    ident=TITULOS[canal][indice]
    hist=leer_repo(f"canales/{canal}/historial_largos.json")
    if ident in {x if isinstance(x,str) else x.get("id") for x in hist}:
        print("LARGOS-ENERO: documental ya registrado, no duplicar",ident,flush=True)
        return
    enviar_lote({"canal":canal,"formato":"largo",
                 "workflow":FLUJOS[canal],"input_key":"tema_id",
                 "temas":[ident]})
    hist=leer_repo(f"canales/{canal}/historial_largos.json")
    if ident not in {x if isinstance(x,str) else x.get("id") for x in hist}:
        raise RuntimeError("LARGOS-ENERO: ejecución finalizada sin registro privado: "+ident)
    print("LARGOS-ENERO: completado y registrado",ident,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--canal",choices=tuple(TITULOS),required=True)
    p.add_argument("--indice",type=int,default=0)
    args=p.parse_args()
    lanzar(args.canal,args.indice)
