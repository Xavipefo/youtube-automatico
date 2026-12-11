"""BV-127: memoización acotada de inferencias, sin almacenar imágenes ni datos externos."""
from collections import OrderedDict
import hashlib
import math
from PIL import ImageOps

class CacheVision:
    def __init__(self,scorer,maximo=512):
        if not 1<=maximo<=2048:raise ValueError("Tamaño de caché inválido")
        self.scorer=scorer
        self.maximo=maximo
        self.datos=OrderedDict()
        self.aciertos=0
        self.fallos=0
    def __call__(self,imagen,etiquetas):
        rgb=ImageOps.exif_transpose(imagen).convert("RGB")
        h=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
        k=(h,tuple(etiquetas))
        if k in self.datos:
            self.aciertos+=1
            self.datos.move_to_end(k)
            return list(self.datos[k])
        self.fallos+=1
        valores=tuple(float(x) for x in self.scorer(rgb,etiquetas))
        if len(valores)!=len(etiquetas) or not all(math.isfinite(x) for x in valores):
            raise ValueError("Inferencia inválida; no se almacena")
        self.datos[k]=valores
        if len(self.datos)>self.maximo:self.datos.popitem(last=False)
        return list(valores)
    def estadisticas(self):
        return {"inferencias":self.fallos,"reutilizaciones":self.aciertos,"entradas":len(self.datos)}
