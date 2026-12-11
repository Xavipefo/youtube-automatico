"""DN-112: fuente independiente iNaturalist, solo CC0 y taxón identificado.
Las imágenes ilustran una especie, no prueban el comportamiento narrado.
No guarda coordenadas, usuarios observadores ni otros datos de observación.
"""
import io
import json
import re
import urllib.parse
import urllib.request
from PIL import Image,ImageOps

AGENTE="DatoNebular/1.0 (educational image sourcing; https://github.com/Xavipefo/youtube-automatico)"
HOSTS={"inaturalist-open-data.s3.amazonaws.com","inaturalist-open-data.s3.us-east-1.amazonaws.com","static.inaturalist.org"}
TAXONES=(
    (("mariposas monarca","mariposa monarca"),"Danaus plexippus"),
    (("jirafas","jirafa"),"Giraffa camelopardalis"),
    (("ajolotes","ajolote"),"Ambystoma mexicanum"),
    (("orcas","orca"),"Orcinus orca"),
    (("flamencos","flamenco rosa"),"Phoenicopterus roseus"),
    (("pulpos","pulpo"),"Octopus vulgaris"),
    (("saguaro","cactus saguaro"),"Carnegiea gigantea"),
    (("pingüino emperador","pinguinos emperador"),"Aptenodytes forsteri"),
    (("koalas","koala"),"Phascolarctos cinereus"),
    (("abeja de la miel","abejas meliferas"),"Apis mellifera"),
    (("oso polar","osos polares"),"Ursus maritimus"),
)

def taxon(tema):
    from montar_imagenes_dn45 import _contiene
    return next((especie for claves,especie in TAXONES if any(_contiene(tema,k) for k in claves)),None)

def fuente_valida(url):
    p=urllib.parse.urlsplit(str(url))
    return (p.scheme=="https" and p.hostname=="www.inaturalist.org"
            and not p.username and not p.password and p.port in (None,443)
            and not p.query and not p.fragment
            and bool(re.fullmatch(r"/photos/[1-9][0-9]*",p.path)))

def foto_url(url,id_foto):
    p=urllib.parse.urlsplit(str(url))
    if (p.scheme!="https" or p.hostname not in HOSTS or p.username or p.password
        or p.port not in (None,443)):
        raise ValueError("CDN de iNaturalist no autorizado")
    if not re.fullmatch(r"/photos/"+str(id_foto)+r"/(?:square|small|medium|large|original)\.(?:jpg|jpeg|png)",p.path,re.I):
        raise ValueError("Ruta de imagen inesperada")
    path=re.sub(r"/(?:square|small|medium|large|original)(\.(?:jpg|jpeg|png))$",r"/large\1",p.path,flags=re.I)
    return urllib.parse.urlunsplit(("https",p.netloc,path,"",""))

class SinRedirecciones(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Redirección no autorizada")

def leer(url,limite):
    req=urllib.request.Request(url,headers={"User-Agent":AGENTE})
    from descarga_resiliente_bv124 import leer as leer_get
    return leer_get("inaturalist",urllib.request.build_opener(SinRedirecciones()),req,limite)

def validar(tema,meta):
    especie=taxon(tema)
    try:
        return bool(especie and meta.get("origen")=="inaturalist_foto"
            and meta.get("taxon") == especie and meta.get("grado")=="research"
            and meta.get("licencia")=="CC0 1.0"
            and meta.get("licencia_url")=="https://creativecommons.org/publicdomain/zero/1.0/"
            and meta.get("autor") and fuente_valida(meta.get("fuente",""))
            and meta.get("titulo")=="Fotografía ilustrativa de "+especie)
    except (ValueError,TypeError):
        return False

def obtener(tema,usados,limite=3,descargar=leer):
    especie=taxon(tema)
    if not especie or limite<=0:return []
    params=urllib.parse.urlencode({"taxon_name":especie,"quality_grade":"research","photo_license":"cc0",
                                  "per_page":50,"order_by":"created_at","order":"desc"})
    url="https://api.inaturalist.org/v1/observations?"+params
    try:
        datos=json.loads(descargar(url,12_000_000))
    except (OSError,ValueError,TimeoutError) as exc:
        print("DN-112: consulta iNaturalist no disponible:",type(exc).__name__,str(exc)[:150],flush=True)
        return []
    if not isinstance(datos,dict) or not isinstance(datos.get("results"),list):
        print("DN-112: respuesta de observaciones no válida",flush=True)
        return []
    print("DN-112: resultados iNaturalist:",len(datos["results"]),flush=True)
    fotos=[]
    observaciones=set()
    for obs in datos.get("results",[]):
        if len(fotos)>=limite:break
        if not isinstance(obs,dict) or not isinstance(obs.get("taxon"),dict) or obs.get("quality_grade")!="research" or obs["taxon"].get("name")!=especie:
            continue
        oid=obs.get("id")
        if not isinstance(oid,int) or oid in observaciones:continue
        if not isinstance(obs.get("photos"),list):continue
        for p in obs["photos"]:
            if not isinstance(p,dict) or p.get("license_code")!="cc0":continue
            pid=p.get("id")
            autor=" ".join(str(p.get("attribution") or "").split()).replace(" — "," - ")[:180]
            if not isinstance(pid,int) or pid<=0 or not autor:continue
            fuente=f"https://www.inaturalist.org/photos/{pid}"
            if fuente in usados:continue
            meta={"titulo":"Fotografía ilustrativa de "+especie,"autor":autor,"fuente":fuente,
                  "licencia":"CC0 1.0","licencia_url":"https://creativecommons.org/publicdomain/zero/1.0/",
                  "origen":"inaturalist_foto","taxon":especie,"grado":"research"}
            try:
                raw=descargar(foto_url(p.get("url",""),pid),8*1024*1024)
                with Image.open(io.BytesIO(raw)) as im:
                    if min(im.size)<280 or im.width*im.height>20_000_000:continue
                    imagen=ImageOps.exif_transpose(im).convert("RGB")
                if not validar(tema,meta):continue
            except (OSError,ValueError,TimeoutError) as exc:
                from descarga_resiliente_bv124 import Enfriamiento
                if isinstance(exc,Enfriamiento):return fotos
                print("DN-112: foto rechazada:",type(exc).__name__,str(exc)[:100],flush=True)
                continue
            fotos.append({"imagen":imagen,"atribucion":meta,"consulta":especie,"pistas":[especie]})
            usados.add(fuente);observaciones.add(oid)
            break
    print("DN-112: fotografías aceptadas:",len(fotos),flush=True)
    return fotos
