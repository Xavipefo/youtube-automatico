"""DN-50: relevancia explicable de imagen y frase usando metadatos Commons.

NO analiza píxeles ni demuestra que una imagen ilustre realmente una frase.
Sirve para priorizar fotos etiquetadas con términos del guion (es/en) y
producir un informe honesto de los casos que requieren revisión manual.
"""
import re
import unicodedata

STOP=frozenset("""como donde cuando quien porque para esta este estos estas tiene
tienen sobre entre desde hacia pero tambien puede pueden despues antes mucho
poco forma formas aparece aparecen funcionan funciona ocurre ocurren ejemplo
estudia estudian veremos tenemos demuestra imagen video tema aqui algo
sus son del las los una unos unas por con sin que hay fue han mas una""".split())

DICCIONARIO={
    "arcoiris":("rainbow","rainbows","atmospheric","optical"),
    "arco":("rainbow",),
    "flamenco":("flamingo","phoenicopterus","roseus"),
    "flamencos":("flamingo","phoenicopterus","roseus"),
    "aleta":("fin","dorsal"),"aletas":("fins","dorsal"),
    "dorsal":("dorsal","fin"),"saltan":("breaching","jump"),
    "salto":("breaching","jump"),"salta":("breaching","jump"),
    "manada":("pod","group"),"grupos":("pod","group"),
    "orcas":("orca","orcinus","killer","whale"),
    "orca":("orca","orcinus","killer","whale"),
    "oceano":("ocean","sea"),"mar":("sea","ocean"),
    "costa":("coast","shore"),"marino":("marine","ocean"),
    "marina":("marine","ocean"),"agua":("water","aquatic"),
    "microscopio":("microscope","microscopy"),
    "microscopios":("microscope","microscopy"),
    "celulas":("cell","cells"),"celula":("cell","cells"),
    "sangre":("blood",),"cerebro":("brain",),
    "estrellas":("star","stars"),"estrella":("star","stars"),
    "planetas":("planet","planets"),"planeta":("planet","planets"),
    "luna":("moon","lunar"),"sol":("sun","solar"),
    "telescopio":("telescope",),"galaxia":("galaxy","galaxies"),
    "rayos":("ray","light"),"luz":("light",),
    "espectro":("spectrum","spectral"),"espectroscopio":("spectroscope",),
    "huracan":("hurricane","storm"),"tormenta":("storm","cloud"),
    "terremoto":("earthquake","seismic"),"falla":("fault","geology"),
    "volcan":("volcano","volcanic"),"lava":("lava",),
    "fosiles":("fossil","fossils"),"fósiles":("fossil","fossils"),
    "experimento":("experiment","laboratory"),
    "investigacion":("research","scientific"),
    "laboratorio":("laboratory","lab"),
    "lengua":("tongue","papillae"),"sabores":("taste","gustatory"),"papilas":("papillae","taste","buds"),
    "olfato":("olfactory","smell"),"olores":("olfactory","smell","odor"),"memoria":("memory","hippocampus"),
    "ballena":("whale","cetacean"),"respira":("breathing","blowhole","surfacing"),"hielo":("ice","glacier"),
    "luz":("light","optical"),"refraccion":("refraction","refracted"),"compresion":("compression","jpeg"),
    "planta":("plant","seedling"),"crecimiento":("growth","seedling"),"fototropismo":("phototropism","phototropic"),
    "mensaje":("message","messaging","sms"),"mensajes":("message","messaging","sms"),"correo":("email","mail"),
    "telefono":("phone","smartphone","mobile"),"movil":("phone","smartphone","mobile"),"llamada":("call","calling"),
    "banco":("bank","banking"),"pago":("payment","checkout"),"tarjeta":("card","credit"),
    "compras":("shopping","store","purchase"),"paquete":("parcel","package","delivery"),"entrega":("delivery","parcel"),
    "cuenta":("account","login"),"contrasena":("password","login"),"redes":("social","network"),
    "ordenador":("computer","laptop"),"enlace":("link","browser"),"codigo":("code","authentication"),
}


def palabras(valor):
    t=unicodedata.normalize("NFKD",str(valor).casefold())
    t="".join(c for c in t if not unicodedata.combining(c))
    return set(re.findall(r"[a-z0-9]+",t))


def vocabulario(frase):
    tokens={p for p in palabras(frase) if len(p)>=4 and p not in STOP}
    ampliado=set(tokens)
    for token in tokens:
        ampliado.update(DICCIONARIO.get(token,()))
    return {x for x in ampliado if len(x)>=3}


def medir(frase,titulo,consulta,evidencia=""):
    palabras_frase=vocabulario(frase)
    en_titulo=palabras(titulo)
    en_consulta=palabras(consulta)
    en_evidencia=palabras(evidencia)
    coincidencias_titulo=sorted(palabras_frase & en_titulo)
    coincidencias_consulta=sorted(palabras_frase & en_consulta)
    # Un título específico acredita mejor el tema de la foto que la
    # consulta general utilizada para encontrarla.
    coincidencias_evidencia=sorted((palabras_frase & en_evidencia)-en_titulo)
    puntuacion=6*len(coincidencias_titulo)+3*len(coincidencias_evidencia)+len(coincidencias_consulta)
    return {
        "puntuacion":puntuacion,
        "coincidencias_titulo":coincidencias_titulo,
        "coincidencias_consulta":coincidencias_consulta,
        "coincidencias_evidencia":coincidencias_evidencia,
        "requiere_revision":not bool(coincidencias_titulo),
    }


def resumen(plan,fotos,indices,tema=""):
    if len(indices)!=len(plan):
        raise ValueError("Número de imágenes y planos incoherente")
    escenas=[]
    for i,indice in enumerate(indices):
        foto=fotos[indice]
        evidencia=foto["atribucion"].get("evidencia_semantica","")
        eval=medir(plan[i].get("frase",""),foto["atribucion"]["titulo"],foto["consulta"],evidencia)
        contexto=medir(tema,foto["atribucion"]["titulo"],foto["consulta"],evidencia)
        frase_especifica=bool(eval["coincidencias_titulo"])
        tema_general=bool(contexto["coincidencias_titulo"])
        escenas.append({
            "escena":i+1,"titulo":foto["atribucion"]["titulo"],
            "coincidencias_titulo":eval["coincidencias_titulo"],
            "coincidencias_consulta":eval["coincidencias_consulta"],
            "coincidencias_evidencia":eval["coincidencias_evidencia"],
            "coincidencias_tema":contexto["coincidencias_titulo"],
            "frase_especifica":frase_especifica,
            "solo_contexto_general":not frase_especifica and tema_general,
            "requiere_revision":not (frase_especifica or tema_general)
        })
    return {
        "fase":"DN-50",
        "escenas_total":len(escenas),
        "escenas_sin_coincidencia_de_titulo":sum(x["requiere_revision"] for x in escenas),
        "escenas":escenas,
        "advertencia":"La coincidencia temática no verifica el significado de cada escena. Revisar fotografías manualmente.",
    }
