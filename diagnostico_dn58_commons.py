#!/usr/bin/env python3
"""DN-58.2: diagnóstico de solo metadatos públicos Commons, sin vídeos/IA."""
import html
import json
import re
import urllib.parse
import urllib.request

from commons_restricciones_dn42 import abrir, AGENTE
from comprobar_calidad_alerta import licencia_tipo

TITULOS=(
    "File:Greater Flamingo aka (Phoenicopterus roseus).jpg",
    "File:Phoenicopterus roseus 237172900.jpg",
)

def limpiar(t):
    return html.unescape(re.sub(r"<[^>]*>"," ",str(t or ""))).strip()

def probar(titulo):
    url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({
        "action":"query", "prop":"imageinfo","iiprop":"url|mime|extmetadata",
        "iiurlwidth":900,"format":"json","formatversion":2,"titles":titulo})
    req=urllib.request.Request(url,headers={"User-Agent":AGENTE,"Accept":"application/json"})
    with abrir(req,timeout=15) as response:
        data=json.loads(response.read(1_000_000))
    pages=data.get("query",{}).get("pages",[])
    salida={"solicitado":titulo,"api_error":data.get("error"),
            "avisos":data.get("warnings"),"cuentas_paginas":len(pages)}
    if not pages:return salida
    p=pages[0];info=(p.get("imageinfo") or [{}])[0]
    m=info.get("extmetadata") or {}
    campo=lambda clave: limpiar((m.get(clave) or {}).get("value"))
    licencia=campo("LicenseShortName")
    origen=urllib.parse.urlsplit(info.get("descriptionurl","")).hostname
    imagen=urllib.parse.urlsplit(info.get("thumburl") or info.get("url") or "").hostname
    salida.update({
        "titulo_recibido":p.get("title"),"pagina_perdida":p.get("missing",False),
        "mime":info.get("mime"),"origen_host":origen,"imagen_host":imagen,
        "licencia":licencia,"tipo_autorizado":licencia_tipo(licencia),
        "artista_presente":bool(campo("Artist")),
        "url_licencia_presente":bool(campo("LicenseUrl")),
        "url_imagen_presente":bool(info.get("thumburl") or info.get("url")),
        "error_pagina":p.get("invalidreason")
    })
    return salida

def main():
    for titulo in TITULOS:
        try:
            print(json.dumps(probar(titulo),ensure_ascii=False),flush=True)
        except Exception as exc:
            print(json.dumps({"titulo":titulo,"fallo_http":str(exc)[:200]},ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
