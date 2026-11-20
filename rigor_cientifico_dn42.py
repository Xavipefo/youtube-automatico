"""DN-42: guardarraíles científicos verificables para temas específicos.

No es un fact-checker general. Solo identifica confusiones explícitas y
conocidas y pide generar de nuevo un guion antes de narrarlo.
"""
import re
import unicodedata


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto).casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def instrucciones_tema(tema):
    t = normalizar(tema)
    if "radiacion termica" in t or "radiacion infrarroja" in t:
        return (
            "RIGOR DN-42: La radiación térmica es electromagnética. "
            "Todo cuerpo a temperatura superior a 0 kelvin emite radiación; "
            "a temperaturas cotidianas, gran parte está en el infrarrojo. "
            "Puede propagarse por el vacío. No confundas radiación con "
            "conducción (contacto) ni convección (movimiento de fluidos). "
            "Una pared puede calentar el aire por transferencia térmica, "
            "pero ese proceso no demuestra por sí solo radiación. "
            "Una cámara térmica detecta radiación infrarroja; "
            "no afirmes que mide directamente todo el calor. "
            "Evita explicar la emisión como simples moléculas que "
            "vibran y propagan 'luz invisible'."
        )
    return ""


def errores_especificos(tema, guion):
    t = normalizar(tema)
    if not ("radiacion termica" in t or "radiacion infrarroja" in t):
        return []
    g = normalizar(guion)
    errores = []
    if re.search(
        r"\b(?:calor|radiacion).{0,110}\b"
        r"(?:suelo|paredes|pared).{0,120}\b"
        r"(?:transmite|transmitido|pasa)\b.{0,30}\bal aire\b",
        g, re.DOTALL,
    ) or re.search(r"calor del suelo o de las paredes se transmite directamente al aire", g):
        errores.append(
            "Se confunde el calentamiento del aire por conducción/convección "
            "con radiación térmica"
        )
    if re.search(r"vibraciones.{0,70}se propagan como luz invisible", g):
        errores.append(
            "La explicación molecular simplifica incorrectamente "
            "la emisión electromagnética"
        )
    return errores
