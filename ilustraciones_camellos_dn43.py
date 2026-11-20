"""DN-43: tres esquemas originales de camélidos y adaptaciones al desierto.

Arte digital local; no se presenta como fotografía de un animal real.
Representación de camello bactriano con dos jorobas, NO de dromedario.
"""
import math
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def fuente(t):
    try:
        return ImageFont.truetype(FONT, t)
    except OSError:
        return ImageFont.load_default()


def dibujar_camello(indice, ancho=540, alto=590):
    if min(ancho, alto) < 400:
        raise ValueError("Lienzo pequeño para una ilustración legible")
    im = Image.new("RGB", (540, 590), "#071a2b")
    d = ImageDraw.Draw(im)
    m = indice % 3
    titulos = (
        "CAMELLOS Y EL DESIERTO",
        "CÓMO AHORRAN AGUA",
        "RESISTENCIA AL CALOR",
    )
    d.rounded_rectangle((16,20,524,573),radius=23,
                        fill="#10283b",outline="#4cd4d9",width=4)
    d.text((270,66),titulos[m],font=fuente(22),
           fill="#ffffff",anchor="mm")
    # Duna, sol y cielo; ilustración original, no imagen real.
    d.ellipse((363,100,445,182),fill="#f8bf60")
    d.polygon([(30,417),(165,369),(280,398),(400,350),(509,415),
               (509,525),(30,525)],fill="#5d4a32")
    d.polygon([(31,451),(180,415),(313,455),(505,402),
               (510,527),(31,527)],fill="#bd8447")
    # Bactriano: cuerpo oval, dos jorobas y cuello largo.
    silueta = "#cb9559" if m != 1 else "#d6a162"
    borde = "#fce09e"
    d.ellipse((116,240,350,393), fill=silueta, outline=borde, width=3)
    d.ellipse((160,193,226,286), fill=silueta, outline=borde, width=2)
    d.ellipse((251,201,310,290), fill=silueta, outline=borde, width=2)
    # Unir jorobas al torso para silueta coherente.
    d.polygon([(164,265),(177,226),(205,215),(225,270)],fill=silueta)
    d.polygon([(253,268),(266,226),(289,226),(308,278)],fill=silueta)
    d.polygon([(323,265),(358,223),(380,148),(405,152),
               (397,280),(346,336)],fill=silueta)
    d.ellipse((382,139,452,183),fill=silueta,outline=borde,width=2)
    d.ellipse((435,170,467,187), fill=silueta)
    d.ellipse((420,150,426,156), fill="#17222f")
    d.polygon([(387,151),(391,122),(403,148)],fill=silueta)
    for x in (152,211,280,330):
        d.rounded_rectangle((x,352,x+20,451),radius=8,fill=silueta)
        d.ellipse((x-7,441,x+32,460),fill="#e7b879")
    # Señales visuales según el contenido.
    if m == 0:
        etiqueta="ADAPTADO A ZONAS ÁRIDAS"
    elif m == 1:
        etiqueta="ORINA CONCENTRADA · MENOS PÉRDIDA"
        for x in (91,129,168):
            d.ellipse((x,155,x+17,183), fill="#36d7f0")
    else:
        etiqueta="MENOS SUDOR · CALOR VARIABLE"
        for i in range(3):
            x=92+i*43
            d.arc((x,155,x+29,250),80,280,fill="#ffba68",width=4)
    d.rounded_rectangle((47,482,493,523),radius=12,fill="#082538")
    d.text((270,501),etiqueta,font=fuente(16),
           fill="#e1faff",anchor="mm")
    d.text((270,550),"ESQUEMA ILUSTRATIVO · CAMELLO BACTRIANO",
           font=fuente(12),fill="#8fc4da",anchor="mm")
    return im if (ancho,alto)==(540,590) else im.resize(
        (ancho,alto),Image.Resampling.LANCZOS
    )
