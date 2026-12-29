#!/usr/bin/env python3
"""Borradores ilustrados para revisión en YouTube. No descarga medios de terceros.
Arte geométrico propio, voz Piper y montaje FFmpeg; no sustituye gameplay ni
certifica aprobación editorial. No publica ni contiene credenciales.
"""
import argparse, hashlib, json, os, re, subprocess, tempfile, wave, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE=Path(__file__).resolve().parent
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG=(11,22,45)
INK=(244,249,255)
MUTED=(177,205,229)
CYAN=(71,231,220)
PINK=(248,103,170)
BLUE=(102,146,250)
GOLD=(250,203,103)

def font(size,bold=True):
    return ImageFont.truetype(FONT if bold else REG,size)

def wrap(d, text, maxwidth, f):
    lines=[]
    line=""
    for word in text.split():
        trial=(line+" "+word).strip()
        if line and d.textlength(trial,font=f)>maxwidth:
            lines.append(line)
            line=word
        else: line=trial
    if line: lines.append(line)
    return lines

def fit(d,text,width,height,size,bold=True):
    for s in range(size,15,-1):
        f=font(s,bold)
        lines=wrap(d,text,width,f)
        if all(d.textlength(line,font=f)<=width for line in lines) and len(lines)*(s+9)<=height:
            return f,lines,s+9
    raise ValueError("Texto no cabe en escena")

def label(d,text,xy,width,height,size,fill=INK,bold=True):
    f,lines,leading=fit(d,text,width,height,size,bold)
    for i,line in enumerate(lines):
        d.text((xy[0],xy[1]+i*leading),line,font=f,fill=fill)

def artwork(kind,accent,variant):
    # Todas las figuras se dibujan con primitivas; no hay cargas de archivos externos.
    im=Image.new("RGB",(640,540),(19,35,59))
    d=ImageDraw.Draw(im)
    for x in range(0,640,40): d.line((x,0,x,540),fill=(27,47,74),width=1)
    for y in range(0,540,40): d.line((0,y,640,y),fill=(27,47,74),width=1)
    d.ellipse((118,56,522,460),outline=(53,82,111),width=3)
    d.arc((92,30,548,486),variant*33,variant*33+170,fill=accent,width=6)
    d.arc((148,86,492,430),variant*53+180,variant*53+310,fill=BLUE,width=4)
    if kind in {"coche","garaje","moto"}:
        if kind=="garaje":
            d.rounded_rectangle((80,98,560,426),20,outline=accent,width=10,fill=(32,52,80))
            for y in range(118,235,26): d.line((95,y,545,y),fill=BLUE,width=4)
        if kind=="moto":
            for x in (205,442):
                d.ellipse((x-61,295,x+61,417),fill=BG,outline=accent,width=10)
                d.ellipse((x-27,329,x+27,383),outline=BLUE,width=6)
            d.line((205,356,302,214,442,356,205,356),fill=INK,width=12)
            d.line((302,214,392,214,442,356),fill=accent,width=14)
            d.line((250,202,330,202),fill=PINK,width=15)
        else:
            d.rounded_rectangle((94,284,546,390),29,fill=(38,105,143),outline=accent,width=9)
            d.polygon([(174,284),(235,184),(395,184),(470,284)],fill=(57,106,155),outline=INK,width=6)
            d.line((320,190,320,278),fill=INK,width=6)
            for x in (190,450):
                d.ellipse((x-49,344,x+49,442),fill=BG,outline=INK,width=5)
                d.ellipse((x-19,374,x+19,412),fill=BLUE)
            d.rounded_rectangle((106,310,160,331),5,fill=GOLD)
            d.rounded_rectangle((480,310,534,331),5,fill=PINK)
    elif kind in {"ciudad","metro","barco","isla","selva","templo"}:
        d.ellipse((405,75,505,175),fill=GOLD)
        if kind in {"ciudad","metro"}:
            for i,(x,h) in enumerate([(55,165),(140,245),(235,180),(320,265),(421,215),(510,170)]):
                d.rectangle((x,375-h,x+66,375),fill=(40,65,101),outline=BLUE,width=3)
                for yy in range(390-h,355,30):
                    d.rectangle((x+14,yy,x+26,yy+11),fill=CYAN)
            if kind=="metro":
                d.rounded_rectangle((105,310,535,423),23,fill=BG,outline=accent,width=8)
                for x in (140,245,350,455):d.rounded_rectangle((x,334,x+64,370),7,fill=BLUE)
            else:
                d.polygon([(0,540),(640,540),(370,378),(270,378)],fill=BG)
                d.line((320,420,320,510),fill=GOLD,width=9)
        elif kind=="barco":
            for y in (330,373,416,459):
                for x in range(20,620,92):d.arc((x,y,x+105,y+31),0,180,fill=CYAN,width=4)
            d.polygon([(105,310),(535,310),(452,400),(179,400)],fill=BLUE,outline=INK,width=7)
            d.polygon([(263,310),(263,138),(416,310)],fill=accent,outline=INK,width=5)
        elif kind=="templo":
            for i in range(4):
                x=105+i*46
                d.rectangle((x,355-i*63,640-x,417-i*63),fill=(142,99,69),outline=GOLD,width=5)
            d.rectangle((282,246,358,354),fill=BG)
        else:
            d.polygon([(45,365),(202,145),(326,265),(440,112),(598,365)],fill=(33,98,102),outline=accent,width=6)
            d.ellipse((89,330,551,450),fill=(23,77,105),outline=CYAN,width=6)
            for x,y in ((142,170),(480,222),(540,172)):
                d.line((x,y,x,y+130),fill=GOLD,width=7)
                for ang in (-120,-60,0,60,120):
                    t=math.radians(ang); d.line((x,y,x+int(60*math.cos(t)),y+int(60*math.sin(t))),fill=accent,width=7)
    elif kind in {"mando","combate","monitor","chip"}:
        if kind=="monitor":
            d.rounded_rectangle((85,100,555,370),25,fill=BG,outline=accent,width=10)
            for i in range(5): d.line((120,149+i*39,516,149+i*39),fill=BLUE,width=6)
            d.line((320,370,320,440),fill=INK,width=14)
            d.rounded_rectangle((215,434,425,453),8,fill=INK)
        elif kind=="chip":
            d.rounded_rectangle((180,119,460,419),24,fill=BG,outline=accent,width=9)
            for i in range(6):
                y=145+i*45
                d.line((128,y,180,y),fill=CYAN,width=8);d.line((460,y,512,y),fill=CYAN,width=8)
            d.rounded_rectangle((230,185,410,353),20,outline=BLUE,width=7)
            d.text((320,269),"GPU",font=font(46),anchor="mm",fill=INK)
        elif kind=="combate":
            for x,sg,c in [(230,1,CYAN),(410,-1,PINK)]:
                d.ellipse((x-48,123,x+48,219),outline=c,width=11)
                d.line((x,220,x,326,x+sg*65,414),fill=c,width=18)
                d.line((x,326,x-sg*60,420),fill=c,width=18)
                d.line((x,241,x+sg*92,263),fill=c,width=18)
            d.line((320,118,295,270,344,270,310,422),fill=GOLD,width=10)
        else:
            d.rounded_rectangle((100,183,540,365),75,fill=(37,71,109),outline=accent,width=10)
            d.line((168,271,256,271),fill=INK,width=19);d.line((212,227,212,315),fill=INK,width=19)
            for x,y,c in [(442,242,CYAN),(478,278,PINK),(406,278,BLUE),(442,314,GOLD)]:
                d.ellipse((x-16,y-16,x+16,y+16),fill=c)
    elif kind in {"escenario","musica"}:
        d.polygon([(70,95),(220,330),(425,330),(570,95)],fill=(45,58,98))
        for x in (140,260,380,500):
            d.line((x,95,320+(x-320)//2,380),fill=accent,width=7)
        d.rounded_rectangle((85,360,555,423),18,fill=BG,outline=PINK,width=6)
        for i in range(11):
            h=25+(i*47+variant*21)%145
            d.rounded_rectangle((125+i*35,320-h,146+i*35,320),5,fill=CYAN if i%2 else BLUE)
    elif kind=="joya":
        pts=[(320,125),(475,215),(415,345),(320,430),(225,345),(165,215)]
        d.polygon(pts,fill=(56,109,153),outline=INK,width=7)
        for p in pts: d.line((320,270,*p),fill=accent,width=7)
        d.line((165,215,475,215),fill=INK,width=5)
    elif kind in {"ruta","mapa","red"}:
        coords=[(125,155),(275,96),(430,173),(190,365),(365,405),(510,320)]
        for a,b in [(0,1),(0,3),(1,2),(1,4),(2,5),(3,4),(4,5)]:
            d.line((*coords[a],*coords[b]),fill=BLUE,width=8)
        for i,(x,y) in enumerate(coords):
            d.ellipse((x-27,y-27,x+27,y+27),fill=accent if i==variant%6 else BG,outline=INK,width=6)
            d.text((x,y),str(i+1),font=font(21),anchor="mm",fill=BG if i==variant%6 else INK)
    elif kind in {"candado","datos","nube","actualizar","permiso","alerta"}:
        if kind=="candado":
            d.arc((230,105,410,300),180,360,fill=accent,width=22)
            d.rounded_rectangle((186,235,454,420),32,fill=(42,86,124),outline=INK,width=9)
            d.ellipse((302,288,338,324),fill=GOLD);d.line((320,318,320,366),fill=GOLD,width=12)
        elif kind in {"datos","nube"}:
            for i in range(3):
                y=145+i*100
                d.rounded_rectangle((140,y,500,y+72),15,fill=BG,outline=accent,width=6)
                d.ellipse((165,y+22,190,y+47),fill=CYAN)
                for k in range(3):d.line((225+k*82,y+36,278+k*82,y+36),fill=BLUE,width=8)
        elif kind=="actualizar":
            d.arc((170,120,470,420),20,335,fill=accent,width=23)
            d.polygon([(460,130),(489,226),(395,192)],fill=accent)
            d.line((320,195,320,337),fill=INK,width=17)
            d.polygon([(273,290),(367,290),(320,358)],fill=INK)
        else:
            d.polygon([(320,110),(493,200),(452,359),(320,442),(188,359),(147,200)],fill=(38,79,113),outline=accent,width=9)
            d.line((250,278,304,331,402,224),fill=INK,width=16)
    elif kind=="calendario":
        d.rounded_rectangle((130,120,510,430),22,fill=BG,outline=accent,width=8)
        d.rectangle((140,180,500,221),fill=BLUE)
        for i in range(4):
            for j in range(5):
                x=174+j*64;y=251+i*36
                d.rounded_rectangle((x,y,x+40,y+26),5,fill=accent if (i+j+variant)%6==0 else (49,77,110))
    else:
        pts=[(320+int((140 if i%2==0 else 62)*math.cos(i*math.pi/5-math.pi/2)),270+int((140 if i%2==0 else 62)*math.sin(i*math.pi/5-math.pi/2))) for i in range(10)]
        d.polygon(pts,fill=accent,outline=INK,width=7)
    return im

def escena_png(t,e,i,total,canal,output):
    horizontal=t["formato"]=="largo"
    w,h=(1280,720) if horizontal else (720,1280)
    im=Image.new("RGB",(w,h),BG)
    d=ImageDraw.Draw(im)
    accent=(CYAN,PINK,BLUE,GOLD)[i%4] if canal=="pixel_feroz" else (CYAN,BLUE,GOLD)[i%3]
    for y in range(h):
        c=tuple(int(a+(b-a)*y/h) for a,b in zip(BG,(21,46,74)))
        d.line((0,y,w,y),fill=c)
    d.rounded_rectangle((36,30,w-36,h-30),24,outline=(56,89,124),width=2)
    brand="PÍXEL FEROZ" if canal=="pixel_feroz" else "ALERTA BINARIA"
    d.text((62,54),brand,font=font(24),fill=accent)
    d.text((w-62,55),f"{i+1:02d}/{total:02d}",font=font(23),fill=MUTED,anchor="ra")
    d.line((62,92,w-62,92),fill=accent,width=4)
    art=artwork(e["icono"],accent,i)
    if horizontal:
        label(d,t["cabecera"],(64,112),w-128,48,31,accent)
        label(d,e["rotulo"],(64,169),w-128,86,39)
        art=art.resize((570,430),Image.Resampling.LANCZOS)
        im.paste(art,(64,242))
        label(d,e["voz"],(666,252),545,350,35,INK,False)
        d.text((666,634),"ILUSTRACIÓN PROPIA · NO GAMEPLAY",font=font(20),fill=MUTED)
    else:
        label(d,t["cabecera"],(62,115),w-124,80,31,accent)
        label(d,e["rotulo"],(62,215),w-124,116,43)
        art=art.resize((596,502),Image.Resampling.LANCZOS)
        im.paste(art,(62,348))
        label(d,e["voz"],(70,884),w-140,268,34,INK,False)
        disclaimer="ILUSTRACIÓN PROPIA · NO GAMEPLAY" if canal=="pixel_feroz" else "DIAGRAMA ILUSTRATIVO · PREVIA"
        d.text((w//2,1200),disclaimer,font=font(20),fill=MUTED,anchor="mm")
    d.rounded_rectangle((62,h-61,w-62,h-51),5,fill=(48,68,96))
    d.rounded_rectangle((62,h-61,62+int((w-124)*(i+1)/total),h-51),5,fill=accent)
    im.save(output)

def cmd(args,**kwargs):
    subprocess.run(args,check=True,**kwargs)

def render(t,canal,voice):
    out=BASE/("salida" if canal=="pixel_feroz" else "videos")
    out.mkdir(exist_ok=True)
    fmt=t["formato"]
    w,h=(1280,720) if fmt=="largo" else (720,1280)
    nombre=("pixel_feroz_"+fmt+".mp4") if canal=="pixel_feroz" else "short.mp4"
    video=out/nombre
    if video.exists(): raise ValueError("Salida previa inesperada")
    escenas=t["escenas"]
    if len(escenas)<3 or len(escenas)>40: raise ValueError("Número de escenas no válido")
    from nudenet import NudeDetector
    detector=NudeDetector()
    prohibidas={"FEMALE_BREAST_EXPOSED","FEMALE_GENITALIA_EXPOSED","MALE_GENITALIA_EXPOSED","BUTTOCKS_EXPOSED","ANUS_EXPOSED"}
    evidencias=[]
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)
        clips=[]
        for i,e in enumerate(escenas):
            assert all(isinstance(e[k],str) and e[k].strip() for k in ("rotulo","icono","voz"))
            assert len(e["voz"])<420
            png=p/f"escena{i:02d}.png"
            wav=p/f"audio{i:02d}.wav"
            clip=p/f"clip{i:02d}.mp4"
            escena_png(t,e,i,len(escenas),canal,png)
            detecciones=detector.detect(str(png))
            if not isinstance(detecciones,list): raise RuntimeError("Detector no disponible")
            for r in detecciones:
                score=float(r["score"])
                if not math.isfinite(score) or (r["class"] in prohibidas and score>=.25):
                    raise RuntimeError("Ilustración bloqueada por detector visual")
            cmd(["piper","--model",voice,"--output_file",str(wav)],input=e["voz"]+"\n",text=True)
            with wave.open(str(wav)) as a:
                dur=a.getnframes()/a.getframerate()
            if not 1<dur<35: raise ValueError("Duración de narración anómala")
            # Movimiento suave, sin introducir otras fuentes visuales.
            frames=math.ceil((dur+.35)*25)
            cmd(["ffmpeg","-v","error","-y","-i",str(png),"-i",str(wav),"-vf",
                 f"scale={w*2}:{h*2},zoompan=z='1+0.00006*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={w}x{h}:fps=25",
                 "-af","apad=pad_dur=0.35,loudnorm=I=-16:LRA=11:TP=-1.5",
                 "-t",f"{dur+.35:.3f}","-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-ar","48000","-ac","1","-threads","2",str(clip)])
            clips.append(clip)
            evidencias.append({"escena":i,"imagen_sha256":hashlib.sha256(png.read_bytes()).hexdigest(),"voz":e["voz"],"origen":"dibujo_original_programatico","detecciones":detecciones})
            if i==0: Image.open(png).convert("RGB").save(out/"miniatura.jpg",quality=88)
        lista=p/"concat.txt"
        lista.write_text("".join(f"file '{x.name}'\n" for x in clips))
        cmd(["ffmpeg","-v","error","-y","-f","concat","-safe","1","-i",str(lista),"-c","copy","-movflags","+faststart",str(video)])
    if len({x["imagen_sha256"] for x in evidencias})!=len(escenas): raise RuntimeError("Escenas repetidas")
    # El informe describe su alcance real: fuentes vectoriales, no certificación humana.
    report={"estado":"borrador_pendiente_revision_humana","origen":"ilustraciones_originales_propias","fuentes":t["fuentes"],"escenas":evidencias,"video_sha256":hashlib.sha256(video.read_bytes()).hexdigest(),"publicacion_publica_automatica":False,"detector_alcance":"cada ilustracion original antes de animar; no es auditoria semantica humana"}
    (out/"informe_borrador_ilustrado.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    descripcion="BORRADOR PRIVADO PENDIENTE DE REVISIÓN HUMANA. NO PROGRAMAR NI PUBLICAR.\n"+("Ilustraciones originales; no es gameplay ni imágenes oficiales del juego." if canal=="pixel_feroz" else "Previa: no acredita anuncios que todavía no se han producido.")+"\n\n"+t["titulo"]+"\n\nFuentes consultadas el 29 de diciembre de 2026:\n"+"\n".join(t["fuentes"])+"\n"
    titulo=("[REVISIÓN] "+t["titulo"])[:100]
    if canal=="pixel_feroz":
        plan={"tema_id":t["id"],"titulo_propuesto":titulo,"formato":fmt,"estado":"BORRADOR_PENDIENTE_REVISION","publicacion_automatica":False,"revision_pendiente":True,"etiquetas":["Píxel Feroz","videojuegos","borrador ilustrado"],"fuentes":t["fuentes"],"tipo_material":t["tipo"]}
        (out/"plan.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2))
        (out/"descripcion.txt").write_text(descripcion)
    else:
        g=BASE/"guiones";g.mkdir(exist_ok=True)
        (g/"titulo.txt").write_text(titulo)
        (g/"descripcion.txt").write_text(descripcion)
        (g/"tema_actual.txt").write_text(t["titulo"])
        (g/"guion.txt").write_text(" ".join(e["voz"] for e in escenas))
    print("Borrador renderizado:",t["id"],flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--canal",choices=["pixel_feroz","alerta_binaria"],required=True)
    p.add_argument("--id",required=True)
    p.add_argument("--manifest",required=True,type=Path)
    p.add_argument("--voice",required=True)
    args=p.parse_args()
    m=json.loads(args.manifest.read_text())
    rows=[t for t in m["temas"] if t["id"]==args.id]
    if len(rows)!=1: raise ValueError("Tema inexistente o duplicado")
    t=rows[0]
    if t["publicacion_automatica"] is not False or t["revision_pendiente"] is not True or t["tipo"]!="ilustraciones_originales_propias":
        raise RuntimeError("Plan incompatible con revision privada")
    if t["formato"] not in ("short","largo") or not t["fuentes"] or not all(s.startswith("https://") for s in t["fuentes"]):
        raise ValueError("Formato o fuentes inválidos")
    if args.canal=="pixel_feroz":
        hist=json.loads((BASE/"historial_publicados.json").read_text())
        if any(x.get("tema_id")==t["id"] and x.get("formato")==t["formato"] and x.get("estado") in ("subido","publicado") for x in hist):
            raise RuntimeError("Ya existe en historial de produccion")
    else:
        hist=json.loads((BASE/"canales/alerta_binaria/historial_temas.json").read_text())
        if t["titulo"] in hist or t.get("tema_calendario") in hist:
            raise RuntimeError("Tema ya generado; no repetir")
    render(t,args.canal,args.voice)
if __name__=="__main__": main()
