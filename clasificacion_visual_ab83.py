"""AB-83: clasificación explícita de situaciones digitales ambiguas.
No convierte fotografías ilustrativas en pruebas de un fraude. Para amenazas
sobre contenido íntimo solo se buscan dispositivos y mensajería neutros.
"""
import re

REGLAS=(
    (r"\b(?:anuncios?|ofertas?|alquileres?)\b",r"\b(?:vacaciones|alojamiento|apartamento)\b","enlaces"),
    (r"\b(?:fotos?|imagenes?|contenido|videos?)\s+intim[oa]s?\b",r"\b(?:envio|difusion|consentimiento|amenaza|chantaje|publicacion)\b","chats"),
    (r"\b(?:bizum|pago movil)\b",r"\b(?:pago|notificacion|transferencia|solicitud|fals[oa])\b","sms_banco"),
    (r"\b(?:codigo|codigos)\s+(?:de\s+)?(?:verificacion|acceso|seguridad|autenticacion)\b",r".+","sms"),
    (r"\b(?:envio|paquete|entrega|paqueteria)\b",r"\b(?:retenid[oa]s?|aduanas?|notificacion|seguimiento)\b","sms"),
    (r"\b(?:encuestas?|formularios?)\b",r"\b(?:regalos?|premios?|datos|recompensas?)\b","enlaces"),
    (r"\b(?:curso|cursos|inscripcion|matricula)\b",r"\b(?:transferencia|pago|urgente|abono)\b","tiendas"),
    (r"\b(?:eventos?|conciertos?|entradas?)\b",r"\b(?:pago|transferencia|fals[oa]|entradas)\b","tiendas"),
)

def clasificar(normalizado):
    from visuales_navidad_2026 import categoria_alerta
    categoria = categoria_alerta(normalizado)
    if categoria:
        return categoria
    for objeto,contexto,categoria in REGLAS:
        if re.search(objeto,normalizado) and re.search(contexto,normalizado):
            return categoria
    return None

def consultas_especificas(tema,categoria):
    from visuales_navidad_2026 import consultas, categoria_alerta
    if categoria_alerta(tema) == categoria:
        nav = consultas("alerta_binaria", tema)
        if nav:
            return nav
    # No buscar contenido íntimo ni ejemplos de extorsión reales.
    if categoria=="chats" and re.search(r"\bintim[oa]s?\b",tema):
        return [("person messaging on smartphone",("phone","smartphone","message","chat"))]
    if categoria=="sms_banco" and "bizum" in tema:
        return [("mobile payment notification smartphone",("phone","mobile","smartphone","payment"))]
    if categoria=="sms" and "codigo" in tema:
        return [("two factor authentication smartphone",("phone","smartphone","authentication","code"))]
    if categoria=="sms" and re.search(r"\b(?:retenid[oa]s?|aduanas?)\b",tema):
        return [("person checking delivery notification smartphone",("phone","smartphone","notification"))]
    if categoria=="enlaces" and re.search(r"\b(?:encuesta|formulario)\b",tema):
        return [("person filling online form laptop",("laptop","computer","form"))]
    if categoria=="tiendas" and re.search(r"\b(?:curso|inscripcion|evento|invitacion)\b",tema):
        return [("person checking online payment laptop",("payment","laptop","computer","card"))]
    if categoria=="enlaces" and re.search(r"\b(?:vacaciones|alojamiento|apartamento)\b",tema):
        return [("person browsing travel booking website laptop",("laptop","computer","website","browser"))]
    return []
