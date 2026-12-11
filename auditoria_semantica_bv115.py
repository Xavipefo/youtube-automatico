"""BV-115: auditoría semántica experimental por píxeles con SigLIP en CPU.

No valida licencias, verdad científica o escenas de gameplay. No bloquea
producción por puntuación sin calibración. Modelo fijado y safetensors.
"""
import math
MODELO="google/siglip-base-patch16-224"
REVISION="78005bda866f09e7de6e72746ec272d03d9793d1"
NEGATIVAS=("an unrelated advertisement","an unrelated movie poster","a generic abstract background","an unrelated sports event")

class Siglip:
    def __init__(self):
        import torch
        from transformers import AutoModel,AutoProcessor
        self.torch=torch
        torch.set_num_threads(2)
        self.processor=AutoProcessor.from_pretrained(MODELO,revision=REVISION,trust_remote_code=False)
        self.model=AutoModel.from_pretrained(MODELO,revision=REVISION,trust_remote_code=False,use_safetensors=True).eval()
        from cache_vision_bv127 import CacheVision
        self.cache=CacheVision(self._inferir)
    def __call__(self,imagen,etiquetas):
        return self.cache(imagen,etiquetas)
    def _inferir(self,imagen,etiquetas):
        entradas=self.processor(text=list(etiquetas),images=imagen.convert("RGB"),padding="max_length",truncation=True,return_tensors="pt")
        with self.torch.inference_mode():
            logits=self.model(**entradas).logits_per_image[0].tolist()
        return [float(x) for x in logits]

def revisar(imagen,positivas,scorer,negativas=NEGATIVAS):
    positivas=list(dict.fromkeys(x.strip() for x in positivas if isinstance(x,str) and x.strip()))[:6]
    negativas=list(dict.fromkeys(negativas))
    if not positivas or not negativas or set(positivas)&set(negativas):
        raise ValueError("Etiquetas visuales insuficientes o ambiguas")
    etiquetas=positivas+negativas
    puntuaciones=list(scorer(imagen,etiquetas))
    if len(puntuaciones)!=len(etiquetas) or not all(math.isfinite(x) for x in puntuaciones):
        raise ValueError("Puntuaciones visuales inválidas")
    p=max(puntuaciones[:len(positivas)])
    n=max(puntuaciones[len(positivas):])
    return {"modelo":MODELO,"revision":REVISION,"positivas":positivas,"negativas":negativas,
        "logits":dict(zip(etiquetas,[round(x,4) for x in puntuaciones])),
        "margen":round(p-n,4),"etiqueta_mejor":etiquetas[max(range(len(etiquetas)),key=lambda i:puntuaciones[i])],
        "aviso":"revisar" if p<=n else "coincidencia_orientativa",
        "certifica_contenido":False,"certifica_licencia":False,"revision_humana_pendiente":True}

def revisar_fotos(fotos,scorer):
    resultados=[]
    for f in fotos:
        if f.get("origen")=="generado_localmente":
            resultados.append({"titulo":f.get("titulo",""),"estado":"ilustracion_excluida_de_calibracion"})
            continue
        consulta=str(f.get("consulta","")).strip()
        if consulta.startswith("File:") or consulta.startswith("Category:"):
            consulta=consulta.split(":",1)[1].replace("_"," ").rsplit(".",1)[0]
        if not consulta:
            resultados.append({"titulo":f.get("titulo",""),"estado":"sin_etiqueta"})
            continue
        r=revisar(f["imagen"],[consulta],scorer)
        resultados.append({"titulo":f.get("titulo",""),**r})
    return resultados
