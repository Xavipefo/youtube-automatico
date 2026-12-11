"""DN-126: esquemas funcionales simplificados, no fotografías ni mediciones."""
import math

def dibujar(k,i,d,font,turq,amarillo,blanco,flecha):
    def texto(x,y,t,n=23,c=blanco):
        d.text((x,y),t,anchor="mm",font=font(n),fill=c)
    if k=="eritrocitos":
        if i==0:
            d.ellipse((140,405,580,690),fill="#C94B55",outline="#FF9090",width=8)
            d.ellipse((265,485,455,605),fill="#8D283D",outline="#EC7685",width=5)
            texto(360,750,"Vista superior esquemática")
        elif i==1:
            d.ellipse((155,465,565,690),fill="#C94B55",outline="#FF9090",width=7)
            for x in (215,310,405,500):
                d.ellipse((x-18,375,x+18,411),fill=turq)
                flecha(d,(x,418),(x,475),turq,4)
            texto(360,350,"Oxígeno")
            texto(360,745,"Unión a la hemoglobina")
        else:
            d.rounded_rectangle((70,420,650,740),radius=60,fill="#76263B",outline="#FF9090",width=5)
            for x,y in ((140,470),(320,580),(480,460)):
                d.ellipse((x,y,x+105,y+70),fill="#E76B73")
                d.ellipse((x+30,y+22,x+75,y+48),fill="#AC3B51")
            flecha(d,(100,800),(615,800),turq)
        texto(360,855,"Esquema · no a escala",19)
    elif k=="ondas":
        if i==0:
            # Una representación de deformación alternante, no de ondas sonoras.
            for x in range(120,621,70):
                pts=[(x+18*math.sin(y/75+i),y) for y in range(380,801,5)]
                d.line(pts,fill=turq,width=3)
            for y in range(390,801,70):
                pts=[(x,y+18*math.sin(x/75+i)) for x in range(100,621,5)]
                d.line(pts,fill=amarillo,width=3)
            texto(360,850,"Deformación exagerada",20)
        else:
            d.line((160,730,160,400),fill=turq,width=10)
            d.line((160,730,560,730),fill=turq,width=10)
            d.rectangle((120,370,200,395),fill=blanco)
            d.rectangle((560,690,585,770),fill=blanco)
            d.rectangle((137,707,183,753),outline=amarillo,width=5)
            flecha(d,(160,690),(160,420),amarillo,4)
            flecha(d,(200,730),(540,730),amarillo,4)
            texto(360,820,"Interferómetro simplificado",22)
            if i==2:texto(360,865,"Comparación de recorridos ópticos",19)
    elif k=="atardecer":
        d.rectangle((70,410,650,800),fill="#2C5077")
        d.rectangle((70,690,650,800),fill="#203548")
        d.line((70,690,650,690),fill=blanco,width=3)
        sx,sy=(140,610) if i else (210,465)
        d.ellipse((sx-42,sy-42,sx+42,sy+42),fill="#FFAA56")
        flecha(d,(sx+44,sy),(585,660),amarillo,6)
        if i==2:
            for x in (310,400,490):
                y=round(sy+(660-sy)*(x-sx-44)/(585-sx-44))
                flecha(d,(x,y),(x-25,y-90),turq,4)
            texto(360,375,"Luz azul dispersada",21,turq)
        texto(360,850,"Trayectorias ilustrativas",20)
    elif k=="fosforescencia":
        for y in (470,650):
            d.line((170,y,550,y),fill=blanco,width=5)
        texto(360,435,"Estado excitado",22)
        texto(360,690,"Estado de menor energía",22)
        if i==0:
            flecha(d,(295,635),(295,485),amarillo,8)
            texto(360,780,"Energía absorbida",24)
        elif i==1:
            d.ellipse((342,450,378,486),fill=turq)
            texto(360,780,"Estado de larga duración",23)
        else:
            flecha(d,(420,485),(420,635),turq,8)
            pts=[(x,590+14*math.sin(x/10)) for x in range(450,610,2)]
            d.line(pts,fill=amarillo,width=4)
            texto(360,780,"Emisión de luz retardada",23)
        texto(360,855,"Modelo energético simplificado",19)
    else:
        raise ValueError("Concepto no implementado")
