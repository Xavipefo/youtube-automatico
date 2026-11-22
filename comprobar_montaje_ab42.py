#!/usr/bin/env python3
"""AB-42: calidad específica del montaje fotográfico y ensayo A/B.

Se añade a AB-8. No reemplaza la auditoría editorial existente.
"""
import argparse
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
VIDEOS=ROOT/"videos"



def relevancia_permisos(tema, fotos, esquema=False):
    """AB-47: un tutorial de Ajustes no se ilustra solo con móviles genéricos."""
    import re
    import unicodedata

    def n(valor):
        t = unicodedata.normalize("NFKD", str(valor).casefold())
        return " ".join(re.findall(r"[a-z0-9]+", "".join(
            c for c in t if not unicodedata.combining(c)
        )))
    t = n(tema)
    if not ("permis" in t and "aplicacion" in t):
        return
    titulos = [n(f.get("titulo", "")) for f in fotos]
    if any(
        re.search(r"\b(?:laptop|keypad|feature phone|computer keyboard)\b", titulo)
        for titulo in titulos
    ):
        raise ValueError("AB-47: hay fotografías de portátiles o teléfonos no aptos")
    if not esquema and not any(
        re.search(r"\b(?:settings|permissions|privacy settings|app settings|ajustes|permisos)\b", titulo)
        for titulo in titulos
    ):
        raise ValueError(
            "AB-47: un tutorial de permisos necesita al menos una imagen "
            "de ajustes/permisos, no solo fotografías de personas con móviles"
        )



def comprobar(carpeta=VIDEOS,raiz=ROOT):
    carpeta,raiz=Path(carpeta),Path(raiz)
    exp=json.loads((carpeta/"experimento_ab42.json").read_text(encoding="utf-8"))
    visual=json.loads((carpeta/"informe_visuales_alerta.json").read_text(encoding="utf-8"))
    pres=json.loads((carpeta/"informe_presentacion_alerta.json").read_text(encoding="utf-8"))
    if exp.get("version")!="AB-42" or visual.get("fase")!="AB-42":
        raise ValueError("AB-42: falta configuración audiovisual")
    if not isinstance(exp.get("minijuego"),bool):
        raise ValueError("AB-42: minijuego no es booleano")
    variante="con_minijuego" if exp["minijuego"] else "sin_minijuego"
    if exp.get("variante")!=variante or visual.get("variante_minijuego")!=variante:
        raise ValueError("AB-42: inconsistencia en formato de minijuego")
    if pres.get("variante_minijuego")!=variante:
        raise ValueError("AB-42: falta grupo en el informe de subtítulos")
    import unicodedata
    asunto=unicodedata.normalize("NFKD",str(exp.get("tema","")).casefold())
    asunto="".join(c for c in asunto if not unicodedata.combining(c))
    if ("correo" in asunto and any(p in asunto for p in
          ("remitente","phishing","suplanta","sospechoso"))
          and visual.get("esquema_remitente_original") is not True):
        raise ValueError("AB-60: faltan pantallas explicativas de remitente/dominio")
    fotos=visual.get("fotos_banco",[])
    escenas=visual.get("escenas",[])
    relevancia_permisos(exp.get("tema",""),fotos,
                       esquema=(visual.get("esquema_permisos_original") is True))
    fuentes={f.get("fuente") for f in fotos}
    if len(fotos)<4 or len(fuentes)<4:
        raise ValueError("AB-42: menos de cuatro fotografías diferentes")
    if len(escenas)<3 or visual.get("cobertura_fotografica")<.95:
        raise ValueError("AB-42: demasiados planos sin fotografía")
    if visual.get("fotos")!=len(escenas) or visual.get("clips")!=0:
        raise ValueError("AB-42: contadores de escenas incompatibles")
    if abs(float(exp.get("duracion_s",0))-sum(float(x["duracion"]) for x in escenas))>0.4:
        raise ValueError("AB-42: duración de planos no sincronizada")
    usadas=set()
    for i,e in enumerate(escenas):
        if e.get("tipo")!="foto" or e.get("fuente") not in fuentes:
            raise ValueError(f"AB-42: plano {i+1} sin fotografía válida")
        if not 0<float(e.get("duracion",0))<=2.70:
            raise ValueError("AB-42: cambio de imagen lento o inválido")
        ruta=(raiz/e.get("archivo","")).resolve()
        if not ruta.is_relative_to(raiz.resolve()):
            raise ValueError("AB-42: ruta de imagen sale del repositorio")
        if not ruta.is_file() or ruta.stat().st_size<3000:
            raise ValueError("AB-42: fotografía inexistente")
        if i and e["fuente"]==escenas[i-1]["fuente"]:
            raise ValueError("AB-42: dos planos consecutivos repetidos")
        usadas.add(e["fuente"])
    if len(usadas)<3:
        raise ValueError("AB-42: excesiva repetición de fotografías")
    if visual.get("tema")!=exp.get("tema"):
        raise ValueError("AB-42: tema distinto entre informes")
    from comprobar_calidad_alerta import licencia_tipo, url_origen_correcta
    for f in fotos:
        proveedor=f.get("proveedor")
        tipo=licencia_tipo(f.get("licencia",""))
        if (proveedor not in ("pexels","commons") or
                not url_origen_correcta(f.get("fuente",""),proveedor) or
                not f.get("autor") or not tipo):
            raise ValueError("AB-43: foto sin fuente, autor o licencia válida")
        if proveedor=="pexels" and tipo!="pexels":
            raise ValueError("AB-43: licencia Pexels incoherente")
        if proveedor=="commons":
            from categorias_commons_alerta_ab43 import titulo_pertinente
            if not titulo_pertinente(f.get("categoria",""),f.get("titulo","")):
                raise ValueError(
                    "AB-44: archivo Commons sin dispositivo temático en el título"
                )
            if tipo not in ("dominio_publico","atribucion"):
                raise ValueError("AB-43: licencia Wikimedia no autorizada")
            if (tipo=="atribucion" and
                    not str(f.get("licencia_url","")).startswith("https://")):
                raise ValueError("AB-43: falta URL de licencia de Commons")
    if not (carpeta/"short.mp4").is_file():
        raise ValueError("AB-42: MP4 ausente")
    for name in ("miniatura.jpg","miniatura_alternativa_2.jpg",
                 "miniatura_alternativa_3.jpg","comparativa_portadas_ab41.jpg"):
        if not (carpeta/name).is_file():
            raise ValueError("AB-42: miniatura ausente "+name)
    return {
        "canal":"alerta_binaria","version":"AB-42",
        "estado":"apto_para_subida_privada",
        "grupo":exp["grupo"],"variante":variante,
        "fotos_diferentes":len(fuentes),"planos":len(escenas),
        "cobertura_fotografica":visual["cobertura_fotografica"],
        "minijuego":exp["minijuego"],
        "revision_humana_pendiente":True
    }


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--canal",choices=("alerta_binaria",),required=True)
    p.parse_args()
    informe=comprobar()
    (VIDEOS/"calidad_ab42.json").write_text(
        json.dumps(informe,ensure_ascii=False,indent=2)+"\n",
        encoding="utf-8"
    )
    print("AB-42: nueva auditoría fotográfica superada",
          json.dumps(informe,ensure_ascii=False))


if __name__=="__main__":
    main()
