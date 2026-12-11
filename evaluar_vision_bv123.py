"""BV-123: evaluación supervisada de SigLIP con separación por imagen.

Umbral elegido SOLO en calibración. Evaluación en conjunto independiente.
La etiqueta humana expresa pertinencia, nunca permiso ni verdad científica.
No inicia workflows, descargas de imágenes, render ni subidas.
"""
import argparse,hashlib,json,math
from pathlib import Path
from PIL import Image,ImageOps
from auditoria_semantica_bv115 import Siglip,revisar

def metricas(pares,umbral):
    if not pares or not math.isfinite(umbral):
        raise ValueError("Muestra vacía o umbral inválido")
    tp=fp=tn=fn=0
    for margen,esperado in pares:
        pred=margen>=umbral
        tp+=int(pred and esperado)
        fp+=int(pred and not esperado)
        tn+=int(not pred and not esperado)
        fn+=int(not pred and esperado)
    def ratio(a,b):return round(a/b,4) if b else None
    sensibilidad=ratio(tp,tp+fn)
    especificidad=ratio(tn,tn+fp)
    return {"tp":tp,"fp":fp,"tn":tn,"fn":fn,"precision":ratio(tp,tp+fp),
            "sensibilidad":sensibilidad,"especificidad":especificidad,
            "exactitud":ratio(tp+tn,len(pares)),
            "exactitud_equilibrada":round((sensibilidad+especificidad)/2,4) if sensibilidad is not None and especificidad is not None else None}

def elegir_umbral(pares):
    if {x[1] for x in pares}!={True,False}:
        raise ValueError("Calibración necesita ejemplos positivos y negativos")
    valores=sorted({x[0] for x in pares})
    candidatos=[valores[0]-1,*[(a+b)/2 for a,b in zip(valores,valores[1:])],valores[-1]+1]
    # En empate, menos falsos positivos; nunca usar la muestra de evaluación.
    return max(candidatos,key=lambda u:(metricas(pares,u)["exactitud_equilibrada"],-metricas(pares,u)["fp"],u))

def cargar_muestra(manifiesto):
    manifiesto=Path(manifiesto).resolve()
    data=json.loads(manifiesto.read_text(encoding="utf-8"))
    casos=data.get("casos",[])
    if not isinstance(casos,list) or not casos:raise ValueError("No hay casos etiquetados")
    grupos={"calibracion":[],"evaluacion":[]}
    vistos={}
    firmas=[]
    from banco_visual_bv113 import huella
    for c in casos:
        grupo=c["grupo"]
        if grupo not in grupos or c["canal"] not in ("dato_nebular","alerta_binaria","pixel_feroz"):
            raise ValueError("Grupo o canal desconocido")
        if type(c.get("pertinente")) is not bool or not c.get("revisor") or not c.get("tema") or not c.get("fuente"):
            raise ValueError("Falta revisión humana o procedencia")
        positivas=c["positivas"];negativas=c["negativas"]
        if not isinstance(positivas,list) or not isinstance(negativas,list) or not positivas or not negativas:
            raise ValueError("Faltan etiquetas de contraste")
        ruta=(manifiesto.parent/c["archivo"]).resolve()
        if not ruta.is_relative_to(manifiesto.parent) or ruta.stat().st_size>24*1024*1024:
            raise ValueError("Archivo local no admitido")
        with Image.open(ruta) as im:
            if min(im.size)<280 or im.width*im.height>20_000_000:raise ValueError("Imagen de tamaño no admitido")
            foto=ImageOps.exif_transpose(im).convert("RGB")
            h=hashlib.sha256(str(foto.size).encode()+foto.tobytes()).hexdigest()
            firma=int(huella(foto),16)
        if h in vistos:raise ValueError("Imagen duplicada en la muestra; evitar fuga y sobreponderación")
        if any(g!=grupo and (firma^f).bit_count()<=5 for g,f in firmas):
            raise ValueError("Posible imagen casi idéntica entre calibración y evaluación; revisar la muestra")
        firmas.append((grupo,firma))
        vistos[h]=grupo
        grupos[grupo].append((c,ruta,h))
    for g,casos in grupos.items():
        if {c["pertinente"] for c,_,_ in casos}!={True,False}:
            raise ValueError("Faltan positivos o negativos en "+g)
    return grupos

def evaluar(manifiesto,scorer):
    grupos=cargar_muestra(manifiesto)
    resultados={}
    for grupo,casos in grupos.items():
        rs=[]
        for c,ruta,h in casos:
            with Image.open(ruta) as im:
                r=revisar(ImageOps.exif_transpose(im).convert("RGB"),c["positivas"],scorer,c["negativas"])
            rs.append({"canal":c["canal"],"tema":c["tema"],"sha_pixels":h,"pertinente":c["pertinente"],"margen":r["margen"]})
        resultados[grupo]=rs
    cal=[(x["margen"],x["pertinente"]) for x in resultados["calibracion"]]
    eva=resultados["evaluacion"]
    u=elegir_umbral(cal)
    por={}
    for canal in ("dato_nebular","alerta_binaria","pixel_feroz"):
        subset=[(x["margen"],x["pertinente"]) for x in eva if x["canal"]==canal]
        por[canal]={"n":len(subset),"metricas":metricas(subset,u) if subset else None}
    # Mínimo exploratorio, no una certificación estadística.
    suficiente=all(x["n"]>=30 and x["metricas"]["sensibilidad"] is not None and x["metricas"]["especificidad"] is not None for x in por.values())
    return {"umbral_calibrado":u,"n_calibracion":len(cal),"n_evaluacion":len(eva),
        "metricas_calibracion":metricas(cal,u),
        "metricas_evaluacion":metricas([(x["margen"],x["pertinente"]) for x in eva],u),
        "por_canal":por,"muestra_minima_exploratoria":suficiente,
        "activacion_automatica":False,"certifica_licencia":False,
        "resultados":resultados}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifiesto",required=True,type=Path)
    p.add_argument("--salida",required=True,type=Path)
    a=p.parse_args()
    # Validar primero para no descargar modelo si faltan casos.
    cargar_muestra(a.manifiesto)
    r=evaluar(a.manifiesto,Siglip())
    a.salida.parent.mkdir(parents=True,exist_ok=True)
    a.salida.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
