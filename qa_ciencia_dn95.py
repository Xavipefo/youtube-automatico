"""DN-95: vetos científicos/gramaticales de alta confianza.

Esta lista deliberadamente corta NO verifica la veracidad de cualquier guion.
Las señales se basan en errores observados en la generación privada
"Qué sabemos sobre las tormentas de Júpiter" del 23-11-2026.

Fuentes para los conceptos:
https://science.nasa.gov/jupiter/jupiter-facts/
https://www.missionjuno.swri.edu/jupiter/atmosphere
"""
import re
import unicodedata


def normalizar(texto):
    cadena=unicodedata.normalize("NFKD",str(texto or "").casefold())
    cadena="".join(c for c in cadena if not unicodedata.combining(c))
    return re.sub(r"\s+"," ",cadena).strip()


def errores_verificables(tema,guion):
    """Detecta incongruencias evidentes; requiere revisión humana adicional."""
    t=normalizar(tema)
    g=normalizar(guion)
    errores=[]
    for patron,descripcion in (
        (r"\blas anillos\b", "Concordancia errónea: «las anillos»"),
        (r"\blos manchas\b", "Concordancia errónea: «los manchas»"),
        (r"\bel nubes\b", "Concordancia errónea: «el nubes»"),
    ):
        if re.search(patron,g):
            errores.append(descripcion)
    if re.search(r"\b(?:jupiter|gran mancha roja)\b",t):
        if re.search(r"\bgrandes burbujas de aire caliente\b",g):
            errores.append(
                "Júpiter: no reducir las tormentas a «burbujas de aire caliente» "
                "sin explicar los vórtices, las bandas nubosas y la composición gaseosa."
            )
        if re.search(r"\banillos? (?:de color )?rojiz[oa]s?\b",g):
            errores.append(
                "Júpiter: distinguir bandas nubosas, vórtices y la Gran Mancha Roja "
                "de los anillos físicos del planeta."
            )
    if re.search(r"\b(?:aire|gas)\b[^.!?]{0,120}\b(?:se convierte|se transforma)\s+en\s+nubes\b",g):
        errores.append(
            "Formación de nubes: aclarar que condensan sustancias, "
            "no que todo el aire se transforme en nubes."
        )
    return errores
