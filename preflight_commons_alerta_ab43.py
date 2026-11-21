#!/usr/bin/env python3
"""AB-43: comprobar fotos reales de Wikimedia sin modelo ni publicación.

Se detiene si no encuentra cuatro fotografías genuinas y con licencia.
Archiva una comparativa con títulos y enlaces para revisión humana.
"""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

from imagenes_tematicas_alerta_ab42 import tema_categoria
from imagenes_commons_alerta_ab43 import obtener


def preflight(tema, carpeta):
    carpeta=Path(carpeta)
    carpeta.mkdir(parents=True,exist_ok=True)
    categoria=tema_categoria(tema)
    fotos,avisos=obtener(tema,categoria)
    h=420
    hoja=Image.new("RGB",(3*300,h*((len(fotos)+2)//3)),"#08192c")
    d=ImageDraw.Draw(hoja)
    metas=[]
    for i,f in enumerate(fotos):
        ruta=carpeta/f"foto_{i+1:02}.jpg"
        f["imagen"].save(ruta,"JPEG",quality=84,optimize=True)
        x,y=(i%3)*300,(i//3)*h
        hoja.paste(ImageOps.fit(f["imagen"],(300,365)),(x,y))
        d.text((x+7,y+372),"FOTO "+str(i+1)+" · "+f["titulo"][:37],
               fill="white")
        metas.append({
            "archivo":ruta.name,"titulo":f["titulo"],
            "autor":f["autor"],"fuente":f["fuente"],
            "licencia":f["licencia"],"licencia_url":f["licencia_url"],
            "consulta":f["consulta"],"categoria":categoria,
        })
    hoja.save(carpeta/"comparativa.jpg",quality=87,optimize=True)
    informe={"tema":tema,"categoria":categoria,"fotos":metas,"avisos":avisos,
             "total":len(fotos),"revision_humana_pendiente":True,
             "notas":"Fotos ilustrativas; no prueban fraudes ni hechos narrados"}
    (carpeta/"informe.json").write_text(
        json.dumps(informe,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("AB-43 PREFLIGHT:",len(fotos),"fotos Commons verificadas",flush=True)
    return informe


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--tema",required=True)
    parser.add_argument("--carpeta",default="videos/preflight_ab43")
    a=parser.parse_args()
    preflight(a.tema,a.carpeta)


if __name__=="__main__":
    main()
