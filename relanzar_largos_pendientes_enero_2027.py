"""Activación excepcional autorizada de 3 documentales de enero 2027.

Solicitud directa: ejecutar largos pendientes aunque queden Shorts en revisión.
No altera la barrera editorial histórica de producir_largos_enero_2027.py.
Verifica catálogo, historial remoto y privacidad; despacho correlacionado DN/AB-111.
"""
import argparse
import base64
import json
import os
import subprocess
from pathlib import Path
from despacho_resistente_dn111 import enviar_lote

BASE=Path(__file__).resolve().parent
TEMAS={
    "dato_nebular":("enero-2027-estrella-belen","enero-2027-oceanos-hielo"),
    "alerta_binaria":("enero-2027-hogar-inteligente-privacidad",),
}
FLUJOS={
    "dato_nebular":"dato_nebular_documentales.yml",
    "alerta_binaria":"alerta_binaria_largos.yml",
}

def leer(ruta):
    return json.loads((BASE/ruta).read_text(encoding="utf-8"))

def validar_local(canal,indice):
    if canal not in TEMAS or not isinstance(indice,int) or indice<0 or indice>=len(TEMAS[canal]):
        raise ValueError("LARGOS-RELANZAR: documental no autorizado")
    ident=TEMAS[canal][indice]
    temas=leer(f"canales/{canal}/temas_largos.json")
    historial=leer(f"canales/{canal}/historial_largos.json")
    if not isinstance(temas,list) or not isinstance(historial,list):
        raise ValueError("LARGOS-RELANZAR: catálogo o historial no válido")
    coincidentes=[x for x in temas if x.get("id")==ident]
    if len(coincidentes)!=1 or len([x.get("id") for x in temas])!=len(set(x.get("id") for x in temas)):
        raise RuntimeError("LARGOS-RELANZAR: tema ausente o ID repetido")
    t=coincidentes[0]
    usados={x if isinstance(x,str) else x.get("id") for x in historial}
    if ident in usados:
        print("LARGOS-RELANZAR: ya completado en catálogo local; omitir",ident,flush=True)
        return None
    if canal=="dato_nebular":
        if (len(t.get("capitulos",[]))!=7 or
            len(t.get("busquedas_capitulos",[]))!=7 or
            len(t.get("busquedas_visuales",[]))<4 or
            len(t.get("enfoque",""))<70):
            raise RuntimeError("LARGOS-RELANZAR: estructura DN incompleta")
        if not all(isinstance(s,str) and len(s)>10 for s in t["capitulos"]):
            raise RuntimeError("LARGOS-RELANZAR: capítulos DN incorrectos")
    else:
        from generar_documental_alerta import validar_tema
        validar_tema(t)
        config=leer("canales/alerta_binaria/config.json")
        if config.get("publicacion_habilitada") is not False:
            raise RuntimeError("LARGOS-RELANZAR: AB permite publicación automática")
    print("LARGOS-RELANZAR: catálogo válido; sólo largo privado",canal,ident,flush=True)
    return ident

def remoto(canal):
    repo=os.environ.get("GH_REPO")
    if repo!="Xavipefo/youtube-automatico":
        raise RuntimeError("LARGOS-RELANZAR: repositorio no autorizado")
    uri=f"repos/{repo}/contents/canales/{canal}/historial_largos.json?ref=main"
    result=subprocess.run(["gh","api",uri],capture_output=True,text=True,check=True)
    data=json.loads(base64.b64decode(json.loads(result.stdout)["content"]))
    if not isinstance(data,list):
        raise RuntimeError("LARGOS-RELANZAR: historial remoto no es una lista")
    return {x if isinstance(x,str) else x.get("id") for x in data}

def lanzar(canal,indice):
    ident=validar_local(canal,indice)
    if ident is None:
        return
    if ident in remoto(canal):
        print("LARGOS-RELANZAR: ya completado remotamente; no duplicar",ident,flush=True)
        return
    enviar_lote({"canal":canal,"formato":"largo","workflow":FLUJOS[canal],
                 "input_key":"tema_id","temas":[ident]})
    if ident not in remoto(canal):
        raise RuntimeError("LARGOS-RELANZAR: run finalizado sin comprobante de subida privada: "+ident)
    print("LARGOS-RELANZAR: subida registrada",canal,ident,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--canal",choices=tuple(TEMAS),required=True)
    p.add_argument("--indice",type=int,default=0)
    p.add_argument("--validar",action="store_true")
    args=p.parse_args()
    ident=validar_local(args.canal,args.indice)
    if not args.validar and ident:
        lanzar(args.canal,args.indice)
