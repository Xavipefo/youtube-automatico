"""AB-80: reserva visual antes del modelo; mismos archivos al montar."""
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone, timedelta
from PIL import Image

CACHE=Path("videos/preflight_ab80")
MANIFEST=CACHE/"manifest.json"

def candidatos(solicitado=""):
    from generar_guion_local import configuracion, leer_lista, RUTA_TEMAS_REVISADOS_ALERTA
    from cola_editorial import pendientes
    temas,hist,_=configuracion("alerta_binaria")
    usados=leer_lista(hist)
    catalogo=list(dict.fromkeys(leer_lista(RUTA_TEMAS_REVISADOS_ALERTA)+leer_lista(temas)))
    if solicitado:
        if solicitado not in catalogo or solicitado in usados:
            raise ValueError("AB-80: tema inexistente o ya subido")
        return [solicitado]
    return pendientes("alerta_binaria","short",catalogo,usados)[:5]

def guardar(tema,fotos,avisos):
    CACHE.mkdir(parents=True,exist_ok=True)
    registros=[]
    for i,f in enumerate(fotos):
        ruta=CACHE/f"ab80_{i:02}.png"
        f["imagen"].save(ruta,"PNG")
        registros.append({**{k:v for k,v in f.items() if k!="imagen"},
            "archivo_preflight":ruta.name,"sha256":hashlib.sha256(ruta.read_bytes()).hexdigest()})
    MANIFEST.write_text(json.dumps({"tema":tema,"fotos":registros,"avisos":avisos,"verificado_utc":datetime.now(timezone.utc).isoformat()},ensure_ascii=False),encoding="utf-8")

def cargar(tema):
    from categorias_commons_alerta_ab43 import titulo_pertinente
    from imagenes_tematicas_alerta_ab42 import tema_categoria, MIN_FOTOS, MAX_FOTOS
    from comprobar_calidad_alerta import licencia_tipo, url_origen_correcta
    data=json.loads(MANIFEST.read_text(encoding="utf-8"))
    fecha=datetime.fromisoformat(data["verificado_utc"])
    if not timedelta(0)<=datetime.now(timezone.utc)-fecha<=timedelta(days=7):
        raise RuntimeError("AB-80: banco caducado")
    if data["tema"]!=tema or not MIN_FOTOS<=len(data["fotos"])<=MAX_FOTOS:
        raise RuntimeError("AB-80: manifiesto incorrecto o tema distinto")
    fotos=[]
    fuentes=set()
    for f in data["fotos"]:
        ruta=CACHE/f["archivo_preflight"]
        if not ruta.resolve().is_relative_to(CACHE.resolve()) or hashlib.sha256(ruta.read_bytes()).hexdigest()!=f["sha256"]:
            raise RuntimeError("AB-80: imagen modificada")
        proveedor=f["proveedor"]
        licencia=licencia_tipo(f["licencia"])
        if (proveedor not in ("pexels","commons") or not url_origen_correcta(f["fuente"],proveedor)
                or f["fuente"] in fuentes or not f.get("autor")
                or not titulo_pertinente(tema_categoria(tema),f["titulo"])
                or (proveedor=="commons" and licencia not in ("atribucion","dominio_publico"))
                or (proveedor=="pexels" and licencia!="pexels")
                or (licencia=="atribucion" and not f.get("licencia_url","").startswith("https://"))):
            raise RuntimeError("AB-80: metadatos rechazados")
        with Image.open(ruta) as im:
            if min(im.size)<380:
                raise RuntimeError("AB-80: imagen insuficiente")
            foto=im.convert("RGB")
        fuentes.add(f["fuente"])
        fotos.append({**{k:v for k,v in f.items() if k not in ("archivo_preflight","sha256")},"imagen":foto})
    return fotos,data.get("avisos",[])

def preparar(solicitado=""):
    from imagenes_tematicas_alerta_ab42 import seleccionar
    intentos=[]
    for tema in candidatos(solicitado):
        try:
            from banco_visual_bv113 import restaurar_seguro, guardar_seguro
            fotos=None
            if restaurar_seguro("alerta_binaria",tema,CACHE):
                try:
                    fotos,avisos=cargar(tema)
                    if os.getenv("BV120_EXIGIR_DISTINTAS")=="1":
                        from reutilizar_visual_bv120 import distintas
                        if len(distintas(fotos))<len(fotos):raise RuntimeError("BV-120: renovar banco con duplicados")
                    print("BV-113: banco AB reutilizado",flush=True)
                except (RuntimeError,ValueError,OSError,KeyError,TypeError):
                    fotos=None
            if fotos is None:
                fotos,avisos=seleccionar(tema)
                if os.getenv("BV120_EXIGIR_DISTINTAS")=="1":
                    from reutilizar_visual_bv120 import exigir_distintas
                    exigir_distintas(fotos,4)
                guardar(tema,fotos,avisos)
            cargar(tema)
            guardar_seguro("alerta_binaria",tema,CACHE)
        except (ValueError,RuntimeError,OSError) as exc:
            intentos.append({"tema":tema,"motivo":str(exc)[:300]})
            print("AB-80: reservado",tema,str(exc)[:150],flush=True)
            continue
        if os.getenv("GITHUB_ENV"):
            with open(os.environ["GITHUB_ENV"],"a",encoding="utf-8") as f:
                f.write("AB_PREFLIGHT_TEMA="+tema+"\n")
        print("AB-80: cobertura validada",tema,len(fotos),flush=True)
        return tema
    raise RuntimeError("AB-80: ningún candidato apto; no se consume cola ni genera voz. "+str(intentos))

if __name__=="__main__":
    preparar(os.getenv("AB_TEMA_PRUEBA","").strip())
