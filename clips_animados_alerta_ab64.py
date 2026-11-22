"""AB-64: clips animados originales que ilustran capítulos de ciberseguridad.

No son grabaciones de ataques reales ni imágenes de interfaces de terceros.
Los fotogramas se dibujan localmente; no descarga recursos ni publica vídeos.
"""
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W,H,FPS=480,256,12
DURACION_CLIP=3.0

def concepto(titulo):
    t=str(titulo).casefold()
    if re.search(r"correo|mensaje|phishing|remitente|sms",t):
        return "correo"
    if re.search(r"copia|backup|recuper|respaldo",t):
        return "copias"
    if re.search(r"factor|autentica|verifica|2fa",t):
        return "2fa"
    if re.search(r"clave|contrase|passkey|gestor",t):
        return "claves"
    if re.search(r"qr|código|codigo|enlace|web",t):
        return "qr"
    return "red"

def planificar(capitulos,duraciones,maximo=7):
    if len(capitulos)!=len(duraciones):
        raise ValueError("Capítulos y duraciones desincronizados")
    t=0.0
    plan=[]
    for n,(cap,duracion) in enumerate(zip(capitulos,duraciones),1):
        duracion=float(duracion)
        if not math.isfinite(duracion) or duracion<=0:
            raise ValueError("Duración inválida")
        if duracion>=11 and len(plan)<maximo:
            inicio=t+min(3.0,duracion*0.17)
            plan.append({"capitulo":n,"titulo":str(cap.get("titulo",""))[:95],
                         "tipo":concepto(cap.get("titulo","")+" "+cap.get("texto","")[:120]),
                         "inicio":round(inicio,3),"duracion":DURACION_CLIP,
                         "fuente":"animacion_original"})
        t+=duracion
    return plan

def _fuente(puntos):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"):
        if Path(f).is_file():
            return ImageFont.truetype(f,puntos)
    return ImageFont.load_default()

def fotograma(escena,progreso):
    if not 0<=progreso<=1:
        raise ValueError("Progreso fuera de 0-1")
    im=Image.new("RGB",(W,H),(7,19,32))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((7,7,W-7,H-7),radius=19,
        fill=(13,31,52),outline=(46,205,200),width=3)
    d.rounded_rectangle((22,20,185,45),radius=7,fill=(8,88,104))
    d.text((32,25),"ALERTA BINARIA",font=_fuente(13),fill=(239,251,255))
    d.text((270,25),"CLIP ORIGINAL",font=_fuente(11),fill=(159,195,204))
    tipo=escena["tipo"]
    paso=int(progreso*4)
    # Dibujos reconocibles, no datos de acceso ni interfaces copiadas.
    if tipo=="correo":
        d.rounded_rectangle((126,80,355,194),radius=11,fill=(225,242,246))
        d.line((134,91,242,153,348,91),fill=(21,108,138),width=6)
        if paso>=2:
            d.ellipse((310,148,365,203),fill=(249,183,84))
            d.text((327,159),"!",font=_fuente(26),fill=(42,38,35))
    elif tipo=="copias":
        for k,x in enumerate((115,211,307)):
            d.rounded_rectangle((x,95, x+68,171),radius=9,
                fill=(30,100+k*23,132+k*13),outline=(195,239,246),width=2)
            if progreso>=(k+1)/5:
                d.ellipse((x+21,119,x+47,145),fill=(78,222,165))
        d.text((154,190),"COPIA  3 - 2 - 1",font=_fuente(15),fill=(244,250,255))
    elif tipo=="2fa":
        d.rounded_rectangle((186,71,292,205),radius=15,
            outline=(191,244,248),width=5,fill=(23,60,83))
        d.ellipse((218,85,260,127),fill=(38,181,166))
        if paso>=2:
            d.line((223,104,235,114,257,91),fill=(246,252,252),width=5)
        d.rounded_rectangle((204,140,273,170),radius=6,fill=(236,245,247))
        d.text((217,145),"2FA",font=_fuente(16),fill=(14,71,87))
    elif tipo=="claves":
        d.rounded_rectangle((123,99,358,177),radius=14,
            fill=(224,241,246),outline=(55,190,202),width=3)
        for j in range(5):
            d.ellipse((155+j*39,128,167+j*39,140),
                      fill=(30,81,115) if j/5<=progreso else (180,196,201))
    elif tipo=="qr":
        for j in range(7):
            for i in range(7):
                if (i*j+i*3+j*5)%4!=0 or i in (0,6) or j in (0,6):
                    x=202+i*11;y=88+j*11
                    d.rectangle((x,y,x+7,y+7),
                        fill=(75,228,202) if (i+j)/14<=progreso else (223,239,246))
        d.text((178,188),"VERIFICA EL DESTINO",font=_fuente(12),fill=(233,248,248))
    else:
        puntos=[(130,125),(239,83),(350,125),(239,183)]
        enlaces=[(0,1),(1,2),(2,3),(3,0),(0,2)]
        for a,b in enlaces[:max(1,int(1+4*progreso))]:
            d.line((*puntos[a],*puntos[b]),fill=(48,197,183),width=4)
        for x,y in puntos:
            d.ellipse((x-16,y-16,x+16,y+16),fill=(79,186,217),
                      outline=(230,249,251),width=3)
    ancho=int((W-42)*progreso)
    d.rounded_rectangle((21,H-25,W-21,H-18),radius=2,fill=(38,83,103))
    if ancho>2:
        d.rounded_rectangle((21,H-25,21+ancho,H-18),radius=2,fill=(89,230,173))
    return im

def _ejecutar(args,limite=500):
    r=subprocess.run(args,text=True,capture_output=True,timeout=limite,check=False)
    if r.returncode:
        raise RuntimeError("FFmpeg AB-64: "+r.stderr[-800:])
    return r

def crear_clip(escena,destino):
    proc=subprocess.Popen(["ffmpeg","-nostdin","-y","-loglevel","error",
        "-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
        "-r",str(FPS),"-i","-","-an","-c:v","libx264",
        "-preset","ultrafast","-crf","24","-pix_fmt","yuv420p",str(destino)],
        stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        for k in range(int(DURACION_CLIP*FPS)):
            proc.stdin.write(fotograma(escena,k/(DURACION_CLIP*FPS-1)).tobytes())
        proc.stdin.close()
        error=proc.stderr.read().decode("utf-8","replace")
        if proc.wait(timeout=90):
            raise RuntimeError("Clip original no generado: "+error[-500:])
    except Exception:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        raise
    finally:
        proc.stderr.close()
    if not destino.is_file() or destino.stat().st_size<2500:
        raise RuntimeError("Clip AB-64 vacío")

def insertar_originales(video,capitulos,duraciones,trabajo):
    video=Path(video)
    trabajo=Path(trabajo)
    if not video.is_file():
        raise FileNotFoundError("No existe documental")
    plan=planificar(capitulos,duraciones)
    if not plan:
        # No añadir b-roll a renders de prueba de capítulos subsegundo.
        return {"clips_originales":0,"escenas":[]}
    with tempfile.TemporaryDirectory(prefix="ab64_",dir=trabajo) as tmp:
        tmp=Path(tmp)
        clips=[]
        for i,escena in enumerate(plan):
            mp4=tmp/f"animacion_{i:02}.mp4"
            crear_clip(escena,mp4)
            clips.append(mp4)
        args=["ffmpeg","-nostdin","-y","-loglevel","error","-i",str(video)]
        for clip in clips:
            args+=["-i",str(clip)]
        filtros=[]
        previo="[0:v]"
        for i,escena in enumerate(plan,1):
            t=escena["inicio"]
            fin=t+escena["duracion"]
            filtros.append(f"[{i}:v]setpts=PTS-STARTPTS+{t:.3f}/TB[b{i}]")
            filtros.append(f"{previo}[b{i}]overlay=x=90:y=234:"
                           f"enable='between(t,{t:.3f},{fin:.3f})':"
                           f"eof_action=pass:repeatlast=0[v{i}]")
            previo=f"[v{i}]"
        salida=tmp/"documental_clip_originales.mp4"
        _ejecutar(args+["-filter_complex",";".join(filtros),
            "-map",previo,"-map","0:a:0","-c:v","libx264",
            "-preset","veryfast","-crf","23","-pix_fmt","yuv420p",
            "-c:a","copy","-movflags","+faststart",str(salida)],limite=3600)
        if not salida.is_file() or salida.stat().st_size<20000:
            raise RuntimeError("Montaje de clips AB-64 incompleto")
        os.replace(salida,video)
    reporte={"version":"AB-64","clips_originales":len(plan),
            "escenas":plan,"material_externo":False,
            "revision_humana_pendiente":True,
            "nota":"Infografías animadas originales; no son metraje real de ataques"}
    (trabajo/"clips_originales_ab64.json").write_text(
        json.dumps(reporte,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return reporte
