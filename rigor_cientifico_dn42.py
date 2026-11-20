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
    if "isotopo" in t:
        return (
            "RIGOR DN-44 ISÓTOPOS: Explica que los isótopos de un elemento "
            "tienen el MISMO número de protones y distinto número de "
            "neutrones. El helio-3 tiene 2 protones y 1 neutrón; "
            "el helio-4 tiene 2 protones y 2 neutrones. "
            "No afirmes efectos sobre densidad del agua o dinámica "
            "de planetas sin una fuente identificable y verificable. "
            "Prohíbe afirmaciones sobre 'agua con helio-3' como si fuera "
            "un isótopo del agua. Distingue número másico de masa exacta "
            "y evita hechos espectaculares no verificados."
        )
    if "camello" in t or "dromedario" in t:
        return (
            "RIGOR DN-43 CAMELLOS: Los camellos pueden sudar, pero "
            "conservan agua permitiendo oscilaciones de la temperatura "
            "corporal y retrasando la sudoración intensa. "
            "Sus riñones producen poca orina muy concentrada; "
            "sus fosas nasales recuperan parte de la humedad exhalada. "
            "La joroba almacena grasa, no agua. "
            "NO digas que nunca sudan ni que pierden cero agua, "
            "ni que su sudor se forma en capas, ni uses expresiones "
            "incorrectas como 'alto nivel de sangre osmótica'. "
            "Utiliza frases accesibles y evita cifras sin una fuente."
        )
    return ""


def errores_especificos(tema, guion):
    t = normalizar(tema)
    g = normalizar(guion)
    errores = []
    if "isotopo" in t:
        if re.search(r"agua.{0,60}helio[ -]3|helio[ -]3.{0,70}agua", g):
            errores.append(
                "No se puede afirmar un efecto sobre el agua mezclada "
                "con helio-3 como propiedad general de los isótopos"
            )
        if re.search(r"interior de los planetas frios|dinamica de los fluidos", g):
            errores.append(
                "Afirmación planetaria especializada no verificada en "
                "un guion introductorio sobre isótopos"
            )
        return errores
    if "camello" in t or "dromedario" in t:
        if re.search(r"(?:no|nunca) (?:pierden agua por (?:la )?)?sud(?:an|oracion)", g):
            errores.append(
                "Los camellos sí pueden sudar: no se debe afirmar que nunca "
                "sudan o que no pierden agua por sudoración"
            )
        if re.search(r"sudor.{0,35}(?:en capas|se forman capas)", g):
            errores.append("No hay fundamento para el sudor formado en capas")
        if re.search(r"(?:alto nivel de sangre osmotica|sangre osmotica)", g):
            errores.append("La expresión 'sangre osmótica' no es una explicación científica")
        if re.search(r"piel gruesa reduce la evaporacion", g):
            errores.append("Atribuir esta función a la piel gruesa es una simplificación no respaldada")
        return errores
    if not ("radiacion termica" in t or "radiacion infrarroja" in t):
        return []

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
