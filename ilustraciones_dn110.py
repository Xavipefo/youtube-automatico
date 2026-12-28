"""DN-110: ilustraciones científicas propias verificables, nunca fotos falsas.

Cinco fenómenos con recursos originales programados y rótulo permanente.
El banco no se aplica a otros temas, ni simula observaciones de animales.
"""
import io
import re
import unicodedata
from PIL import Image,ImageDraw,ImageFont

TEMAS={
    "eritrocitos":("globulos rojos","Glóbulos rojos",("Forma bicóncava","Intercambio de oxígeno","Transporte en la sangre")),
    "ondas":("ondas gravitacionales","Ondas gravitacionales",("Distorsión del espacio","Brazos perpendiculares","Medición de diferencias")),
    "atardecer":("cielo cambia de color al atardecer","Color del atardecer",("Sol bajo en el horizonte","Mayor recorrido atmosférico","Dispersión de luz azul")),
    "fosforescencia":("materiales brillan en la oscuridad","Fosforescencia",("Absorción de energía","Excitación de electrones","Emisión retardada")),
    "lengua":("lengua diferentes sabores","Papilas gustativas",
        ("Sustancias disueltas","Células gustativas","Señales nerviosas")),
    "planta":("planta seguir la luz","Fototropismo",
        ("Luz lateral","Crecimiento desigual","Curvatura hacia la luz")),
    "refraccion":("lapiz torcido dentro del agua","Refracción de la luz",
        ("Aire y agua","La luz cambia de dirección","Profundidad aparente")),
    "jpeg":("comprime la informacion de una fotografia","Compresión JPEG",
        ("Calidad alta","Calidad media","Calidad baja")),
    "olfato":("olores despiertan recuerdos","Olfato y memoria",
        ("Moléculas y receptores","Bulbo olfatorio","Redes de memoria")),
    "degeneracion":("materia degenerada de las enanas blancas","Materia degenerada",
        ("Enana blanca","Principio de exclusión","Presión cuántica")),
}

def normal(t):
    return " ".join(re.findall(r"[a-z0-9]+","".join(c for c in unicodedata.normalize("NFKD",str(t).casefold()) if not unicodedata.combining(c))))

def clave(tema):
    return next((k for k,(pat,_,__) in TEMAS.items() if " "+pat+" " in " "+normal(tema)+" "),None)

def fuente(k,i):
    return f"local:dn110/{k}/{i}"

def validar(tema,meta):
    k=clave(tema)
    if not k or meta.get("origen")!="generado_localmente":
        return False
    for i,rotulo in enumerate(TEMAS[k][2]):
        if (meta.get("fuente")==fuente(k,i)
            and meta.get("titulo")==TEMAS[k][1]+" — "+rotulo
            and meta.get("autor")=="Dato Nebular"
            and meta.get("licencia")=="Ilustración original propia"):
            return True
    return False

def crear(tema):
    k=clave(tema)
    if not k:
        return []
    _,titulo,rotulos=TEMAS[k]
    fotos=[]
    W,H=720,1280
    def font(n):
        for ruta in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","DejaVuSans-Bold.ttf"):
            try:return ImageFont.truetype(ruta,n)
            except OSError:pass
        return ImageFont.load_default()
    def flecha(d,a,b,color,width=7):
        import math
        d.line((a,b),fill=color,width=width)
        ang=math.atan2(b[1]-a[1],b[0]-a[0])
        d.polygon([b,(b[0]-18*math.cos(ang-.5),b[1]-18*math.sin(ang-.5)),(b[0]-18*math.cos(ang+.5),b[1]-18*math.sin(ang+.5))],fill=color)
    turq=(76,229,219); amarillo=(255,210,91); blanco=(233,243,250)
    for i,rotulo in enumerate(rotulos):
        im=Image.new("RGB",(W,H),(9,25,43))
        d=ImageDraw.Draw(im)
        for y in range(160,840,40):
            d.line((25,y,695,y),fill=(15,40,59))
        d.text((W//2,165),"ILUSTRACIÓN CIENTÍFICA",anchor="mm",font=font(25),fill=turq)
        d.text((W//2,225),titulo,anchor="mm",font=font(35),fill=blanco)
        d.text((W//2,280),rotulo,anchor="mm",font=font(29),fill=amarillo)
        if k in ("eritrocitos","ondas","atardecer","fosforescencia"):
            from esquemas_cientificos_dn126 import dibujar
            dibujar(k,i,d,font,turq,amarillo,blanco,flecha)
        elif k=="jpeg":
            # Imagen sintética de geometría, sin fotografías ajenas.
            original=Image.new("RGB",(256,192))
            pix=original.load()
            for y in range(192):
                for x in range(256):
                    pix[x,y]=((x*3+y*2)%256,(x+y*4)%256,(x*2+y*3)%256)
            q=(90,35,5)[i]
            b=io.BytesIO()
            original.save(b,"JPEG",quality=q)
            b.seek(0)
            with Image.open(b) as compressed:
                out=compressed.convert("RGB")
                im.paste(original.resize((288,216),Image.Resampling.NEAREST),(48,375))
                im.paste(out.resize((288,216),Image.Resampling.NEAREST),(384,375))
                im.paste(out.crop((80,56,112,88)).resize((192,192),Image.Resampling.NEAREST),(264,650))
            d.text((192,344),"Original",anchor="mm",font=font(23),fill=blanco)
            d.text((528,344),f"JPEG Q={q}",anchor="mm",font=font(23),fill=blanco)
            d.text((360,620),"Detalle ampliado",anchor="mm",font=font(22),fill=blanco)
        elif k=="refraccion":
            d.rectangle((95,505,625,815),fill=(24,90,133),outline=turq,width=4)
            d.line((95,505,625,505),fill=turq,width=5)
            d.text((112,470),"Aire",font=font(24),fill=blanco)
            d.text((112,520),"Agua",font=font(24),fill=blanco)
            # Rayo del agua al aire: se aleja de la normal al salir.
            d.line((360,390,360,760),fill=(145,166,181),width=2)
            flecha(d,(280,735),(360,505),amarillo)
            flecha(d,(360,505),(540,370),amarillo)
            d.ellipse((269,724,291,746),fill=blanco)
            if i==2:
                # Prolongación virtual rectilínea hacia atrás del rayo emergente.
                for j in range(1,7):
                    a=(int(360-180*j/8),int(505+135*j/8))
                    z=(int(360-180*(j+.45)/8),int(505+135*(j+.45)/8))
                    d.line((a,z),fill=blanco,width=3)
                d.text((112,785),"Trayectoria virtual",font=font(21),fill=blanco)
            else:
                d.text((430,735),"Normal",font=font(21),fill=blanco)
        elif k=="planta":
            d.ellipse((85,365,185,465),fill=amarillo)
            for y in (470,535,600):
                flecha(d,(120,y),(255,y),amarillo,4)
            d.rectangle((290,760,475,820),fill=(133,85,56))
            stem=[(380,760),(380,665),(380-45*i,575),(380-88*i,475)]
            d.line(stem,fill=(98,221,133),width=20,joint="curve")
            for x,y in stem[1:]:
                d.ellipse((x-70,y-35,x,y+12),fill=(57,170,95))
                d.ellipse((x,y-50,x+65,y),fill=(99,219,127))
            if i==1:
                d.text((415,630),"Más crecimiento",font=font(21),fill=blanco)
            d.text((135,348),"Luz",anchor="mm",font=font(23),fill=blanco)
        elif k=="lengua":
            # Esquema funcional, no representa anatomía a escala.
            d.rounded_rectangle((105,520,615,795),radius=55,fill=(164,73,110))
            d.ellipse((290,465,430,635),fill=(241,149,171))
            for j in range(5):
                x=312+j*24
                d.ellipse((x-12,518,x+12,610),fill=turq if j==i+1 else (247,215,223))
                d.line((x,610,x,688),fill=amarillo,width=4)
            for j in range(6):
                x=250+j*43
                d.ellipse((x,365+(j%2)*23,x+21,386+(j%2)*23),fill=amarillo)
            flecha(d,(360,413),(360,492),amarillo)
            if i==2: flecha(d,(360,685),(360,770),turq)
            d.text((360,815),"Esquema funcional · no a escala",anchor="mm",font=font(20),fill=blanco)
        elif k=="degeneracion":
            # Diagramas originales conceptuales. No simulan observaciones ni medidas
            # y no representan distancias, fuerzas o densidades a escala.
            import math
            d.text((360,345),"ESQUEMA CONCEPTUAL",anchor="mm",font=font(22),fill=turq)
            if i==0:
                d.ellipse((140,415,580,855),fill=(34,74,128),outline=turq,width=6)
                d.ellipse((204,478,516,790),outline=amarillo,width=4)
                for n in range(18):
                    ang=2*math.pi*n/18
                    radius=65+55*(n%3)
                    cx=int(360+radius*math.cos(ang));cy=int(635+radius*math.sin(ang))
                    d.ellipse((cx-8,cy-8,cx+8,cy+8),fill=blanco)
                d.text((360,892),"Remanente estelar compacto",anchor="mm",font=font(24),fill=blanco)
            elif i==1:
                d.rounded_rectangle((85,405,635,824),radius=22,outline=turq,width=5)
                for n in range(8):
                    x=175+(n%4)*120
                    y=492+(n//4)*205
                    d.ellipse((x-36,y-36,x+36,y+36),fill=(38,83,133),outline=amarillo,width=4)
                    d.text((x,y),"e-",anchor="mm",font=font(22),fill=blanco)
                d.text((360,864),"Estados cuánticos distintos",anchor="mm",font=font(24),fill=blanco)
            else:
                d.ellipse((150,460,570,820),outline=turq,width=6)
                for n in range(15):
                    x=220+(n%5)*70
                    y=515+(n//5)*100
                    d.ellipse((x-17,y-17,x+17,y+17),fill=amarillo if n%3==0 else blanco)
                for a,b in [((360,475),(360,388)),((200,625),(112,625)),((520,625),(608,625)),((360,802),(360,880))]:
                    flecha(d,a,b,turq,5)
                d.text((360,920),"La degeneración resiste la compresión",anchor="mm",font=font(21),fill=blanco)
            d.text((360,1025),"Ilustración educativa · no a escala",anchor="mm",font=font(21),fill=turq)
        else:
            # Ruta funcional simplificada: receptores -> bulbo -> redes.
            nodos=[(135,440),(360,565),(575,690)]
            nombres=("Receptores","Bulbo olfatorio","Memoria y emoción")
            for j,(x,y) in enumerate(nodos):
                d.ellipse((x-55,y-55,x+55,y+55),fill=(34,76,108),outline=amarillo if j==i else turq,width=5)
                for dx,dy in ((-15,-15),(16,12),(0,25)):
                    d.ellipse((x+dx-7,y+dy-7,x+dx+7,y+dy+7),fill=blanco)
                d.text((x,y+80),nombres[j],anchor="mm",font=font(19),fill=blanco)
                if j<2:
                    nx,ny=nodos[j+1]
                    flecha(d,(x+50,y+25),(nx-50,ny-25),turq)
            d.text((360,815),"Ruta simplificada · no anatomía real",anchor="mm",font=font(20),fill=blanco)
        meta={"titulo":titulo+" — "+rotulo,"fuente":fuente(k,i),"autor":"Dato Nebular",
              "licencia":"Ilustración original propia","licencia_url":"","origen":"generado_localmente"}
        fotos.append({"imagen":im,"atribucion":meta,"consulta":titulo,"pistas":[titulo]})
    return fotos
