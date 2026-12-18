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

# Semana 4-10 enero 2027: mapa exacto de temas aprobados. No ampliar
# reglas globales ni inferir material audiovisual no relacionado.
CATEGORIAS_ENERO_2027 = {
    "que debes comprobar antes de conectar una camara inteligente": "camaras",
    "como detectar una falsa tarjeta regalo digital": "tiendas",
    "por que debes revisar los permisos de accesibilidad del movil": "privacidad",
    "como comprar regalos digitales de reyes sin caer en fraudes": "tiendas",
    "como proteger los datos de los ninos en juguetes conectados": "juguetes",
    "como comprobar si un dispositivo nuevo recibe actualizaciones": "privacidad",
    "cinco ajustes de seguridad para tu nuevo movil de reyes": "privacidad",
    "como configurar una consola infantil de forma segura": "consolas",
    "que debes borrar antes de devolver un dispositivo electronico": "privacidad",
    "como identificar un falso correo de devolucion de un regalo": "correo",
    "que significa que una aplicacion utilice cifrado de extremo a extremo": "chats",
    "como detectar extensiones de navegador que recopilan demasiados datos": "enlaces",
    "que son los ataques mediante notificaciones push fraudulentas": "sms",
    "como proteger tus cuentas con llaves fisicas de seguridad": "llaves",
    "que datos puede recopilar un robot domestico": "robots",
    "como comprobar los permisos de una aplicacion de teclado": "privacidad",
    "por que debes separar los dispositivos iot de tu red principal": "wifi",
    "como revocar el acceso de aplicaciones conectadas a tus cuentas": "privacidad",
    "que hacer antes de vender tu antiguo reloj inteligente": "relojes"
}

def clasificar(normalizado):
    if normalizado in CATEGORIAS_ENERO_2027:
        return CATEGORIAS_ENERO_2027[normalizado]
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
