"""DN-44: diagramas originales y explícitos de isótopos de helio.

He-3: 2 protones y 1 neutrón.
He-4: 2 protones y 2 neutrones.
Representa el núcleo, NO el tamaño físico de los átomos.
"""
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def letra(tam):
    try:
        return ImageFont.truetype(FONT, tam)
    except OSError:
        return ImageFont.load_default()


def _nucleo(d, x, y, neutrones, escala=1.0):
    r = round(22 * escala)
    p = "#ffb84f"
    n = "#52d8eb"
    centros = (
        [(x-r, y-6), (x+r, y-6), (x, y+round(1.5*r))]
        if neutrones == 1 else
        [(x-r, y-r), (x+r, y-r),
         (x-r, y+r), (x+r, y+r)]
    )
    for i, (a,b) in enumerate(centros):
        fill = p if i < 2 else n
        d.ellipse((a-r,b-r,a+r,b+r),fill=fill,outline="#fff5dd",width=2)
        d.text((a,b),"p+" if i < 2 else "n",font=letra(max(13,round(r*.8))),
               fill="#11283d",anchor="mm")


def dibujar_isotopos(indice, ancho=540, alto=590):
    if min(ancho,alto) < 400:
        raise ValueError("El esquema requiere al menos 400x400")
    m=indice%3
    im=Image.new("RGB",(540,590),"#071929")
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((18,22,522,570),radius=23,
                        fill="#112c46",outline="#55d9ef",width=3)
    titulos=("HE-3 FRENTE A HE-4","MISMO ELEMENTO","NÚMERO DE NEUTRONES")
    d.text((270,67),titulos[m],font=letra(25),
           fill="#ffffff",anchor="mm")
    if m==0:
        posiciones=[(142,265,1,"HELIO-3"),(398,265,2,"HELIO-4")]
        for x,y,num,nom in posiciones:
            d.text((x,160),nom,font=letra(19),fill="#eafaff",anchor="mm")
            _nucleo(d,x,y,num,1.0)
            d.text((x,388),f"2p + {num}n",font=letra(20),
                   fill="#acefff",anchor="mm")
        d.line((270,147,270,421),fill="#376482",width=3)
    elif m==1:
        _nucleo(d,270,230,1,1.45)
        d.text((270,370),"DOS PROTONES EN AMBOS",font=letra(21),
               fill="#ffcb7d",anchor="mm")
        d.text((270,422),"Varía el número de neutrones",font=letra(19),
               fill="#acefff",anchor="mm")
    else:
        _nucleo(d,155,244,1,0.95)
        _nucleo(d,387,244,2,0.95)
        d.text((155,372),"MASA 3",font=letra(21),fill="#ffcc7d",anchor="mm")
        d.text((387,372),"MASA 4",font=letra(21),fill="#ffcc7d",anchor="mm")
        d.text((270,421),"Número de nucleones",font=letra(20),
               fill="#acefff",anchor="mm")
    d.rounded_rectangle((84,476,456,516),radius=12,fill="#0a2339")
    d.text((270,496),"p+ PROTÓN  ·  n NEUTRÓN",
           font=letra(17),fill="#ddfaff",anchor="mm")
    d.text((270,549),"ESQUEMA DEL NÚCLEO · NO A ESCALA",
           font=letra(13),fill="#91c6d7",anchor="mm")
    if (ancho,alto)!=(540,590):
        im=im.resize((ancho,alto),Image.Resampling.LANCZOS)
    return im
