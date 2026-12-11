"""BV-116: índice duradero de recursos visuales previamente validados.

Persiste solo fichas y huellas en Git. No guarda imágenes pesadas, URLs de
descarga firmadas ni claves. La fecha indica la última verificación conocida:
una ficha no concede permiso permanente de reutilización.
"""
import argparse,json,os
from pathlib import Path
from banco_visual_bv113 import RAIZ,CANALES,_leer,clave
from datetime import datetime,timezone

MAX_RECURSOS=2500
CAMPOS=("titulo","autor","fuente","licencia","licencia_url","origen","proveedor")

def extraer(raiz=RAIZ):
    registros=[]
    for canal in CANALES:
        d=Path(raiz)/canal
        if not d.exists():continue
        for p in sorted(d.iterdir()):
            if not p.is_dir() or p.is_symlink() or len(p.name)!=64:continue
            try:
                meta=json.loads((p/"manifest.json").read_text(encoding="utf-8"))
                tema=meta["tema"]
                if clave(tema)!=p.name:continue
                meta,_=_leer(p,tema)
                div=json.loads((p/"diversidad.json").read_text(encoding="utf-8"))
                if div["tema"]!=tema or div["canal"]!=canal:continue
                for i,f in enumerate(meta["fotos"]):
                    atrib=f.get("atribucion",f)
                    ficha={k:atrib[k] for k in CAMPOS if k in atrib}
                    if not all(ficha.get(k) for k in ("titulo","autor","fuente","licencia")):continue
                    huellas=div["diversidad"]["imagenes"][i]
                    registros.append({**ficha,"canal":canal,"temas":[tema],
                        "verificado_utc":meta["verificado_utc"],"sha_archivo":f["sha256"],
                        "dhash":huellas["dhash"],"sha_pixels":huellas["sha_pixels"],
                        "ancho":huellas["ancho"],"alto":huellas["alto"]})
            except (OSError,ValueError,TypeError,KeyError,IndexError):
                continue
    return registros

def fusionar(previos,nuevos):
    por={}
    for f in [*previos,*nuevos]:
        ident=(f["canal"],f["fuente"])
        viejo=por.get(ident)
        if viejo:
            temas=sorted(set(viejo.get("temas",[]))|set(f.get("temas",[])))[:100]
            actual=f if f["verificado_utc"]>=viejo["verificado_utc"] else viejo
            por[ident]={**actual,"temas":temas}
        else:por[ident]=f
    ordenados=sorted(por.values(),key=lambda x:(x["verificado_utc"],x["canal"],x["fuente"]),reverse=True)
    return ordenados[:MAX_RECURSOS]

def guardar(salida,raiz=RAIZ):
    salida=Path(salida)
    viejos=[]
    if salida.exists():
        anterior=json.loads(salida.read_text(encoding="utf-8"))
        if anterior.get("version")!="BV-116" or not isinstance(anterior.get("recursos"),list):
            raise ValueError("Índice previo inválido; no sobrescribir")
        viejos=anterior["recursos"]
    nuevos=extraer(raiz)
    registros=fusionar(viejos,nuevos)
    salida.parent.mkdir(parents=True,exist_ok=True)
    data={"version":"BV-116","nota":"Metadatos históricos. Revalidar antes de reutilizar. No registra subidas ni certifica imágenes por píxeles.",
          "recursos":registros}
    tmp=salida.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    os.replace(tmp,salida)
    print("BV-116: fichas anteriores",len(viejos),"recuperadas",len(nuevos),"totales",len(registros),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--salida",default="banco_visual/catalogo.json")
    a=p.parse_args()
    guardar(a.salida)
