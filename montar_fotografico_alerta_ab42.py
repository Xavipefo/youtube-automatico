#!/usr/bin/env python3
"""AB-42: foto real como protagonista, con/sin minijuego según ensayo.

Preserva voz Piper y guion. Dos formatos:
 A: imagen relacionada en mitad superior + minijuego original abajo
 B: imagen relacionada a pantalla completa, sin minijuego
No se sustituyen imágenes por tarjetas genéricas ni se crean falsas
capturas de bancos, avisos oficiales o supuestas víctimas.
"""
import argparse
import json
import math
import os
import re
import subprocess
import tempfile
import wave
from datetime import datetime,timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from imagenes_tematicas_alerta_ab42 import seleccionar
from minijuego import Minijuego
from mejorar_short_alerta import leer_audio, construir_subtitulos
import portadas_neon_alerta_ab41 as neon

ROOT=Path(__file__).resolve().parent
VIDEOS=ROOT/"videos"
GUIONES=ROOT/"guiones"
AUDIO=ROOT/"audio/narracion.wav"
VIDEO=VIDEOS/"short.mp4"
INFO=VIDEOS/"experimento_ab42.json"
FOTOS=VIDEOS/"fotos_alerta_ab42"
FPS=20
W,H=540,960
ALTURA_JUEGO=480
CAMBIO=2.65


def _fuente(t):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ):
        try: return ImageFont.truetype(p,t)
        except OSError: pass
    return ImageFont.load_default()


def _dividir(draw,texto,font,ancho):
    partes=[]
    linea=""
    for palabra in str(texto).split():
        posible=(linea+" "+palabra).strip()
        if linea and draw.textbbox((0,0),posible,font=font)[2]>ancho:
            partes.append(linea)
            linea=palabra
        else: linea=posible
    if linea:partes.append(linea)
    return partes


def _fondo(imagen,frame_n,con_juego):
    height=ALTURA_JUEGO if con_juego else H
    # Zoom/paneo suave, sin perder contraste del sujeto principal.
    zoom=1.04+0.006*(frame_n%8)
    iw,ih=int(W*zoom),int(height*zoom)
    src=ImageOps.fit(
        imagen,(iw,ih),
        method=Image.Resampling.LANCZOS,
        centering=(0.47+0.02*(frame_n%3),0.48)
    )
    x=max(0,(src.width-W)//2)
    y=max(0,(src.height-height)//2)
    return src.crop((x,y,x+W,y+height)).convert("RGB")



def tema_de_permisos(tema):
    """AB-53: tutorial específico de permisos de aplicaciones."""
    import unicodedata
    t=unicodedata.normalize("NFKD",str(tema).casefold())
    t="".join(c for c in t if not unicodedata.combining(c))
    return "permis" in t and "aplicacion" in t


def dibujar_esquema_permisos(dibujo,alto,progreso):
    """Panel ORIGINAL y expresamente ilustrativo, nunca captura de Android/iOS."""
    if not .16 <= progreso <= .82:
        return False
    reducido=alto<=480
    y0=85 if reducido else 135
    y1=244 if reducido else 515
    dibujo.rounded_rectangle(
        (26,y0,W-26,y1),radius=18,
        fill=(4,23,36,236),outline=(80,235,225,240),width=3
    )
    dibujo.text((44,y0+11),"ESQUEMA ILUSTRATIVO",
                font=_fuente(18 if reducido else 25),fill="#8AF5E7")
    pasos=("1. AJUSTES", "2. APLICACIONES", "3. PERMISOS")
    y=y0+(42 if reducido else 70)
    paso=30 if reducido else 58
    for texto in pasos:
        dibujo.text((48,y),texto,font=_fuente(21 if reducido else 34),
                    fill="#FFFFFF")
        y+=paso
    if not reducido:
        dibujo.text((48,y+10),"Cámara · Micrófono · Ubicación",
                    font=_fuente(26),fill="#D8F2F7")
        dibujo.text((48,y+55),"Revisa y limita accesos innecesarios",
                    font=_fuente(23),fill="#8AF5E7")
    return True



def tema_remitente_correo(tema):
    """AB-60: tema de correo donde la pantalla debe enseñar el remitente."""
    import unicodedata
    t=unicodedata.normalize("NFKD",str(tema).casefold())
    t="".join(c for c in t if not unicodedata.combining(c))
    return "correo" in t and any(
        p in t for p in ("remitente","phishing","suplanta","sospechoso")
    )


def dibujar_esquema_remitente(dibujo,alto,progreso):
    """Ejemplo de email ORIGINAL con dominio .invalid reservado, nunca real."""
    if not .14 <= progreso <= .88:
        return False
    reducido=alto<=480
    y0=75 if reducido else 137
    y1=290 if reducido else 548
    dibujo.rounded_rectangle((25,y0,W-25,y1),radius=18,
        fill=(7,26,41,240),outline=(87,238,226,255),width=3)
    dibujo.text((43,y0+11),"EJEMPLO ILUSTRATIVO",
        font=_fuente(17 if reducido else 25),fill="#78F5E2")
    contenido=(
        ("DE:", "avisos@servicio.invalid"),
        ("REVISA", "EL DOMINIO"),
        ("VERIFICA", "POR OTRA VÍA"),
    )
    y=y0+(44 if reducido else 76)
    paso=48 if reducido else 84
    for clave,valor in contenido:
        dibujo.text((43,y),clave,font=_fuente(17 if reducido else 24),
                    fill="#78F5E2")
        dibujo.text((43,y+(19 if reducido else 32)),valor,
                    font=_fuente(19 if reducido else 29),fill="#FFFFFF")
        y+=paso
    return True


def _render_capa(imagen,tema,frase,progreso,con_juego,juego=None,tiempo=0):
    alto=ALTURA_JUEGO if con_juego else H
    pantalla=Image.new("RGB",(W,H),"#061826")
    pantalla.paste(imagen,(0,0))
    if con_juego:
        if juego is None:
            raise ValueError("Falta objeto minijuego en la variante A")
        inferior=juego.dibujar(tiempo)
        if inferior.size!=(W,ALTURA_JUEGO):
            raise RuntimeError("El minijuego ha cambiado de dimensiones")
        pantalla.paste(inferior,(0,ALTURA_JUEGO))
    rgba=pantalla.convert("RGBA")
    velo=Image.new("RGBA",(W,H),(0,0,0,0))
    d=ImageDraw.Draw(velo)
    if tema_de_permisos(tema):
        dibujar_esquema_permisos(d,alto,progreso)
    if tema_remitente_correo(tema):
        dibujar_esquema_remitente(d,alto,progreso)
    if not con_juego and not tema_de_permisos(tema) and not tema_remitente_correo(tema):
        from recreaciones_ab82 import dibujar
        dibujar(d,W,alto,tema,frase,_fuente)
    # Barra de canal y sombreado de subtítulos sobre fotografía.
    d.rounded_rectangle((17,14,218,54),radius=14,
                        fill=(4,15,30,220),outline=(30,226,233,255),width=2)
    d.text((27,24),"ALERTA BINARIA",font=_fuente(18),fill="#FFFFFF")
    y_inferior=alto-18
    for y in range(max(50,alto-270),alto):
        opacidad=int(190*(y-(alto-270))/270)
        d.line((0,y,W,y),fill=(1,9,24,max(0,min(220,opacidad))))
    texto=str(frase).strip()
    for tam in (29,27,25,23,21):
        f=_fuente(tam)
        lineas=_dividir(d,texto,f,W-57)
        if len(lineas)<=4:break
    paso=int(tam*1.34)
    y0=max(92,alto-80-paso*len(lineas))
    for linea in lineas[:4]:
        d.text((W//2,y0),linea,font=f,anchor="mt",fill="white",
               stroke_width=3,stroke_fill="#061524")
        y0+=paso
    if con_juego:
        d.rectangle((0,ALTURA_JUEGO-4,W,ALTURA_JUEGO+4),
                    fill=(48,223,236,255))
    barra=int((W-44)*max(0.,min(1.,progreso)))
    d.rounded_rectangle((22,alto-18,W-22,alto-11),
                        radius=3,fill=(20,64,78,210))
    d.rounded_rectangle((22,alto-18,22+max(2,barra),alto-11),
                        radius=3,fill=(48,231,238,255))
    from visuales_navidad_2026 import decorar
    return decorar(Image.alpha_composite(rgba,velo).convert("RGB"), tema)


def seleccionar_plano(fotos,frase,anterior,usos):
    from relevancia_escenas_dn50 import medir
    valores=[]
    for j,f in enumerate(fotos):
        puntuacion=medir(frase,f["titulo"],f["consulta"],f.get("evidencia_semantica",""))["puntuacion"]
        valores.append((puntuacion-5*usos[j]-(100 if j==anterior else 0),-usos[j],-j,j))
    return max(valores)[-1]


def montar(tema,guion,duracion,con_juego,fotos):
    if duracion<8 or duracion>180:
        raise ValueError("Narración demasiado corta o larga")
    if len({f["id"] for f in fotos})<4:
        raise RuntimeError("AB-42: faltan fotografías temáticas diferentes")
    if not AUDIO.is_file():
        raise FileNotFoundError(str(AUDIO))
    dur_wav,pausas=leer_audio(AUDIO)
    if abs(dur_wav-duracion)>.25:
        raise RuntimeError("La duración del WAV no coincide")
    subtitulos=construir_subtitulos(guion,duracion,pausas)
    if not subtitulos:
        raise RuntimeError("Sin subtítulos")
    plan=[]
    n=max(1,math.ceil(duracion/CAMBIO))
    usos=[0]*len(fotos)
    anterior=-1
    for i in range(n):
        inicio=i*CAMBIO
        texto=next((fr for a,b,fr in subtitulos if a<=inicio<b),subtitulos[-1][2])
        j=seleccionar_plano(fotos,texto,anterior,usos)
        plan.append({
            "inicio":round(inicio,3),
            "duracion":round(min(CAMBIO,duracion-inicio),3),
            "tipo":"foto",
            "fuente":fotos[j]["fuente"],
            "titulo":fotos[j]["titulo"],
            "autor":fotos[j]["autor"],
            "licencia":fotos[j]["licencia"],
            "licencia_url":fotos[j]["licencia_url"],
            "concepto":fotos[j]["categoria"],
            "frase":texto,
            "archivo":fotos[j]["archivo"],
            "indice_foto":j,
        })
        usos[j]+=1
        anterior=j
    cache={
        j:[_fondo(fotos[j]["imagen"],k,con_juego) for k in range(8)]
        for j in set(x["indice_foto"] for x in plan)
    }
    juego=Minijuego(duracion) if con_juego else None
    comando=[
        "ffmpeg","-nostdin","-y","-hide_banner","-loglevel","error",
        "-f","rawvideo","-vcodec","rawvideo","-pix_fmt","rgb24",
        "-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i",str(AUDIO),"-map","0:v:0","-map","1:a:0",
        "-c:v","libx264","-preset","veryfast","-crf","22",
        "-pix_fmt","yuv420p","-c:a","aac","-b:a","128k",
        "-t",str(round(duracion,3)),"-movflags","+faststart",str(VIDEO)
    ]
    proc=subprocess.Popen(comando,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        s=0
        total=math.ceil(duracion*FPS)
        for frame in range(total):
            t=frame/FPS
            while s+1<len(subtitulos) and t>=subtitulos[s][1]:
                s+=1
            k=min(n-1,int(t/CAMBIO))
            foto=plan[k]["indice_foto"]
            fase=max(0,min(.999,(t-plan[k]["inicio"])/CAMBIO))
            variante=min(7,int(fase*8))
            img=_render_capa(
                cache[foto][variante],tema,subtitulos[s][2],
                t/max(duracion,.001),con_juego,juego,t
            )
            proc.stdin.write(img.tobytes())
        proc.stdin.close()
        err=proc.stderr.read().decode("utf-8","replace")
        rc=proc.wait(timeout=150)
        if rc:
            raise RuntimeError("FFmpeg error AB-42: "+err[-850:])
    except Exception:
        if proc.poll() is None:proc.kill()
        proc.wait()
        VIDEO.unlink(missing_ok=True)
        raise
    finally:
        if proc.stdin and not proc.stdin.closed:proc.stdin.close()
        if proc.stderr:proc.stderr.close()
    if not VIDEO.is_file() or VIDEO.stat().st_size<30000:
        raise RuntimeError("AB-42: MP4 incompleto")
    return plan,subtitulos


def miniaturas(tema,fotos):
    # Reemplazar variantes A/B/C por tres fotos diferentes. 
    # La miniatura original ya ha pasado auditoría AB-34.6 antes de montar.
    datos=json.loads(
        (VIDEOS/"informe_miniatura_alerta.json").read_text(encoding="utf-8")
    )
    principal=str(datos.get("miniatura_principal") or tema)
    apoyo=str(datos.get("miniatura_apoyo") or "")
    cat=str(datos.get("categoria") or "seguridad")
    rutas=[
        VIDEOS/"miniatura.jpg",
        VIDEOS/"miniatura_alternativa_2.jpg",
        VIDEOS/"miniatura_alternativa_3.jpg",
    ]
    for i,ruta in enumerate(rutas):
        img=neon.variante(
            fotos[i]["imagen"],principal if i!=2 else (apoyo or principal),
            apoyo if i!=2 else principal,cat,i%2
        )
        from visuales_navidad_2026 import decorar
        decorar(img, tema).save(ruta,"JPEG",quality=88,optimize=True)
    hoja=Image.new("RGB",(750,520),"#071422")
    d=ImageDraw.Draw(hoja)
    for i,ruta in enumerate(rutas):
        with Image.open(ruta) as im:
            hoja.paste(ImageOps.fit(im,(230,408)),(15+245*i,62))
        d.text((22+245*i,20),"OPCIÓN "+"ABC"[i],
               font=_fuente(24),fill="white")
    hoja.save(VIDEOS/"comparativa_portadas_ab41.jpg","JPEG",quality=84)
    (VIDEOS/"informe_portadas_ab41.json").write_text(json.dumps({
        "canal":"alerta_binaria","version":"AB-42",
        "tema":tema,"variantes":["A","B","C"],
        "fotografias":[f["fuente"] for f in fotos[:3]],
        "privacidad":"sin cambios","experimento_titulos":False,
        "revision_humana_pendiente":True
    },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def producir():
    if os.getenv("CANAL","alerta_binaria")!="alerta_binaria":
        raise RuntimeError("AB-42 no puede usarse en otros canales")
    datos=json.loads(INFO.read_text(encoding="utf-8"))
    if datos.get("version")!="AB-42":
        raise RuntimeError("Falta asignación del experimento")
    con_juego=bool(datos["minijuego"])
    tema=(GUIONES/"tema_actual.txt").read_text(encoding="utf-8").strip()
    guion=(GUIONES/"guion.txt").read_text(encoding="utf-8").strip()
    descripcion=GUIONES/"descripcion.txt"
    if not tema or not guion or not descripcion.is_file():
        raise RuntimeError("Faltan tema, guion o descripción")
    with wave.open(str(AUDIO),"rb") as wf:
        duracion=wf.getnframes()/wf.getframerate()
    if os.getenv("AB_PREFLIGHT_TEMA"):
        from preflight_visual_ab80 import cargar
        fotos,avisos=cargar(tema)
    else:
        fotos,avisos=seleccionar(tema)
    VIDEOS.mkdir(parents=True,exist_ok=True)
    FOTOS.mkdir(parents=True,exist_ok=True)
    for i,f in enumerate(fotos):
        ruta=FOTOS/f"foto_{i+1:02}.jpg"
        f["imagen"].save(ruta,"JPEG",quality=86,optimize=True)
        f["archivo"]=str(ruta.relative_to(ROOT))
    plan,subtitulos=montar(tema,guion,duracion,con_juego,fotos)
    from mapa_narracion_seguridad import guardar_mapa
    guardar_mapa(VIDEO, subtitulos, VIDEOS/"mapa_narracion_seguridad.json")
    # Créditos Wikimedia en formato original AB-8, sin ocultar autor,
    # licencia y fuente. PD y CC BY permitidas; nada de CC BY-SA.
    bloques=[]
    for f in fotos:
        if f.get("proveedor")=="commons":
            bloques.append(
                "Archivo: "+f["titulo"]+"\n"
                "Autor: "+f["autor"]+"\n"
                "Licencia: "+f["licencia"]+"\n"
                "Licencia URL: "+f.get("licencia_url","")+"\n"
                "Fuente: "+f["fuente"]
            )
        else:
            bloques.append(f"Pexels — {f['autor']}: {f['fuente']}")
    creditos="\n\n".join(bloques)+"\n"
    (VIDEOS/"creditos.txt").write_text(creditos,encoding="utf-8")
    desc=descripcion.read_text(encoding="utf-8").strip()
    desc+="\n\nFotografías ilustrativas (ver autor, licencia y fuente):\n"+creditos
    if len(desc)>5000:
        raise RuntimeError("AB-42: descripción excede límite de YouTube")
    descripcion.write_text(desc+"\n",encoding="utf-8")
    meta=[
        {k:v for k,v in f.items() if k!="imagen"}
        for f in fotos
    ]
    informe={
        "canal":"alerta_binaria","fase":"AB-42","tema":tema,
        "fecha_utc":datetime.now(timezone.utc).isoformat(),
        "escenas":[{k:v for k,v in p.items() if k!="indice_foto"}
                  for p in plan],
        "clips":0,"fotos":len(plan),"animaciones":0,
        "fotografias_unicas":len(fotos),
        "cobertura_fotografica":1.0,
        "variante_minijuego":datos["variante"],
        "minijuego":con_juego,
        "fotos_banco":meta,"avisos":avisos,
        "subtitulos_y_minijuego":"subtitulos y minijuego" if con_juego else "solo subtitulos",
        "sincronizacion":"estimada_por_pausas_Piper",
        "recursos_externos_nuevos":len(fotos),
        "revision_humana_obligatoria":True,
        "esquema_permisos_original":tema_de_permisos(tema),
        "esquema_remitente_original":tema_remitente_correo(tema),
    }
    (VIDEOS/"informe_visuales_alerta.json").write_text(
        json.dumps(informe,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"
    )
    informe_presentacion={
        "canal":"alerta_binaria","fase":"AB-42",
        "tema":tema,"video":"videos/short.mp4",
        "fecha_utc":datetime.now(timezone.utc).isoformat(),
        "duracion_s":round(duracion,3),
        "gancho":{"texto":" ".join(guion.split()[:9]),
                  "duracion_s":min(2.4,duracion)},
        "subtitulos":{"bloques":len(subtitulos),
                      "sincronizacion_exacta":False,
                      "metodo":"Piper_pausas_y_palabras"},
        "zona_minijuego":"y480..960" if con_juego else "sin minijuego",
        "variante_minijuego":datos["variante"],
        "exportacion":{"codec":"libx264","resolucion":"540x960",
                       "audio":"AAC"},
        "privacidad_modificada":False
    }
    (VIDEOS/"informe_presentacion_alerta.json").write_text(
        json.dumps(informe_presentacion,ensure_ascii=False,indent=2)+"\n",
        encoding="utf-8"
    )
    datos["tema"]=tema
    datos["duracion_s"]=round(duracion,3)
    datos["fotografias_unicas"]=len(fotos)
    datos["escenas"]=len(plan)
    datos["mp4"]="videos/short.mp4"
    INFO.write_text(json.dumps(datos,ensure_ascii=False,indent=2)+"\n",
                    encoding="utf-8")
    miniaturas(tema,fotos)
    print("AB-42: vídeo real",round(duracion,2),"segundos,",
          len(fotos),"fotos,",len(plan),"planos.",
          datos["variante"],"auditoría pendiente",flush=True)
    return informe


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--canal",choices=("alerta_binaria",),required=True)
    p.parse_args()
    producir()


if __name__=="__main__":
    main()
