#!/usr/bin/env python3
"""AB-50: documental horizontal ORIGINAL. No publica ni usa capturas ficticias
como reales. Fotografías con licencia + pantallas informativas diseñadas.
La subida (si se solicita) ocurre en subir_largo_alerta.py, nunca aquí.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import wave
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from planos_alerta_ab62 import elegir_plano
from audios_alerta_ab63 import unir_capitulos, PAUSA_CAPITULO
from clips_animados_alerta_ab64 import insertar_originales

BASE = Path(__file__).resolve().parent
CATALOGO = BASE / "canales/alerta_binaria/temas_largos.json"
HISTORIAL = BASE / "canales/alerta_binaria/historial_largos.json"
TRABAJO = BASE / "videos_largos_alerta/trabajo"
VOZ = BASE / "voz/es_ES-sharvard-medium.onnx"
W, H, FPS = 1280, 720, 24
MIN_FOTOS = 3
MIN_DURACION = 185
MAX_DURACION = 1020
FUENTE_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FUENTE_NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def elegir(catalogo, historial, solicitado=""):
    if not isinstance(catalogo, list) or not catalogo:
        raise ValueError("No hay documentales en el catálogo")
    usados = {x if isinstance(x, str) else x.get("id") for x in historial}
    ids = [x.get("id") for x in catalogo if isinstance(x, dict)]
    if len(ids) != len(set(ids)) or not all(re.fullmatch(r"[a-z0-9-]{3,55}", str(x)) for x in ids):
        raise ValueError("Catálogo de documentales con IDs inválidos o repetidos")
    disponibles = [x for x in catalogo if x["id"] not in usados]
    if solicitado:
        disponibles = [x for x in disponibles if x["id"] == solicitado]
    if not disponibles:
        raise RuntimeError("Documental ya usado, reservado o sin tema disponible")
    elegido = disponibles[0]
    validar_tema(elegido)
    return elegido


def validar_tema(tema):
    if not isinstance(tema.get("tema"), str) or len(tema["tema"]) < 15:
        raise ValueError("Título del documental demasiado corto")
    caps = tema.get("capitulos")
    if not isinstance(caps, list) or len(caps) != 7:
        raise ValueError("Un documental necesita siete capítulos")
    palabras = 0
    for c in caps:
        if not all(isinstance(c.get(k), str) and c[k].strip() for k in ("titulo", "texto", "consejo")):
            raise ValueError("Capítulo incompleto")
        n = len(c["texto"].split())
        if not 65 <= n <= 220:
            raise ValueError(f"Capítulo con {n} palabras: objetivo 65-220")
        palabras += n
    if not 550 <= palabras <= 1600:
        raise ValueError(f"Documental demasiado corto/largo: {palabras} palabras")
    if not isinstance(tema.get("fuentes"), list) or not tema["fuentes"]:
        raise ValueError("Faltan fuentes")
    if any(not x.startswith("https://") for x in tema["fuentes"]):
        raise ValueError("Fuentes no HTTPS")
    return palabras


def fuente(tamano=35, negrita=False):
    return ImageFont.truetype(FUENTE_NEGRITA if negrita else FUENTE_REGULAR, tamano)


def renglones(dibujo, texto, fuente_actual, maximo, limite=5):
    palabras = texto.split()
    lineas, actual = [], ""
    for p in palabras:
        nuevo = (actual + " " + p).strip()
        if dibujo.textbbox((0, 0), nuevo, font=fuente_actual)[2] <= maximo:
            actual = nuevo
        else:
            if actual:
                lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    if len(lineas) > limite:
        lineas = lineas[:limite]
        lineas[-1] = lineas[-1].rstrip(" ,.;:") + "…"
    return lineas


def fotograma(img, titulo, capitulo, consejo, extracto, indice, total, autor):
    """AB-54: fotografía visible, textos breves y paneles discretos.

    No usa capturas simuladas de apps ni presenta personas como estafadores.
    """
    base=ImageOps.fit(img.convert("RGB"),(W,H),method=Image.Resampling.LANCZOS)
    rgba=base.convert("RGBA")
    capa=Image.new("RGBA",(W,H),(0,0,0,0))
    d=ImageDraw.Draw(capa)

    # La fotografía ocupa todo el encuadre: nunca se aplica un velo
    # oscuro uniforme a la imagen ni un panel en el centro del sujeto.
    for y in range(365,H,12):
        opacidad=min(135,20+int((y-365)/(H-365)*125))
        d.rectangle((0,y,W,y+12),fill=(3,11,23,opacidad))

    # Identidad del canal: pequeña y fuera de la zona principal.
    d.rounded_rectangle((34,28,346,79),radius=17,
                        fill=(3,15,29,205))
    d.text((52,43),"ALERTA BINARIA",font=fuente(24,True),
           fill=(118,245,239))
    d.rounded_rectangle((1070,28,1248,78),radius=15,
                        fill=(4,15,28,200))
    d.text((1090,43),f"CAP. {indice:02d}/{total:02d}",
           font=fuente(22,True),fill=(245,251,255))

    # Información condensada para poder VER las fotografías.
    d.rounded_rectangle((36,424,893,665),radius=22,
                        fill=(4,13,27,207))
    y=448
    for linea in renglones(d,capitulo,fuente(36,True),809,2):
        d.text((62,y),linea,font=fuente(36,True),fill=(255,255,255))
        y+=46
    y=max(y+10,548)
    for linea in renglones(d,extracto,fuente(24),801,2):
        d.text((62,y),linea,font=fuente(24),fill=(232,239,247))
        y+=32

    d.rounded_rectangle((907,473,1244,664),radius=20,
                        fill=(4,61,76,220))
    d.text((925,492),"CLAVE PRÁCTICA",font=fuente(21,True),
           fill=(132,248,226))
    yy=531
    for linea in renglones(d,consejo,fuente(23,True),292,3):
        d.text((925,yy),linea,font=fuente(23,True),
               fill=(250,254,254))
        yy+=31
    d.text((42,689),"Fotografía acreditada · "+str(autor)[:70],
           font=fuente(15),fill=(248,250,253))

    from visuales_navidad_2026 import decorar
    return decorar(Image.alpha_composite(rgba,capa).convert("RGB"), titulo)


def escenas(texto):
    frases=re.split(r"(?<=[.!?])\s+",texto.strip())
    return [x.strip() for x in frases if x.strip()]


def producir_audio(tema):
    if not VOZ.is_file():
        raise RuntimeError("Falta voz Piper oficial, detener antes de renderizar")
    destino=TRABAJO / "audio"
    destino.mkdir(parents=True,exist_ok=True)
    fragmentos=[]
    import wave as _wave
    for n,c in enumerate(tema["capitulos"], 1):
        ruta=destino / f"capitulo_{n:02}.wav"
        proceso=subprocess.run(
            ["piper","--model",str(VOZ),"--output_file",str(ruta)],
            cwd=BASE,input=c["texto"]+"\n",capture_output=True,text=True,
            timeout=300,check=False
        )
        if proceso.returncode or not ruta.is_file() or ruta.stat().st_size < 2000:
            raise RuntimeError("Piper no pudo crear el capítulo "+str(n)+": "+proceso.stderr[-200:])
        with _wave.open(str(ruta),"rb") as wav:
            if wav.getnchannels()!=1 or wav.getnframes()<=0:
                raise RuntimeError("Audio inválido en el capítulo "+str(n))
            fragmentos.append((wav.getparams(),wav.readframes(wav.getnframes())))
    salida=destino/"narracion.wav"
    longitudes=unir_capitulos(fragmentos,salida,PAUSA_CAPITULO)
    duracion=sum(longitudes)
    if not MIN_DURACION<=duracion<=MAX_DURACION:
        raise RuntimeError(f"Duración {duracion:.1f}s fuera del rango de vídeo largo")
    return salida,longitudes


def renderizar(tema, fotos, audio, duraciones):
    frames=TRABAJO/"frames"
    frames.mkdir(parents=True,exist_ok=True)
    lista=TRABAJO/"fotogramas.ffconcat"
    archivos=[]
    sec=0
    usos={}
    recientes=[]
    coincidencias_titulo=0
    creditos=[]
    for foto in fotos:
        if any(not foto.get(k) for k in ("imagen","titulo","fuente","autor","licencia")):
            raise RuntimeError("Fotografía sin autor, título o licencia")
        if not str(foto["fuente"]).startswith("https://"):
            raise RuntimeError("Fuente fotográfica no verificable")
        creditos.append({k:foto.get(k) for k in ("titulo","fuente","autor","licencia","licencia_url")})
    for k,(cap,segundos) in enumerate(zip(tema["capitulos"],duraciones),1):
        # Cambios visuales cada 8-12 segundos, no una imagen fija por capítulo.
        n=max(3, math.ceil(segundos/6.7))
        frases=escenas(cap["texto"])
        for j in range(n):
            extracto=frases[(j*len(frases))//n] if frases else cap["consejo"]
            indice,coincide=elegir_plano(fotos,extracto,cap["titulo"]+" "+tema["tema"],usos,recientes)
            foto=fotos[indice]
            usos[indice]=usos.get(indice,0)+1
            recientes.append(indice)
            recientes=recientes[-2:]
            coincidencias_titulo+=int(coincide)
            frame=fotograma(foto["imagen"],tema["tema"],cap["titulo"],
                            cap["consejo"],extracto,k,7,str(foto["autor"]))
            ruta=frames/f"fotograma_{sec:04}.jpg"
            frame.save(ruta,quality=85,optimize=True)
            archivos.append((ruta.resolve(),segundos/n))
            sec+=1
    with lista.open("w",encoding="utf-8") as f:
        f.write("ffconcat version 1.0\n")
        for ruta,duracion in archivos:
            f.write("file '"+str(ruta).replace("'","'\\''")+"'\n")
            f.write(f"duration {duracion:.4f}\n")
        f.write("file '"+str(archivos[-1][0])+"'\n")
    mp4=TRABAJO/"documental.mp4"
    duracion_total=sum(duraciones)
    proceso=subprocess.run([
        "ffmpeg","-y","-hide_banner","-loglevel","error",
        "-safe","0","-f","concat","-i",str(lista),"-i",str(audio),
        "-t",f"{duracion_total:.3f}","-vf",f"fps={FPS},format=yuv420p",
        "-c:v","libx264","-preset","veryfast","-crf","23",
        "-c:a","aac","-b:a","128k","-movflags","+faststart",str(mp4)
    ],cwd=BASE,capture_output=True,text=True,timeout=3600,check=False)
    if proceso.returncode or not mp4.is_file():
        raise RuntimeError("FFmpeg: "+proceso.stderr[-1200:])
    ver=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format",
        "-of","json",str(mp4)],capture_output=True,text=True,timeout=60,check=True)
    info=json.loads(ver.stdout)
    streams=info.get("streams",[])
    video=next((x for x in streams if x.get("codec_type")=="video"),{})
    voz=next((x for x in streams if x.get("codec_type")=="audio"),{})
    duracion_mp4=float(info.get("format",{}).get("duration",0))
    if (video.get("width"),video.get("height"))!=(W,H) or not voz or abs(duracion_mp4-duracion_total)>2.5:
        raise RuntimeError("Control audiovisual: resolución, audio o duración incorrectos")
    (TRABAJO/"seleccion_visual_ab62.json").write_text(json.dumps({
        "version":"AB-62","planos_totales":sec,
        "fotografias_utilizadas":len(usos),
        "coincidencias_textuales_en_titulo":coincidencias_titulo,
        "metodo":"correspondencia_de_metadatos_y_antirrepeticion",
        "nota":"Las coincidencias no prueban el contenido real de la fotografía; revisión humana pendiente"
    },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return mp4,creditos,sec,duracion_mp4


def crear_presentacion(tema,fotos,creditos,duraciones):
    # AB-90: tres titulares adaptados al documental y tres rótulos propios,
    # en lugar de tres variaciones genéricas del mismo título.
    from experimento_documentales_ab import opciones as preparar_opciones, guardar_experimento
    pares = preparar_opciones(tema)
    opciones = [rotulo for _, rotulo in pares]
    nombres = []
    paletas = [
        {"acento": (105,243,229), "marco": (2,24,41,225), "caja": (4,13,27,215)},
        {"acento": (255,203,94), "marco": (65,31,12,225), "caja": (23,19,24,220)},
        {"acento": (255,130,195), "marco": (62,17,49,225), "caja": (15,13,33,220)},
    ]
    # AB-59: evitar que los textos sobrepasen el panel. Las miniaturas
    # son información editorial, no una transcripción del título completo.
    for etiqueta in opciones:
        d_prueba=ImageDraw.Draw(Image.new("RGB",(W,H)))
        if len(renglones(d_prueba,etiqueta.upper(),fuente(66,True),815,3))>3:
            raise ValueError("Miniatura demasiado larga")
    for i,texto in enumerate(opciones):
        im=ImageOps.fit(fotos[i%len(fotos)]["imagen"].convert("RGB"),(W,H))
        oscura=Image.new("RGBA",(W,H),(0,0,0,0))
        d=ImageDraw.Draw(oscura)
        paleta=paletas[i]
        # Tres tratamientos visuales diferentes: fotografías, paleta,
        # acento, recuadros y posicionamiento del rótulo.
        x0 = (30, 85, 48)[i]
        d.rounded_rectangle((x0,185,x0+910,547),radius=(26,18,32)[i],
                            fill=paleta["caja"],
                            outline=paleta["acento"],width=(2,5,3)[i])
        d.rounded_rectangle((39,37,402,108),radius=18,
                            fill=paleta["marco"])
        d.text((62,58),"ALERTA BINARIA",font=fuente(32,True),
               fill=paleta["acento"])
        yy=254
        for linea in renglones(d,texto.upper(),fuente(66,True),815,3):
            d.text((x0+35,yy),linea,font=fuente(66,True),
                   fill=(248,251,255))
            yy+=88
        d.rounded_rectangle((x0+35,578,x0+590,631),radius=15,
                            fill=paleta["marco"],outline=paleta["acento"],width=2)
        d.text((x0+54,590),"SEGURIDAD DIGITAL · GUÍA",font=fuente(23,True),
               fill=(252,255,255))
        imagen=Image.alpha_composite(im.convert("RGBA"),oscura)
        ruta=TRABAJO/("miniatura.jpg" if i==0 else f"miniatura_{i+1}.jpg")
        from visuales_navidad_2026 import decorar
        decorar(imagen.convert("RGB"), tema["tema"]).save(ruta,quality=85,optimize=True)
        if ruta.stat().st_size>2_000_000:
            raise RuntimeError("Miniatura supera 2MB")
        nombres.append(str(ruta))
    tiempos=0
    capitulos=[]
    for i,(cap,duracion) in enumerate(zip(tema["capitulos"],duraciones)):
        m,s=divmod(round(tiempos),60)
        capitulos.append(f"{m:02}:{s:02} {cap['titulo']}")
        tiempos+=duracion
    enlaces="\n".join("- "+x for x in tema["fuentes"])
    creditos_txt="\n".join(
        f"- {x['titulo']} · {x['autor']} · {x['licencia']} · {x['fuente']}"
        for x in creditos
    )
    descripcion=(tema["resumen"]+"\n\nCAPÍTULOS\n"+"\n".join(capitulos)+
        "\n\nFUENTES DE INFORMACIÓN\n"+enlaces+
        "\n\nFOTOGRAFÍAS Y CRÉDITOS\n"+creditos_txt+
        "\n\nEjemplos ilustrativos; revisa el caso concreto por canales oficiales. #AlertaBinaria #Ciberseguridad")
    (TRABAJO/"descripcion.txt").write_text(descripcion[:4900]+"\n",encoding="utf-8")
    # AB-90 también crea titulo.txt, titulo_2.txt, titulo_3.txt,
    # titulos_alternativos.txt y una comparativa con manifiesto JSON.
    guardar_experimento(tema, nombres, TRABAJO)
    return nombres


def generar():
    catalogo = leer(CATALOGO)
    historia = leer(HISTORIAL) if HISTORIAL.is_file() else []
    solicitado = os.getenv("AB_TEMA_LARGO", "").strip()
    from cola_editorial import elegir as elegir_cola, leer_cola
    if not solicitado and leer_cola("alerta_binaria", "largo") is not None:
        tema = elegir_cola("alerta_binaria", "largo", catalogo, historia)
        validar_tema(tema)
    else:
        tema = elegir(catalogo, historia, solicitado)
    print("AB-50, tema:",tema["id"],flush=True)
    # Proveedor real de fotografías: Commons o Pexels con licencia y autor.
    from imagenes_tematicas_alerta_ab42 import seleccionar
    fotos,_=seleccionar(tema["visual_tema"],minimo=MIN_FOTOS)
    if len({x["fuente"] for x in fotos})<MIN_FOTOS:
        raise RuntimeError("Banco fotográfico insuficiente o repetido")
    TRABAJO.mkdir(parents=True,exist_ok=True)
    audio,largos=producir_audio(tema)
    mp4,creditos,planos,duracion=renderizar(tema,fotos,audio,largos)
    clips=insertar_originales(mp4,tema["capitulos"],largos,TRABAJO)
    crear_presentacion(tema,fotos,creditos,largos)
    reporte={
        "canal":"alerta_binaria","tema_id":tema["id"],"tema":tema["tema"],
        "estado":"apto_para_subida_privada","privacidad":"private",
        "revision_humana_pendiente":True,"chapters":7,"planos":planos,
        "fotografias_distintas":len({x["fuente"] for x in fotos}),
        "duracion_segundos":round(duracion,2),"ancho":W,"alto":H,
        "licencias":creditos,"archivo_mp4":str(mp4),
        "seleccion_visual_ab62":leer(TRABAJO/"seleccion_visual_ab62.json"),
        "clips_animados_ab64":clips,
        "voz_ab63":{"tipo":"piper","pausa_capitulos_segundos":PAUSA_CAPITULO,
                    "capitulos":len(largos),"duraciones_incluyen_pausa":True},
        "fuentes":tema["fuentes"],"fecha":datetime.now(timezone.utc).isoformat()
    }
    (TRABAJO/"control_calidad.json").write_text(json.dumps(reporte,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("AB-50: MP4 horizontal validado, privado pendiente de subida:",duracion,flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--validar",action="store_true")
    a=p.parse_args()
    if a.validar:
        catalogo=leer(CATALOGO)
        ids=set()
        for tema in catalogo:
            if tema.get("id") in ids:
                raise ValueError("Tema largo duplicado")
            ids.add(tema.get("id"))
            print(tema["id"],validar_tema(tema),"palabras validadas")
    else:
        generar()


if __name__=="__main__":
    main()
