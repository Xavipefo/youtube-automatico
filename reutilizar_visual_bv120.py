"""BV-120: reutilizar fichas como candidatos, no como prueba de derechos.

Solo títulos exactos de Commons. Las imágenes se descargan y validan de nuevo
con el proveedor original. Duplicados exactos se excluyen antes del render;
similitud perceptual se informa, no se confunde con igualdad.
"""
import hashlib,json
from pathlib import Path
from PIL import ImageOps
from descubrimiento_openverse_bv118 import titulo_commons

CATALOGO=Path(__file__).resolve().parent/"banco_visual/catalogo.json"

def huella_exacta(imagen):
    im=ImageOps.exif_transpose(imagen).convert("RGB")
    return hashlib.sha256(str(im.size).encode()+im.tobytes()).hexdigest()

def distintas(fotos):
    vistas=set()
    salida=[]
    for f in fotos:
        h=huella_exacta(f["imagen"])
        if h in vistas:continue
        vistas.add(h)
        salida.append(f)
    return salida

def candidatos(canal,tema,planes,pertinente,catalogo=CATALOGO,limite=4):
    try:
        datos=json.loads(Path(catalogo).read_text(encoding="utf-8"))
        if datos.get("version")!="BV-116":return []
        fichas=datos["recursos"]
    except (OSError,ValueError,TypeError,KeyError):return []
    fichas=sorted((f for f in fichas if isinstance(f,dict) and f.get("canal")==canal),
        key=lambda f:(tema in f.get("temas",[]),f.get("verificado_utc","")),reverse=True)
    salida=[]
    vistos=set()
    for f in fichas:
        titulo=titulo_commons(f.get("fuente"))
        if not titulo or titulo in vistos:continue
        for _,pistas in planes:
            if pertinente(titulo,pistas):
                salida.append((titulo,pistas))
                vistos.add(titulo)
                break
        if len(salida)>=limite:break
    return salida

def exigir_distintas(fotos,minimo):
    n=len(distintas(fotos))
    if n<minimo:raise RuntimeError(f"BV-120: solo {n}/{minimo} imágenes distintas por píxeles")
    return n
