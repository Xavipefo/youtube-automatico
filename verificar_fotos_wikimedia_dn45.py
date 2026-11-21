#!/usr/bin/env python3
"""Preflight DN-45.2: comprobar 3 imágenes de Commons sin consumir Qwen/TTS.

El informe y la hoja permiten revisión humana antes de lanzar el vídeo.
No crea MP4, no toca la descripción ni publica en YouTube.
"""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps, ImageFont

from montar_imagenes_dn45 import buscar_banco, MIN_FOTOS


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--tema",required=True)
    p.add_argument("--carpeta",default="videos/prueba_banco_dn45")
    a=p.parse_args()
    carpeta=Path(a.carpeta)
    carpeta.mkdir(parents=True,exist_ok=True)
    fotos,avisos=buscar_banco(a.tema,"",minimo=MIN_FOTOS)
    panel=Image.new(
        "RGB",(3*300,460*((len(fotos)+2)//3)),(10,21,32)
    )
    dib=ImageDraw.Draw(panel)
    informe=[]
    for i,foto in enumerate(fotos):
        ruta=carpeta/f"foto_{i+1:02}.jpg"
        foto["imagen"].save(ruta,"JPEG",quality=88,optimize=True)
        fila=i//3
        panel.paste(
            ImageOps.fit(foto["imagen"],(300,400)),
            (300*(i%3),460*fila)
        )
        dib.text((300*(i%3)+8,460*fila+413),
                 f"Foto {i+1}: {foto['atribucion']['titulo'][:28]}",
                 fill=(245,245,245))
        informe.append({
            "foto":ruta.name,"titulo":foto["atribucion"]["titulo"],
            "fuente":foto["atribucion"]["fuente"],
            "autor":foto["atribucion"]["autor"],
            "licencia":foto["atribucion"]["licencia"],
            "consulta":foto["consulta"]
        })
    panel.save(carpeta/"comparativa_fotos.jpg",quality=85)
    (carpeta/"informe.json").write_text(
        json.dumps({"tema":a.tema,"cantidad":len(fotos),
                    "fotos":informe,"avisos":avisos,
                    "revision_humana_pendiente":True},
                   ensure_ascii=False,indent=2)+"\n",
        encoding="utf-8"
    )
    print("PREPARACIÓN VISUAL DN-45.2: ",len(fotos),
          "fotos reales de Commons con licencia; verificar comparativa")
if __name__=="__main__":
    main()
