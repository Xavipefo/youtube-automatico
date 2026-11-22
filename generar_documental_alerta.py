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
    """Crea un frame 16:9 con fotografía principal, título y consejo legibles."""
    base = ImageOps.fit(img.convert("RGB"), (W, H))
    base = base.copy()
    sombra = Image.new("RGBA", (W, H), (5, 12, 27, 185))
    oscura = Image.alpha_composite(base.convert("RGBA"), sombra)
    d = ImageDraw.Draw(oscura)
    d.rounded_rectangle((36, 32, W-36, 126), radius=20, fill=(6, 15, 31, 215))
    d.text((66, 47), "ALERTA BINARIA  /  GUÍA DE SEGURIDAD", font=fuente(23, True), fill=(114, 235, 246))
    d.rounded_rectangle((46, 160, 760, 590), radius=20, fill=(8, 16, 31, 226))
    y=185
    for line in renglones(d, capitulo, fuente(36,True), 650, 2):
        d.text((72,y),line,font=fuente(36,True),fill=(255,255,255));y+=47
    y+=22
    for line in renglones(d, extracto, fuente(28), 640, 5):
        d.text((72,y),line,font=fuente(28),fill=(225,240,247));y+=40
    d.rounded_rectangle((790, 385, 1220, 588), radius=22, fill=(3, 50, 66, 242))
    d.text((817, 405),"CLAVE PRÁCTICA",font=fuente(23,True),fill=(120,243,226))
    yy=450
    for line in renglones(d, consejo, fuente(25,True), 375, 4):
        d.text((817,yy),line,font=fuente(25,True),fill=(252,255,255)); yy+=34
    d.rounded_rectangle((46, 618, W-46, 678), radius=14, fill=(5, 15, 29, 235))
    d.text((66, 631),f"CAPÍTULO {indice:02d}/07",font=fuente(23,True),fill=(145,226,241))
    d.text((440, 637), "Fotografía con licencia · " + autor[:52],font=fuente(17),fill=(218,225,230))
    return oscura.convert("RGB")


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
    primero=fragmentos[0][0]
    with _wave.open(str(salida),"wb") as wav:
        wav.setparams(primero)
        for params,datos in fragmentos:
            if (params.nchannels,params.sampwidth,params.framerate)!=(primero.nchannels,primero.sampwidth,primero.framerate):
                raise RuntimeError("Fragmentos Piper incompatibles")
            wav.writeframes(datos)
    longitudes=[]
    for params,data in fragmentos:
        longitudes.append(len(data)/(params.sampwidth*params.nchannels*params.framerate))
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
    creditos=[]
    for foto in fotos:
        if any(not foto.get(k) for k in ("imagen","titulo","fuente","autor","licencia")):
            raise RuntimeError("Fotografía sin autor, título o licencia")
        if not str(foto["fuente"]).startswith("https://"):
            raise RuntimeError("Fuente fotográfica no verificable")
        creditos.append({k:foto.get(k) for k in ("titulo","fuente","autor","licencia","licencia_url")})
    for k,(cap,segundos) in enumerate(zip(tema["capitulos"],duraciones),1):
        # Cambios visuales cada 8-12 segundos, no una imagen fija por capítulo.
        n=max(3, math.ceil(segundos/10.0))
        frases=escenas(cap["texto"])
        for j in range(n):
            foto=fotos[(k+j-1)%len(fotos)]
            extracto=frases[(j*len(frases))//n] if frases else cap["consejo"]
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
    return mp4,creditos,sec,duracion_mp4


def crear_presentacion(tema,fotos,creditos,duraciones):
    nombres=[]
    opciones=[tema["tema"],"CÓMO RECONOCER EL RIESGO","7 CLAVES PARA PROTEGERTE"]
    for i,titulo in enumerate(opciones):
        im=ImageOps.fit(fotos[i%len(fotos)]["imagen"].convert("RGB"),(1280,720))
        osc=Image.new("RGBA",(1280,720),(5,15,30,195))
        im=Image.alpha_composite(im.convert("RGBA"),osc)
        d=ImageDraw.Draw(im)
        yy=270
        for texto in renglones(d,titulo.upper(),fuente(60,True),1130,4):
            d.text((70,yy),texto,font=fuente(60,True),fill=(245,250,255));yy+=80
        d.text((72,610),"ALERTA BINARIA",font=fuente(38,True),fill=(110,238,233))
        ruta=TRABAJO/("miniatura.jpg" if i==0 else f"miniatura_{i+1}.jpg")
        im.convert("RGB").save(ruta,quality=82,optimize=True)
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
    (TRABAJO/"titulo.txt").write_text(tema["tema"]+"\n",encoding="utf-8")
    (TRABAJO/"descripcion.txt").write_text(descripcion[:4900]+"\n",encoding="utf-8")
    return nombres


def generar():
    tema=elegir(leer(CATALOGO),leer(HISTORIAL) if HISTORIAL.is_file() else [],
                os.getenv("AB_TEMA_LARGO","").strip())
    print("AB-50, tema:",tema["id"],flush=True)
    # Proveedor real de fotografías: Commons o Pexels con licencia y autor.
    from imagenes_tematicas_alerta_ab42 import seleccionar
    fotos,_=seleccionar(tema["visual_tema"],minimo=MIN_FOTOS)
    if len({x["fuente"] for x in fotos})<MIN_FOTOS:
        raise RuntimeError("Banco fotográfico insuficiente o repetido")
    TRABAJO.mkdir(parents=True,exist_ok=True)
    audio,largos=producir_audio(tema)
    mp4,creditos,planos,duracion=renderizar(tema,fotos,audio,largos)
    crear_presentacion(tema,fotos,creditos,largos)
    reporte={
        "canal":"alerta_binaria","tema_id":tema["id"],"tema":tema["tema"],
        "estado":"apto_para_subida_privada","privacidad":"private",
        "revision_humana_pendiente":True,"chapters":7,"planos":planos,
        "fotografias_distintas":len({x["fuente"] for x in fotos}),
        "duracion_segundos":round(duracion,2),"ancho":W,"alto":H,
        "licencias":creditos,"archivo_mp4":str(mp4),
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
