"""BV-118: Openverse como índice alternativo de descubrimiento.

No descarga imágenes arbitrarias ni acepta licencias del agregador como
prueba. Solo remite archivos de Commons al validador original del proveedor.
NASA/NOAA y otras fuentes se ofrecen para revisión, nunca publicación automática.
"""
import json,re,urllib.parse,urllib.request

AGENTE="DatoNebular/1.0 (educational discovery; https://github.com/Xavipefo/youtube-automatico)"
ENDPOINT="https://api.openverse.org/v1/images/"
class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):
        raise ValueError("Redirección no admitida")
def leer(url):
    peticion=urllib.request.Request(url,headers={"User-Agent":AGENTE,"Accept":"application/json"})
    from descarga_resiliente_bv124 import leer as leer_get
    raw=leer_get("openverse",urllib.request.build_opener(SinRedirecciones()),peticion,1000000,timeout=10)
    return json.loads(raw)

def titulo_commons(url):
    try:
        p=urllib.parse.urlsplit(str(url))
        if p.scheme!="https" or p.hostname!="commons.wikimedia.org" or p.username or p.password or p.port not in (None,443):return None
        if not p.path.startswith("/wiki/File:"):return None
        t=urllib.parse.unquote(p.path[len("/wiki/"):]).replace("_"," ")
        if len(t)>240 or not re.fullmatch(r"File:[^/<>\x00-\x1f]+\.(?:jpg|jpeg|png)",t,re.I):return None
        return t
    except (ValueError,TypeError):
        return None

def descubrir(consulta,leer_json=leer):
    if not consulta or consulta.startswith("File:"):return []
    url=ENDPOINT+"?"+urllib.parse.urlencode({"q":consulta,"license":"cc0,by,pdm","page_size":12,"mature":"false"})
    try:
        datos=leer_json(url)
    except (OSError,ValueError,TypeError):
        return []
    if not isinstance(datos,dict) or not isinstance(datos.get("results"),list):return []
    resultados=[]
    for f in datos.get("results",[]):
        if not isinstance(f,dict) or f.get("license") not in ("cc0","by","pdm"):continue
        if f.get("mature") is True:continue
        titulo=titulo_commons(f.get("foreign_landing_url"))
        if titulo and titulo not in resultados:resultados.append(titulo)
    return resultados[:8]
