"""AB-82: recreaciones preventivas propias, sin marcas ni enlaces activos.

Solo se insertan cuando la frase contiene una señal pertinente. No representan
mensajes reales, no imitan pantallas de bancos y no sustituyen fotografías.
"""
import re
import unicodedata

def normal(t):
    return "".join(c for c in unicodedata.normalize("NFKD",str(t).casefold()) if not unicodedata.combining(c))

def panel(tema,frase):
    t=normal(tema); f=normal(frase)
    # AB-83: avisos preventivos sin datos reales, números, marcas ni imágenes íntimas.
    if re.search(r"\b(?:fotos?|imagenes?|contenido|videos?)\s+intim[oa]s?\b",t):
        if re.search(r"\b(?:consentimiento|amenaza|difusion|envio|denuncia|ayuda|chantaje)\b",f):
            return ("AVISO DE PRIVACIDAD","No reenvíes contenido íntimo","Busca ayuda y denuncia la amenaza")
        return None
    if re.search(r"\b(?:codigo|codigos)\s+(?:de\s+)?(?:verificacion|acceso|seguridad|autenticacion)\b",t):
        if re.search(r"\b(?:codigo|verificacion|acceso|compartas)\b",f):
            return ("MENSAJE FICTICIO","Solicitud de código de acceso","No compartas códigos de verificación")
    if "bizum" in t and re.search(r"\b(?:notificacion|pago|solicitud|transferencia)\b",f):
        return ("PAGO SIMULADO","Aviso de pago no verificado","Comprueba los movimientos en tu app")
    if re.search(r"\b(?:encuesta|formulario)\b",t) and re.search(r"\b(?:regalo|premio|datos|formulario)\b",f):
        return ("FORMULARIO FICTICIO","Regalo condicionado a datos","No entregues datos sensibles")
    if re.search(r"\b(?:curso|inscripcion|evento|invitacion)\b",t) and re.search(r"\b(?:pago|transferencia|urgente|entrada)\b",f):
        return ("SOLICITUD SIMULADA","Pago o reserva sin verificar","Confirma con el organizador oficial")
    if re.search(r"\b(?:sorteos?|premios?|concursos?)\b",t):
        if re.search(r"\b(?:banco|bancarios?|tarjeta|datos|pago|premio)\b",f):
            return ("SORTEO FICTICIO","Premio no verificado","No facilites datos bancarios")
    if re.search(r"\b(?:paquete|paqueteria|entrega|envio)\b",t):
        if re.search(r"\b(?:pago|tarjeta|enlace|entrega|paquete)\b",f):
            return ("AVISO FICTICIO","Pago inesperado por entrega","Verifica en la aplicación oficial")
    if re.search(r"\b(?:compraventa|tienda|compra|venta|pago)\b",t):
        if re.search(r"\b(?:pago|enlace|tarjeta|transferencia|plataforma)\b",f):
            return ("PAGO FICTICIO","Solicitud fuera de plataforma","Comprueba el destino del pago")
    if re.search(r"\b(?:voz|clonada|llamada|suplantacion)\b",t):
        if re.search(r"\b(?:voz|llamada|urgencia|dinero|verifica)\b",f):
            return ("LLAMADA SIMULADA","Identidad no verificada","Contacta por un canal conocido")
    if re.search(r"\b(?:sms|mensaje|whatsapp)\b",t):
        if re.search(r"\b(?:enlace|codigo|mensaje|verificacion|sms)\b",f):
            return ("MENSAJE FICTICIO","Petición de código o enlace","No compartas códigos de acceso")
    return None

def dibujar(d,ancho,alto,tema,frase,fuente):
    if alto<=480:return False
    datos=panel(tema,frase)
    if not datos:return False
    y0=95;y1=min(340,alto-300)
    d.rounded_rectangle((24,y0,ancho-24,y1),radius=18,fill=(5,25,42,235),outline=(78,225,222,255),width=3)
    d.text((40,y0+12),"RECREACIÓN · NO REAL",font=fuente(19),fill="#8AF5E7")
    y=y0+47
    for i,txt in enumerate(datos):
        size=25
        while size>14 and d.textlength(txt,font=fuente(size))>ancho-82:size-=1
        d.text((40,y),txt,font=fuente(size),fill="#FFDA86" if i==1 else "#FFFFFF")
        y+=48
    return True
