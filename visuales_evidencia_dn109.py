"""DN-109: evidencia semántica original, nunca palabras de la consulta.
El título y los campos de licencia originales permanecen inalterados.
"""
import html
import re

def evidencia_commons(meta):
    if not isinstance(meta, dict):
        return ""
    campos=[]
    for clave in ("ImageDescription", "ObjectName", "Categories"):
        campo=meta.get(clave,{})
        valor=campo.get("value","") if isinstance(campo,dict) else ""
        if isinstance(valor,str):
            campos.append(html.unescape(re.sub(r"<[^>]*>", " ", valor))[:800])
    return " ".join(x for x in campos if x.strip()).strip()[:2000]

def validar(tema, meta, pistas):
    from montar_imagenes_dn45 import validar_titulo, _contiene
    if meta.get("origen")=="inaturalist_foto":
        from proveedor_inaturalist_dn112 import validar as validar_inat
        return validar_inat(tema,meta)
    if meta.get("origen")=="generado_localmente":
        from ilustraciones_dn110 import validar as validar_local
        return validar_local(tema,meta)
    titulo=meta.get("titulo","")
    if validar_titulo(tema,titulo,pistas):
        return True
    evidencia=meta.get("evidencia_semantica","")
    if not isinstance(evidencia,str) or not evidencia or len(evidencia)>2000:
        return False
    # Solo se amplía si falta la coincidencia positiva, jamás cuando
    # el título ya contiene la pista pero ha sido excluido por QA.
    if any(_contiene(titulo,p) for p in pistas):
        return False
    # Los temas con exclusiones especiales siguen exigiendo título literal.
    if any(_contiene(tema,p) for p in (
        "orca","orcas","orcinus orca","flamencos","ave flamenco",
        "arcoiris","arco iris","rainbow","huracan","huracanes","ciclon tropical","tifon"
    )):
        return False
    return validar_titulo(tema,titulo+" "+evidencia,pistas)
