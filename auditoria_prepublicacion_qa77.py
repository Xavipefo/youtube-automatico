#!/usr/bin/env python3
"""QA-77: barrera editorial y visual ANTES de la subida privada.

No infiere el contenido de píxeles ni certifica verdad científica. Revalida
títulos, atribuciones y coherencia de los informes generados. Si detecta
recursos inequívocamente ajenos, bloquea la subida; informa cuando hace
falta revisión humana. No publica ni modifica los vídeos.
"""
import argparse
import json
import re
from pathlib import Path

RAIZ=Path(__file__).resolve().parent

def leer(path):
    path=Path(path)
    if not path.is_file():
        raise ValueError("Falta informe obligatorio: "+str(path))
    dato=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(dato,dict):
        raise ValueError("Informe inválido: "+str(path))
    return dato

def detectar_errores(canal,formato,raiz=RAIZ,video=None):
    from categorias_commons_alerta_ab43 import titulo_pertinente
    from imagenes_tematicas_alerta_ab42 import tema_categoria
    from montar_imagenes_dn45 import validar_titulo
    raiz=Path(raiz)
    errores=[]
    avisos=[]
    fotos=[]
    if canal=="alerta_binaria" and formato=="short":
        info=leer(raiz/"videos/informe_visuales_alerta.json")
        tema=info.get("tema","")
        categoria=tema_categoria(tema)
        fotos=info.get("fotos_banco",[])
        if not categoria:
            errores.append("Tema sin categoría visual segura")
        if not isinstance(fotos,list) or len(fotos)<4:
            errores.append("Banco corto de fotografías")
            fotos=[]
        for f in fotos:
            if not isinstance(f,dict) or not titulo_pertinente(categoria,f.get("titulo","")):
                errores.append("Foto fuera de tema: "+str(f.get("titulo",""))[:120])
        informe=leer(raiz/"guiones/informe_editorial_alerta.json")
        if informe.get("errores"):
            errores.append("La auditoría del guion ha encontrado errores")
        guion=(raiz/"guiones/guion.txt").read_text(encoding="utf-8").casefold()
        # Una regresión factual observada: frase mal conjugada/no inteligible.
        if re.search(r"\bnecesitas ayudar\b|\bdebes ayudar a tu ordenador\b",guion):
            errores.append("Frase incoherente detectada en el guion")
        if not informe.get("coherente",False):
            errores.append("Guion sin relación temática certificada por auditor")
    elif canal=="alerta_binaria" and formato=="largo":
        info=leer(raiz/"videos_largos_alerta/trabajo/control_calidad.json")
        tid=info.get("tema_id","")
        catalogo=json.loads((raiz/"canales/alerta_binaria/temas_largos.json").read_text(encoding="utf-8"))
        temas=[t for t in catalogo if t.get("id")==tid]
        if len(temas)!=1:
            errores.append("Tema largo no registrado o duplicado")
            categoria=None
        else:
            categoria=tema_categoria(temas[0].get("visual_tema",""))
        fotos=info.get("licencias",[])
        if not isinstance(fotos,list) or len(fotos)<3:
            errores.append("Documental con menos de tres fotografías")
            fotos=[]
        for f in fotos:
            if not isinstance(f,dict) or not titulo_pertinente(categoria,f.get("titulo","")):
                errores.append("Foto fuera de tema: "+str(f.get("titulo",""))[:120])
        clips=info.get("clips_animados_ab64",{})
        if not isinstance(clips,dict) or clips.get("clips_originales",0)<1:
            avisos.append("Sin clips originales declarados; revisar ritmo visual")
        seleccion=info.get("seleccion_visual_ab62",{})
        if seleccion.get("coincidencias_textuales_en_titulo",0)==0:
            avisos.append("Sin coincidencias de título con las frases; revisar todo el montaje")
    elif canal=="dato_nebular" and formato=="short":
        info=leer(raiz/"videos/informe_imagenes_dn45.json")
        tema=info.get("tema","")
        # DN-95: la relevancia de las fotos no basta. Rechazar errores
        # científicos y de concordancia observados en vídeos reales.
        from qa_ciencia_dn95 import errores_verificables
        ruta_guion=raiz/"guiones/guion.txt"
        if not ruta_guion.is_file():
            errores.append("Falta guion del Short para auditoría científica")
        else:
            guion=ruta_guion.read_text(encoding="utf-8")
            errores.extend(errores_verificables(tema,guion))
        fotos=info.get("fotos",[])
        if not isinstance(fotos,list) or len(fotos)<3:
            errores.append("Short con menos de tres fotografías")
            fotos=[]
        for f in fotos:
            pistas=f.get("pistas") if isinstance(f,dict) else []
            if not isinstance(pistas,list) or not pistas:
                errores.append("Falta justificación de búsqueda de foto")
            elif not __import__("visuales_evidencia_dn109").validar(tema,f,pistas):
                errores.append("Foto científica fuera de tema: "+str(f.get("titulo",""))[:120])
        rev=info.get("relevancia_escenas_dn50",{})
        if rev.get("escenas_sin_coincidencia_de_titulo",0)>0:
            avisos.append("Existen escenas sin coincidencia temática; revisión manual necesaria")
    elif canal=="dato_nebular" and formato=="largo":
        info=leer(raiz/"videos_largos/trabajo/control_calidad.json")
        edit=leer(raiz/"videos_largos/trabajo/auditoria_editorial.json")
        if not info.get("audio_validado") or not info.get("montaje_generado"):
            errores.append("Documental sin montaje o voz validados")
        if edit.get("errores"):
            errores.append("La auditoría científica contiene errores sin resolver")
        if edit.get("afirmaciones_a_contrastar"):
            avisos.append("Afirmaciones científicas pendientes de contraste humano")
        if edit.get("avisos"):
            avisos.append("Hay avisos editoriales que deben revisarse")
        if info.get("revision_tematico_visual_pendiente",True):
            avisos.append("Coherencia imagen-narración pendiente de revisión humana")
    else:
        raise ValueError("Canal o formato no admitidos")
    for f in fotos:
        if not isinstance(f,dict):
            continue
        if not f.get("titulo") or not f.get("fuente"):
            errores.append("Fotografía sin título o fuente")
    # Una aprobación basada únicamente en títulos no demuestra seguridad visual.
    # Exigir evidencia de análisis de píxeles antes de cualquier subida.
    from seguridad_multimedia import validar_evidencia
    evidencia = (raiz / "videos/informe_seguridad_multimedia.json" if formato=="short"
                 else raiz / ("videos_largos_alerta/trabajo/informe_seguridad_multimedia.json"
                              if canal=="alerta_binaria"
                              else "videos_largos/trabajo/informe_seguridad_multimedia.json"))
    errores.extend(validar_evidencia(evidencia, canal, formato, video or (raiz / 'videos/short.mp4' if formato == 'short' else None)))
    return {
        "version":"QA-77","canal":canal,"formato":formato,
        "estado":"bloqueado" if errores else "apto_para_revision_privada",
        "errores":errores,"avisos":avisos,
        "fotos_auditadas":len(fotos),
        "revisado_por_persona":False,
        "certifica_relevancia_visual_por_pixeles":False,
        "permite_publicacion_publica_automatica":False,
    }

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--canal",choices=["dato_nebular","alerta_binaria"],required=True)
    parser.add_argument("--formato",choices=["short","largo"],required=True)
    parser.add_argument("--salida")
    parser.add_argument("--video")
    args=parser.parse_args()
    salida=Path(args.salida or ("videos/informe_qa77.json" if args.formato=="short"
                   else "videos_largos_alerta/trabajo/informe_qa77.json"
                   if args.canal=="alerta_binaria" else "videos_largos/trabajo/informe_qa77.json"))
    reporte=detectar_errores(args.canal,args.formato,video=args.video)
    salida.parent.mkdir(parents=True,exist_ok=True)
    salida.write_text(json.dumps(reporte,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(reporte,ensure_ascii=False),flush=True)
    if reporte["errores"]:
        raise SystemExit("QA-77 BLOQUEADO: corregir recursos/guion antes de subir")

if __name__=="__main__":
    main()
