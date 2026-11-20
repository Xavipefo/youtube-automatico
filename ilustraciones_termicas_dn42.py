"""DN-42: ilustraciones originales para radiación térmica (sin fuentes externas).

Son ESQUEMAS, no termografías reales; no atribuir valores de temperatura.
La emisión electromagnética está separada de la transferencia por convección.
"""
import math
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def letra(tam):
    try:
        return ImageFont.truetype(FONT, tam)
    except OSError:
        return ImageFont.load_default()


def tarjeta_termica(indice, texto="", ancho=540, alto=590):
    if ancho < 400 or alto < 400:
        raise ValueError("El esquema requiere al menos 400x400")
    imagen = Image.new("RGB", (ancho, alto), "#071628")
    d = ImageDraw.Draw(imagen)
    modo = indice % 3
    titulos = ("UN CUERPO EMITE ENERGÍA", "ONDAS ELECTROMAGNÉTICAS",
               "CÁMARA INFRARROJA")
    d.rounded_rectangle((22, 24, ancho-22, alto-24), radius=23,
                        fill="#0c2942", outline="#42dce5", width=3)
    d.text((ancho//2, 71), titulos[modo], font=letra(21),
           fill="#f5fcff", anchor="mm")
    if modo == 0:
        # Barra gradual de calor y silueta radiante, no es termografía.
        for x in range(85, ancho-85):
            k = (x-85)/(ancho-170)
            d.line((x, 410, x, 438), fill=(int(35+220*k),
                       int(100+60*(1-k)), int(230*(1-k))))
        d.ellipse((218, 164, 322, 268), fill="#f5952e", outline="#ffe36a", width=3)
        d.rounded_rectangle((227, 255, 313, 355), radius=25, fill="#d87028")
        for lado in (-1, 1):
            for j in range(3):
                x=270+lado*(78+30*j)
                d.arc((x-20, 170+j*19, x+20, 330-j*7), 85 if lado<0 else 275,
                      270 if lado<0 else 95, fill="#ffe078", width=4)
        d.text((ancho//2, 467), "IR emitido por el cuerpo", font=letra(18),
               fill="#c5f5fd", anchor="mm")
    elif modo == 1:
        for j in range(3):
            pts=[]
            for x in range(60, ancho-60, 3):
                y=250+j*53+int(27*math.sin((x/32)+indice*.7+j*.45))
                pts.append((x,y))
            d.line(pts, fill=("#ffca50","#47d9f0","#ee71dd")[j], width=6)
        d.text((ancho//2, 477), "Radiación sin contacto", font=letra(19),
               fill="#c5f5fd", anchor="mm")
    else:
        d.rounded_rectangle((85, 146, ancho-85, 413), radius=21,
                            fill="#131d37", outline="#aae4fa", width=5)
        for y in range(165, 396, 9):
            for x in range(102, ancho-102, 9):
                k=max(0, 1-math.hypot(x-ancho*.52,y-280)/170)
                c=(int(20+235*k),int(35+145*k),int(125*(1-k)+25))
                d.rectangle((x,y,x+8,y+8),fill=c)
        d.ellipse((222, 222, 316, 320), outline="#ffd566", width=4)
        d.text((ancho//2, 466), "Imagen térmica ilustrativa",
               font=letra(18),fill="#c5f5fd",anchor="mm")
    d.text((ancho//2, alto-43), "ESQUEMA CIENTÍFICO · NO A ESCALA",
           font=letra(13), fill="#8abdd0", anchor="mm")
    return imagen
