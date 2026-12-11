"""NAV-2026: recursos temáticos exactos y decoración original independiente.
No modifica ni atribuye erróneamente los archivos de los proveedores.
"""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

RUTA = Path(__file__).with_name("plan_navidad_21_27_2026.json")

def normal(texto):
    t = unicodedata.normalize("NFKD", str(texto).casefold())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in t if not unicodedata.combining(c))))

@lru_cache(maxsize=1)
def plan():
    return json.loads(RUTA.read_text(encoding="utf-8"))

def perfil(canal, tema):
    return plan()["visual"].get(canal, {}).get(normal(tema))

def categoria_alerta(tema):
    p = perfil("alerta_binaria", tema)
    return p["categoria"] if p else None

def consultas(canal, tema):
    p = perfil(canal, tema)
    return [(q, tuple(p["pistas"])) for q in p["consultas"]] if p else []

def es_navidad(tema):
    n = normal(tema)
    return any(s["navidad"] and normal(s["tema"]) == n for s in plan()["slots"])

def decorar(imagen, tema):
    """Pequeños motivos propios de Navidad en los márgenes de la composición.
    No son fotografías ni evidencia científica; el recurso acreditado se mantiene.
    """
    if not es_navidad(tema):
        return imagen
    from PIL import Image, ImageDraw
    from math import cos, sin, pi
    w, h = imagen.size
    capa = Image.new("RGBA", (w,h), (0,0,0,0))
    d = ImageDraw.Draw(capa)
    r = max(3, round(min(w,h)*.011))
    # Guirnalda discreta en el borde superior y dos ramas en las esquinas.
    colores = [(255,207,102,220),(232,88,84,220),(99,219,160,220)]
    for i in range(9):
        x = round(w*(.56+.047*i))
        y = round(h*.014 + r*(i%2))
        d.line((x-r*2,y-r,x+r*2,y-r),fill=(44,132,88,205),width=max(2,r//3))
        d.ellipse((x-r,y,x+r,y+2*r),fill=colores[i%3])
    for cx,cy in [(round(w*.975),round(h*.15)),(round(w*.026),round(h*.25))]:
        for ang in (0,pi/3,2*pi/3):
            dx,dy=r*1.6*cos(ang),r*1.6*sin(ang)
            d.line((cx-dx,cy-dy,cx+dx,cy+dy),fill=(234,247,255,190),width=max(1,r//4))
    return Image.alpha_composite(imagen.convert("RGBA"),capa).convert(imagen.mode)
