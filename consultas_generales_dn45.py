#!/usr/bin/env python3
"""DN-45.1: traducción temática SIN IA de un término científico a inglés.

Solo se consulta el título de un artículo relacionado en Wikipedia en
español y su enlace interlingüístico a Wikipedia en inglés. Un tema sin
traducción no se reemplaza por uno genérico: se bloquea la búsqueda.
Se identifica el proyecto mediante User-Agent y se realiza como máximo
una consulta, sin reintentos, por vídeo.
"""
import json
import re
import urllib.parse
import urllib.request
import unicodedata
from functools import lru_cache

AGENTE = (
    "DatoNebular-DN45/1.0 (Proyecto educativo; "
    "https://github.com/Xavipefo/youtube-automatico)"
)
STOP = frozenset((
    "como", "qué", "que", "por", "se", "de", "del", "en", "el", "la",
    "las", "los", "un", "una", "unos", "unas", "al", "su", "sus", "y",
    "estudian", "estudia", "funciona", "funcionan", "forman", "forma",
    "aparecen", "aparece", "sorprendente", "sorprendentes", "tiene",
    "tienen", "sobre", "hacer", "funcionamiento", "consiguen", "pueden",
    "ocurre", "ocurren", "es", "son", "porque", "para", "cuando",
))


def n(texto):
    t=unicodedata.normalize("NFKD",str(texto).casefold())
    return re.sub(r"[^a-z0-9]+"," ","".join(
        c for c in t if not unicodedata.combining(c)
    )).strip()


def asunto(tema):
    """Extraer el sustantivo sin arrastrar 'cómo se estudia' a la búsqueda."""
    texto=str(tema).strip()
    reglas=(
        r"^C[oó]mo se (?:estudian|estudia|forman|forma|producen|produce) ",
        r"^C[oó]mo (?:funcionan|funciona|se alimentan|sobreviven|crecen) ",
        r"^Qu[eé] (?:tienen|tiene) de sorprendente ",
        r"^Por qu[eé] (?:aparecen|aparece|se forman|ocurren) ",
        r"^Qu[eé] (?:son|es) ",
        r"^C[oó]mo ",
    )
    for reg in reglas:
        texto=re.sub(reg,"",texto,flags=re.I)
    texto=re.sub(r"^(?:los|las|el|la|un|una|unos|unas)\s+","",texto,flags=re.I)
    tokens=[p for p in texto.split() if n(p) not in STOP]
    return " ".join(tokens[:4]).strip(" ?!.")


@lru_cache(maxsize=128)
def wikipedia_en(tema):
    termino=asunto(tema)
    if not termino:
        return None
    params=urllib.parse.urlencode({
        "action":"query","generator":"search",
        "gsrsearch":termino,"gsrnamespace":"0","gsrlimit":"5",
        "prop":"langlinks","lllang":"en","lllimit":"1",
        "format":"json","formatversion":"2",
    })
    url="https://es.wikipedia.org/w/api.php?"+params
    try:
        req=urllib.request.Request(
            url,headers={"User-Agent":AGENTE,"Accept":"application/json"}
        )
        with urllib.request.urlopen(req,timeout=12) as response:
            if urllib.parse.urlsplit(response.geturl()).hostname!="es.wikipedia.org":
                return None
            data=json.loads(response.read(500_000))
    except (OSError,TimeoutError,ValueError,json.JSONDecodeError):
        return None
    def raiz(token):
        if len(token)>=6 and token.endswith("es"):
            return token[:-2]
        if len(token)>=5 and token.endswith("s"):
            return token[:-1]
        return token
    candidatas=[]
    consulta={raiz(x) for x in n(termino).split()}
    for pagina in data.get("query",{}).get("pages",[]):
        es=n(pagina.get("title",""))
        en=next((
            v.get("title","") for v in pagina.get("langlinks",[])
            if v.get("lang")=="en"
        ),"")
        en=re.sub(r"\s+\([^)]{1,65}\)$","",en)
        # Evitar títulos interwiki no relacionados o páginas de personas.
        en=" ".join(re.findall(r"[A-Za-z0-9\-]+",en))[:65]
        if not en or len(en)<3:continue
        coincidencia=len(consulta & {raiz(x) for x in es.split()})
        if coincidencia<1:continue
        candidatas.append((coincidencia,len(es),en))
    if not candidatas:
        return None
    candidatas.sort(key=lambda x:(-x[0],x[1],x[2]))
    return candidatas[0][-1]


def consultas_genericas(tema, traducir=wikipedia_en):
    """Búsquedas diferentes del mismo concepto, no 'science' ni 'ocean'."""
    titulo=traducir(tema)
    if not titulo:
        return []
    terminos=[t.lower() for t in titulo.split() if len(t)>=4 and
              t.lower() not in ("system","effect","science","theory",
                                "study","research","model")]
    if not terminos:
        return []
    # Se comprueba al menos un término distintivo en el título del
    # archivo real; no solo en la consulta enviada a Wikimedia.
    pista=sorted(terminos,key=len,reverse=True)[0]
    consultas=(
        titulo,
        titulo+" photograph",
        titulo+" research",
        titulo+" laboratory",
        titulo+" scientific",
        titulo+" experiment",
        titulo+" microscope",
        titulo+" close up",
        titulo+" photo",
    )
    return [(q,(pista,)) for q in consultas]
