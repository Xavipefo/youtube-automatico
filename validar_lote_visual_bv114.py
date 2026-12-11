"""BV-114: medir cobertura real de temas nuevos sin narrar ni subir.

El informe separa cobertura de revisión semántica y diversidad. Nunca consume
la cola ni selecciona en silencio un tema distinto al solicitado.
"""
import argparse,json,os,time
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
from banco_visual_bv113 import diversidad

def temas_pendientes(canal,n):
    from cola_editorial import pendientes
    from generar_guion_local import configuracion,leer_lista,RUTA_TEMAS_REVISADOS_ALERTA
    t,h,_=configuracion(canal)
    catalogo=leer_lista(t)
    if canal=="alerta_binaria":
        catalogo=list(dict.fromkeys(leer_lista(RUTA_TEMAS_REVISADOS_ALERTA)+catalogo))
    return pendientes(canal,"short",catalogo,leer_lista(h))[:n]

def preparar(canal,tema):
    if canal=="dato_nebular":
        import preparacion_visual_dn45 as p
        p.preparar(tema,1)
        fotos=p.cargar(tema)
        return [{"imagen":f["imagen"],**f["atribucion"],"consulta":f["consulta"]} for f in fotos]
    import preflight_visual_ab80 as p
    p.preparar(tema)
    return p.cargar(tema)[0]

def muestra(fotos,destino):
    hoja=Image.new("RGB",(300*min(3,len(fotos)),350*((len(fotos)+2)//3)),"#122137")
    d=ImageDraw.Draw(hoja)
    for i,f in enumerate(fotos):
        x,y=(i%3)*300,(i//3)*350
        im=ImageOps.contain(f["imagen"],(294,305))
        hoja.paste(im,(x+(300-im.width)//2,y+(305-im.height)//2))
        d.text((x+5,y+310),str(i+1)+" "+f.get("titulo","")[:33],fill="white")
    hoja.save(destino,"JPEG",quality=86)

def validar(canal,temas,carpeta,preparador=preparar,pausa=time.sleep):
    carpeta=Path(carpeta)
    carpeta.mkdir(parents=True,exist_ok=True)
    registros=[]
    inicio_lote=time.monotonic()
    if not temas:raise ValueError("Lote vacío")
    scorer=None
    if os.getenv("BV115_VISION")=="1":
        from auditoria_semantica_bv115 import Siglip
        scorer=Siglip()
    # No exportar el tema a pasos posteriores del workflow de diagnóstico.
    entorno={k:os.environ.pop(k) for k in ("GITHUB_ENV","GITHUB_OUTPUT") if k in os.environ}
    try:
        for i,tema in enumerate(temas):
            inicio_tema=time.monotonic()
            try:
                fotos=preparador(canal,tema)
                if len(fotos)<(3 if canal=="dato_nebular" else 4):raise RuntimeError("Banco incompleto")
                div=diversidad([f["imagen"] for f in fotos])
                if os.getenv("BV120_EXIGIR_DISTINTAS")=="1" and any(p["exacta"] for p in div["pares_similares"]):
                    raise RuntimeError("BV-120: banco contiene imágenes de píxeles idénticos")
                muestra(fotos,carpeta/f"tema_{i+1:02}.jpg")
                semantica=None
                if scorer is not None:
                    from auditoria_semantica_bv115 import revisar_fotos
                    try:
                        semantica=revisar_fotos(fotos,scorer)
                    except (RuntimeError,ValueError,OSError) as exc:
                        semantica={"estado":"error_modelo","motivo":str(exc)[:300]}
                registros.append({"tema":tema,"estado":"cobertura_aprobada","semantica_experimental":semantica,
                    "recursos":[{k:f[k] for k in ("titulo","autor","fuente","licencia","origen","proveedor","consulta") if k in f} for f in fotos],
                    "diversidad":div,"fuentes_distintas":len({f.get("fuente") for f in fotos}),
                    "pixeles_distintos":len({r["sha_pixels"] for r in div["imagenes"]}),"revision_humana_pendiente":True})
            except (RuntimeError,ValueError,OSError,TimeoutError,KeyError,TypeError) as e:
                registros.append({"tema":tema,"estado":"sin_cobertura","motivo":str(e)[:400]})
            finally:
                if len(registros)==i+1:
                    registros[-1]["segundos_tema"]=round(time.monotonic()-inicio_tema,3)
                informe={"canal":canal,"segundos_totales":round(time.monotonic()-inicio_lote,3),"total_solicitado":len(temas),"evaluados":len(registros),
                    "aptos":sum(r["estado"]=="cobertura_aprobada" for r in registros),
                    "publicacion_automatica":False,"temas":registros,
                    "vision_cache":scorer.cache.estadisticas() if scorer is not None and hasattr(scorer,"cache") else None}
                (carpeta/"informe.json").write_text(json.dumps(informe,ensure_ascii=False,indent=2),encoding="utf-8")
            if i+1<len(temas):
                # Esperar el Retry-After del mismo proveedor en lugar de marcar
                # automáticamente todos los siguientes temas como sin cobertura.
                from commons_restricciones_dn42 import estado
                pausa(max(3,estado()["segundos_restantes"]+1))
    finally:
        os.environ.update(entorno)
    return informe

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--canal",choices=("dato_nebular","alerta_binaria"),required=True)
    p.add_argument("--cantidad",type=int,default=3)
    p.add_argument("--salida",required=True)
    a=p.parse_args()
    if not 1<=a.cantidad<=30:p.error("Cantidad fuera de 1–30")
    temas=temas_pendientes(a.canal,a.cantidad)
    if not temas:raise RuntimeError("No hay temas nuevos")
    r=validar(a.canal,temas,a.salida)
    from criterios_visual_bv121 import medir_cobertura
    metricas=medir_cobertura(r,a.cantidad)
    (Path(a.salida)/"metricas.json").write_text(json.dumps(metricas,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Cobertura {r['aptos']}/{len(temas)}; solicitados {a.cantidad}",flush=True)
    if r["aptos"]!=a.cantidad:raise SystemExit(1)

if __name__=="__main__":main()
