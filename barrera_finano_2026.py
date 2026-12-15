"""Barrera de producción de los 65 Shorts de fin de año, entre repos públicos.
Sólo lecturas de historiales y planes; no dispatch, no secretos externos.
"""
import argparse,json,time,urllib.request,urllib.error
from collections import Counter
ABDN="Xavipefo/youtube-automatico"
PF="Xavipefo/codigo-gamer-automatico"
PERIODO=("2026-12-28","2027-01-03")

def leer(repo,path):
    url=f"https://raw.githubusercontent.com/{repo}/refs/heads/main/{path}?v={time.time_ns()}"
    req=urllib.request.Request(url,headers={"Cache-Control":"no-cache","User-Agent":"FinAnoEditorial/2026"})
    with urllib.request.urlopen(req,timeout=25) as r:
        data=r.read(8_000_001)
    if len(data)>8_000_000:raise ValueError("JSON demasiado grande")
    return json.loads(data)

def pendientes(lector=leer,solo=None):
    faltan=[]
    p=lector(ABDN,"plan_finano_28_03_2026.json")
    q=lector(PF,"colas/plan_semana_28_03_2026.json")
    if p["publicacion_automatica"] is not False or q["publicacion_automatica"] is not False:
        raise ValueError("Plan no privado")
    a=[s for s in p["slots"] if s["formato"]=="short"]
    b=[s for s in q["slots"] if s["formato"]=="short"]
    if Counter(s["canal"] for s in a)!={"alerta_binaria":21,"dato_nebular":21} or len(b)!=23:
        raise ValueError("Barrera requiere 65 Shorts exactos")
    if len({(s["canal"],s["tema"]) for s in a})!=42 or len({s["tema_id"] for s in b})!=23:
        raise ValueError("Plan duplicado")
    if not all(PERIODO[0]<=s["fecha"]<=PERIODO[1] for s in a+b):
        raise ValueError("Fecha fuera de semana")
    for canal in ("alerta_binaria","dato_nebular"):
        if solo and solo!=canal:continue
        h=lector(ABDN,f"canales/{canal}/historial_temas.json")
        if not isinstance(h,list):raise ValueError("Historial inválido")
        faltan.extend(canal+": "+s["tema"] for s in a if s["canal"]==canal and s["tema"] not in h)
    if not solo or solo=="pixel_feroz":
        h=lector(PF,"historial_publicados.json")
        if not isinstance(h,list):raise ValueError("Historial PF inválido")
        usados={x["tema_id"] for x in h if x.get("formato")=="short" and x.get("estado") in ("subido","publicado")}
        faltan.extend("pixel_feroz: "+s["tema_id"] for s in b if s["tema_id"] not in usados)
    return faltan

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--esperar",type=int,default=0,help="minutos máximos de espera")
    parser.add_argument("--solo",choices=("alerta_binaria","dato_nebular","pixel_feroz"))
    a=parser.parse_args()
    limite=time.monotonic()+max(0,a.esperar)*60
    while True:
        try:
            faltan=pendientes(solo=a.solo)
            if not faltan:
                print("Barrera superada: todos los Shorts previstos están registrados",flush=True)
                return
            print("Faltan",len(faltan),json.dumps(faltan,ensure_ascii=False),flush=True)
        except (OSError,ValueError,KeyError,TypeError) as e:
            print("Lectura no confirmada; no liberar largos:",type(e).__name__,str(e)[:200],flush=True)
        if time.monotonic()>=limite:
            raise SystemExit("Barrera no superada: ningún largo se inicia. Revisar pendientes sin duplicar subidas.")
        time.sleep(60)

if __name__=="__main__":main()
