"""AB-62: escoger planos de Alerta Binaria por narración y variedad.

La coincidencia léxica es una pista, nunca una certificación visual: se
conservan licencias y revisión humana. No descarga material ni publica.
"""
import re
import unicodedata

EXCLUIR=set("""el la los las un una unos unas para como cuando donde desde sobre
con sin por del al que esto esta este estos estas su sus se le les nos mas muy
puede pueden deben debes ser hacer hace paso ejemplo alerta binaria seguridad
digital capitulo consejo evitar primero segundo tercero""".split())

SINONIMOS={
    "correo":{"email","mail","inbox","phishing"},
    "correos":{"email","mail","inbox","phishing"},
    "mensaje":{"sms","message","text","chat"},
    "banco":{"bank","banking","payment"},
    "bancario":{"bank","banking","payment"},
    "contrasena":{"password","passwords","passkey","login"},
    "contrasenas":{"password","passwords","passkey","login"},
    "clave":{"password","passkey","login"},
    "copia":{"backup","storage","disk","drive"},
    "copias":{"backup","storage","disk","drive"},
    "seguridad":{"security","secure","lock","padlock"},
    "enlace":{"link","url","web"},
    "web":{"website","browser","url"},
    "qr":{"qr","qrcode"},
    "red":{"network","router","wifi"},
    "wifi":{"wifi","router","network"},
    "movil":{"smartphone","phone","mobile"},
    "telefono":{"smartphone","phone","mobile"},
    "aplicacion":{"app","application","smartphone"},
    "factor":{"authentication","authenticator","2fa"},
}

def palabras(texto):
    txt=unicodedata.normalize("NFKD",str(texto or "").casefold())
    txt="".join(c for c in txt if not unicodedata.combining(c))
    base={x for x in re.findall(r"[a-z0-9]+",txt)
          if (len(x)>2 or x in {"qr","2fa"}) and x not in EXCLUIR}
    ampliado=set(base)
    for x in base:
        ampliado.update(SINONIMOS.get(x,()))
    return ampliado

def elegir_plano(fotos, frase, capitulo, usos, ultimos):
    """Devuelve (índice, coincidencia de título), sin alterar las fotos.

    Equilibra el texto de la frase y del capítulo con metadatos de origen.
    Evita fotos consecutivas siempre que haya al menos dos distintas.
    """
    if len(fotos)<2:
        raise ValueError("Se requieren al menos dos fotografías distintas")
    frase_t=palabras(frase)
    tema_t=palabras(capitulo)
    ranking=[]
    for i,foto in enumerate(fotos):
        if not isinstance(foto,dict):
            raise ValueError("Fotografía sin metadatos")
        titulo=palabras(foto.get("titulo",""))
        busqueda=palabras(foto.get("consulta",""))
        coincidencias=(frase_t & titulo)
        contexto=(tema_t & titulo)
        puntuacion=(12*len(coincidencias)+6*len(contexto)
                    +2*len(frase_t & busqueda)+len(tema_t & busqueda))
        puntuacion-=usos.get(i,0)*7
        if ultimos and i==ultimos[-1]:
            puntuacion-=1000
        elif i in ultimos[-2:]:
            puntuacion-=12
        ranking.append((puntuacion,-usos.get(i,0),-i,i,
                        bool(coincidencias or contexto)))
    _,_,_,indice,coincide=max(ranking)
    return indice,coincide
