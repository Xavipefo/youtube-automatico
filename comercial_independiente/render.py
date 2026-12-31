"""Offline draft renderer. Never uploads or certifies content."""
import hashlib
import os
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
from plan import plan, require

def run(*args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def asset(root, item):
    p = (root / item["file"]).resolve()
    require(p.is_relative_to(root.resolve()) and p.is_file(), "Recurso fuera del banco")
    require(hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"], "Hash incorrecto")
    with Image.open(p) as im:
        require(im.format in ("JPEG","PNG","WEBP") and im.width * im.height <= 24000000, "Imagen inválida")
        im.verify()
    return p

def render(c, root, out):
    p = plan(c)
    require(c.get("render_authorized") is True, "Render no autorizado")
    require(len(c["scene_assets"]) == len(p["scenes"]), "Faltan imágenes de escenas")
    paths = []
    for scene, item in zip(p["scenes"], c["scene_assets"]):
        require(item["approved"] is True and bool(item["rights_ref"]) and item["reviewed"] is True, "Revisión visual pendiente")
        if scene["type"] in ("product","cta"):
            require(item["brand"] == c["brand"] and item["source"] == scene["visual"], "Imagen de producto incorrecta")
            require(any(a["source"] == item["source"] and a["rights_ref"] == item["rights_ref"] for a in c["assets"]), "Recurso no registrado")
        paths.append(asset(root,item))
    out.mkdir(parents=True, exist_ok=False)
    w,h = (1080,1920) if c["format"] == "short" else (1280,720)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    colors = {"AB":"#0b263e","PF":"#391452","DN":"#172343"}
    def frame(src, text, dest, product=False):
        im = Image.new("RGB",(w,h),colors[c["channel"]])
        with Image.open(src) as raw:
            pic=ImageOps.contain(raw.convert("RGB"),(w-120,h-540 if c["format"]=="short" else h-230))
        im.paste(pic,((w-pic.width)//2,(h-220-pic.height)//2))
        d=ImageDraw.Draw(im)
        d.text((60,100 if c["format"]=="short" else 20),"PUBLICIDAD · AFILIACIÓN",font=font,fill="white")
        words=text.split(); lines=[]; line=""
        for word in words:
            candidate=(line+" "+word).strip()
            if d.textlength(candidate,font=font)>w-160 and line:
                lines.append(line); line=word
            else: line=candidate
        lines.append(line)
        require(len(lines)<=4,"Texto de escena demasiado largo")
        d.multiline_text((60,h-420 if c["format"]=="short" else h-180),"\n".join(lines),font=font,fill="white",spacing=4)
        im.save(dest)
    def stamp(t):
        ms=round(t*1000); return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td); clips=[]; subs=[]; elapsed=0
        for i,(scene,src) in enumerate(zip(p["scenes"],paths)):
            png=tmp/f"{i}.png"; wav=tmp/f"{i}.wav"; mp4=tmp/f"{i}.mp4"
            frame(src,scene["narration"],png,scene["type"] in ("product","cta"))
            if c.get("voice_model"):
                model = Path(c["voice_model"])
                require(model.is_file() and Path(str(model)+".json").is_file(), "Modelo Piper incompleto")
                subprocess.run(["piper","--model",str(model),"--output_file",str(wav)],input=scene["narration"],text=True,check=True,timeout=180)
            else:
                require(c.get("test_fixture") is True, "Voz profesional obligatoria")
                run("espeak-ng","-v","es","-s","155","-w",str(wav),"--",scene["narration"])
            duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(wav)]))
            require(duration>0,"Audio vacío")
            vf = "null" if scene["type"] in ("product","cta") else f"scale={w*2}:{h*2},zoompan=z='min(1.035,1+on*0.00015)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={w}x{h}:fps=25"
            run("ffmpeg","-v","error","-loop","1","-framerate","25","-i",str(png),"-i",str(wav),"-vf",vf,"-c:v","libx264","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","2","-shortest",str(mp4))
            actual=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(mp4)]))
            subs.append(f"{i+1}\n{stamp(elapsed)} --> {stamp(elapsed+actual)}\n{scene['narration']}\n")
            elapsed+=actual; clips.append(f"file '{mp4.name}'")
        require(elapsed <= (180 if c["format"]=="short" else 1800),"Duración excesiva")
        (tmp/"concat.txt").write_text("\n".join(clips))
        run("ffmpeg","-v","error","-f","concat","-safe","1","-i",str(tmp/"concat.txt"),"-c","copy","-movflags","+faststart",str(out/"draft.mp4"))
    frame(paths[-2],c["topic"],out/"thumbnail.png")
    (out/"subtitles.srt").write_text("\n".join(subs),encoding="utf-8")
    (out/"description.txt").write_text(p["description"],encoding="utf-8")
    (out/"plan.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf-8")
    report={"status":"QUARANTINE","publish":False,"duration":elapsed,"pending":["real frame nudity analysis","semantic audiovisual analysis","voice quality","human review","signed release report"],"sha256":{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir()}}
    (out/"report.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":
    render(json.loads(Path(sys.argv[1]).read_text()),Path(sys.argv[2]),Path(sys.argv[3]).resolve())
