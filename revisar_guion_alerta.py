"""Alerta Binaria — AB-19.2: auditoría editorial previa a voz y vídeo.

Uso: python revisar_guion_alerta.py --canal alerta_binaria
No usa APIs, no modifica el guion y no publica contenidos.

Los errores estructurales y las instrucciones inseguras inequívocas bloquean.
Las sospechas de imprecisión generan AVISOS para revisión humana.
"""

import argparse
import json
import os
import re
import unicodedata

from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACIÓN
# ==========================================

RAIZ = Path(__file__).resolve().parent

GUION = RAIZ / "guiones/guion.txt"
TEMA = RAIZ / "guiones/tema_actual.txt"

REPORTE = (
    RAIZ / "guiones/informe_editorial_alerta.json"
)


# ==========================================
# CIERRES AUTOMÁTICOS
# ==========================================

# Deben coincidir con los cierres del
# generador generar_guion_local.py.

CIERRES_AUTOMATICOS = (
    "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital.",
    "Sigue a Alerta Binaria para proteger mejor tu privacidad.",
    "Descubre más consejos de ciberseguridad en Alerta Binaria.",
)


# ==========================================
# PALABRAS GENÉRICAS
# ==========================================

PALABRAS_VACIAS = {
    "que", "como", "cuando", "donde", "cual",
    "porque", "antes", "tras", "entre",
    "para", "sobre", "desde", "ante",
    "hacia", "evitar", "utilizar", "seguir",
    "hacer", "conocer", "saber", "comprobar",
    "identificar", "detectar", "reconocer",
    "confiar", "conviene", "puedes", "pueden",
    "debemos", "debes", "esta", "este",
    "estos", "estas", "ellas", "ellos",
    "cuales", "unos", "unas", "los", "las",
    "una", "uno", "del", "con", "por",
    "sin", "sus", "tus", "son", "ser",
    "hay", "mas", "muy", "digital",
    "digitales", "seguridad", "internet",
    "riesgo", "riesgos", "proteccion",
    "proteger", "medidas", "practicas",
}


# ==========================================
# AB-19.2: ALERTAS DE PRECISIÓN
# ==========================================

# Estas expresiones generan avisos.
# NO se consideran automáticamente falsas.

ALERTAS_DE_PRECISION = (

    (
        "codigo_falso",

        r"\b(?:codigo|codigos)\s+"
        r"(?:de\s+verificacion\s+)?"
        r"(?:falso|falsos|falsificado|falsificados)\b|"
        r"\bcodigo(?:\s+de\s+verificacion)?"
        r"(?:\s+\w+){0,12}"
        r"\s+(?:es|puede\s+ser)\s+fals[oa]\b",

        "Revisar la explicación de los códigos: "
        "un código auténtico también puede "
        "usarse en una estafa."
    ),

    (
        "codigo_en_app",

        r"\b(?:busca|buscar|encuentra|comprueba|"
        r"verifica|revisa)\s+"
        r"(?:el\s+|tu\s+|los\s+)?codigos?\s+"
        r"(?:de\s+verificacion\s+)?"
        r"(?:en|dentro\s+de)\s+"
        r"(?:la\s+|una\s+|tu\s+)?"
        r"(?:app|aplicacion)\b",

        "No todos los servicios muestran "
        "el código en su aplicación; "
        "revisa el consejo."
    ),

    (
        "https_confianza",

        r"\b(?:https|candado|certificado|"
        r"logo|logotipo)\b"
        r".{0,85}"
        r"\b(?:garantiza|demuestra|confirma)\b"
        r".{0,45}"
        r"\b(?:seguro|segura|legitimo|"
        r"legitima|autentico|autentica)\b",

        "HTTPS, candados, logotipos y "
        "certificados no demuestran por "
        "sí solos la legitimidad."
    ),

    (
        "promesa_absoluta",

        r"\b(?:100\s*%\s*segur[oa]|"
        r"infalible|proteccion\s+garantizada|"
        r"nunca\s+te\s+(?:estafaran|hackearan)|"
        r"garantiza\s+que\s+no)\b",

        "Evita promesas de protección "
        "absoluta o resultados garantizados."
    ),

    (
        "enlace_para_verificar",

        r"\b(?:pulsa|pincha|abre|sigue)\s+"
        r"(?:en|sobre\s+)?"
        r"(?:el\s+|un\s+)?enlace\b"
        r".{0,80}"
        r"\b(?:verificar|comprobar|confirmar)\b",

        "Comprobar que no se aconseja "
        "seguir un enlace sospechoso "
        "para verificar la identidad."
    ),

    (
        "tono_formal",

        r"\b(?:no\s+comparta|compruebe\s+usted|"
        r"revise\s+usted|usted|"
        r"tenga\s+cuidado\s+usted)\b",

        "El guion debe mantener el tuteo. "
        "Por ejemplo, utiliza «no compartas»."
    ),

    (
        "lenguaje_poco_natural",

        r"\b(?:el\s+look|no\s+confiados|"
        r"fake\s+news|haga\s+click|"
        r"tenga\s+precaucion)\b",

        "Revisar la naturalidad de esta "
        "expresión en español de España."
    ),
)


# ==========================================
# INSTRUCCIONES PELIGROSAS
# ==========================================

# Solo bloqueamos instrucciones formuladas
# claramente como órdenes inseguras.
#
# No bloqueamos menciones de lo que podría
# pedir un estafador ni consejos negativos
# como «No compartas tu código».

INSTRUCCIONES_PELIGROSAS = (

    (
        r"(?:^|[.!?;]\s+)"
        r"(?:comparte|envia|facilita|entrega|"
        r"reenvia)\s+"
        r"(?:tu\s+|el\s+|los\s+)?"
        r"(?:codigo|codigos)\s+"
        r"(?:de\s+verificacion\s+)?"
        r"(?:a\s+|con\s+|por\s+)"
        r"(?:un\s+|el\s+|la\s+)?"
        r"(?:desconocido|soporte|agente|asesor|"
        r"operador|chat|whatsapp|tercero)\b",

        "El guion recomienda compartir "
        "códigos de verificación con terceros."
    ),

    (
        r"(?:^|[.!?;]\s+)"
        r"(?:introduce|escribe|pega)\s+"
        r"(?:tu\s+|el\s+)?"
        r"codigo\s+"
        r"(?:de\s+verificacion\s+)?"
        r"(?:en|dentro\s+de)\s+"
        r"(?:el\s+|un\s+)?"
        r"(?:enlace|sitio|web|pagina)\s+"
        r"(?:recibido|sospechoso|desconocido)\b",

        "El guion indica introducir "
        "un código en un enlace o "
        "sitio sospechoso."
    ),
)


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9%]+",
        " ",
        texto
    ).strip()


# ==========================================
# LEER ARCHIVOS
# ==========================================

def leer(ruta, errores):

    try:

        contenido = ruta.read_text(
            encoding="utf-8"
        ).strip()

    except (OSError, UnicodeError) as error:

        errores.append(
            f"No se puede leer {ruta.name}: {error}"
        )

        return ""

    if not contenido:

        errores.append(
            f"El archivo {ruta.name} está vacío."
        )

    return contenido


# ==========================================
# SEPARAR CIERRE DEL CANAL
# ==========================================

def separar_cierre(guion):

    limpio = guion.strip()

    for cierre in CIERRES_AUTOMATICOS:

        if limpio.endswith(cierre):

            cuerpo = limpio[
                :-len(cierre)
            ].strip()

            return cuerpo, cierre

    return limpio, ""


# ==========================================
# DIVIDIR FRASES
# ==========================================

def frases_de(texto):

    return [
        x.strip()

        for x in re.split(
            r"(?<=[.!?;])\s+",
            " ".join(texto.split())
        )

        if x.strip()
    ]


# ==========================================
# EXTRAER PALABRAS DEL TEMA
# ==========================================

def tokens_clave(texto):

    """
    Coincidencia orientativa.

    No constituye una validación
    semántica ni factual.
    """

    resultado = set()

    for palabra in normalizar(texto).split():

        if (
            len(palabra) < 4
            or palabra in PALABRAS_VACIAS
        ):
            continue

        # Unificar plurales sencillos.

        if (
            palabra.endswith("es")
            and len(palabra) > 6
        ):

            palabra = palabra[:-2]

        elif (
            palabra.endswith("s")
            and len(palabra) > 5
        ):

            palabra = palabra[:-1]

        resultado.add(palabra)

    return resultado


# ==========================================
# AUDITORÍA EDITORIAL
# ==========================================

def revisar(tema, guion):

    errores = []
    avisos = []
    alertas = []

    narracion, cierre = separar_cierre(
        guion
    )

    frases = frases_de(
        narracion
    )

    total_palabras = len(
        guion.split()
    )

    palabras_cuerpo = len(
        narracion.split()
    )

    primera = (
        frases[0]
        if frases
        else ""
    )

    primeras_palabras = len(
        primera.split()
    )

    texto = normalizar(
        narracion
    )

    # ======================================
    # LONGITUD
    # ======================================

    if not 40 <= total_palabras <= 160:

        errores.append(
            "Longitud incompatible con AB-8: "
            f"{total_palabras} palabras (40–160)."
        )

    elif not 80 <= total_palabras <= 110:

        avisos.append(
            f"Extensión total {total_palabras}: "
            "objetivo aproximado 80–110 "
            "incluyendo el cierre."
        )

    # ======================================
    # CIERRE AUTOMÁTICO
    # ======================================

    if not cierre:

        avisos.append(
            "No se reconoce el cierre "
            "automático del canal."
        )

    # ======================================
    # LONGITUD DE LA NARRACIÓN
    # ======================================

    if not 60 <= palabras_cuerpo <= 115:

        avisos.append(
            "La narración principal contiene "
            f"{palabras_cuerpo} palabras; "
            "objetivo 70–90."
        )

    elif not 70 <= palabras_cuerpo <= 90:

        avisos.append(
            f"Narración de {palabras_cuerpo} "
            "palabras; preferibles 70–90."
        )

    # ======================================
    # ESTRUCTURA
    # ======================================

    if not narracion:

        errores.append(
            "La narración principal está vacía."
        )

    if len(frases) < 3:

        errores.append(
            "El cuerpo del guion necesita "
            "al menos tres frases."
        )

    elif not 5 <= len(frases) <= 9:

        avisos.append(
            "Se recomiendan entre "
            "5 y 7 frases principales."
        )

    # ======================================
    # ETIQUETAS DEL MODELO
    # ======================================

    patrones_tecnicos = (

        r"<\s*/?think\b|"
        r"<\|im_(?:start|end)\|>|```",

        r"\b(?:loading model|prompt eval|"
        r"tokens predicted|truncated)\b",

        r"\b(?:tema obligatorio|"
        r"reglas obligatorias|"
        r"tu tarea es|"
        r"como modelo de lenguaje|"
        r"formato de salida)\b",

    )

    if any(
        re.search(
            patron,
            guion,
            re.IGNORECASE
        )

        for patron in patrones_tecnicos
    ):

        errores.append(
            "El guion contiene instrucciones "
            "o etiquetas internas del modelo."
        )

    # ======================================
    # FRASES REPETIDAS
    # ======================================

    largas_normalizadas = [
        normalizar(frase)

        for frase in frases

        if len(frase.split()) >= 4
    ]

    if len(largas_normalizadas) != len(
        set(largas_normalizadas)
    ):

        errores.append(
            "El guion contiene una frase "
            "repetida literalmente."
        )

    # ======================================
    # GANCHO INICIAL
    # ======================================

    if (
        primera
        and not 5 <= primeras_palabras <= 18
    ):

        avisos.append(
            "El gancho contiene "
            f"{primeras_palabras} palabras; "
            "se recomiendan 6–14."
        )

    ganchos_genericos = (
        "sabias que",
        "hoy vamos a",
        "en este video",
        "te voy a explicar",
        "quedate hasta el final",
        "no te lo vas a creer",
    )

    if any(
        normalizar(primera).startswith(
            patron
        )

        for patron in ganchos_genericos
    ):

        avisos.append(
            "El gancho inicial "
            "es demasiado genérico."
        )

    # ======================================
    # FRASES DEMASIADO LARGAS
    # ======================================

    frases_largas = [
        frase

        for frase in frases

        if len(frase.split()) > 32
    ]

    if frases_largas:

        avisos.append(
            f"Hay {len(frases_largas)} "
            "frases con más de 32 palabras."
        )

    # ======================================
    # RELACIÓN CON EL TEMA
    # ======================================

    claves = tokens_clave(
        tema
    )

    presentes = sorted(
        claves & tokens_clave(narracion)
    )

    if claves and not presentes:

        avisos.append(
            "No se detecta coincidencia "
            "literal clara con el tema; "
            "revisar el enfoque."
        )

    # ======================================
    # DETECTAR MEDIDAS DE PROTECCIÓN
    # ======================================

    verbos_accion = (
        "comprueba",
        "revisa",
        "verifica",
        "contacta",
        "accede",
        "abre",
        "activa",
        "utiliza",
        "usa",
        "desconfia",
        "bloquea",
        "cambia",
        "actualiza",
        "denuncia",
        "no compartas",
        "no pulses",
        "no abras",
        "no facilites",
        "no introduzcas",
        "no respondas",
        "consulta",
        "asegurate",
        "confirma",
        "entra",
    )

    if not any(
        re.search(
            rf"\b{re.escape(verbo)}\b",
            texto
        )

        for verbo in verbos_accion
    ):

        avisos.append(
            "No se detecta una medida "
            "de protección concreta; "
            "revisar el cierre."
        )

    # ======================================
    # DETECTAR IMPRECISIONES
    # ======================================

    for codigo, patron, explicacion in (
        ALERTAS_DE_PRECISION
    ):

        if re.search(
            patron,
            texto,
            re.IGNORECASE | re.DOTALL
        ):

            alertas.append({
                "codigo": codigo,
                "nivel": "revision",
                "explicacion": explicacion
            })

            avisos.append(
                explicacion
            )

    # ======================================
    # DETECTAR CONSEJOS PELIGROSOS
    # ======================================

    # Conservar los signos de puntuación
    # para identificar órdenes directas.

    texto_con_puntuacion = (
        unicodedata.normalize(
            "NFD",
            narracion.casefold()
        )
    )

    texto_con_puntuacion = "".join(
        c for c in texto_con_puntuacion

        if unicodedata.category(c) != "Mn"
    )

    for patron, explicacion in (
        INSTRUCCIONES_PELIGROSAS
    ):

        if re.search(
            patron,
            texto_con_puntuacion,
            re.IGNORECASE
        ):

            errores.append(
                explicacion
            )

    # ======================================
    # ESTADÍSTICAS SIN VERIFICAR
    # ======================================

    if re.search(
        r"\b\d+(?:[.,]\d+)?\s*%",
        narracion
    ):

        avisos.append(
            "Hay un porcentaje; necesita "
            "comprobación externa."
        )

    if re.search(
        r"\b(?:segun\s+un\s+estudio|"
        r"millones\s+de\s+personas)\b",
        texto
    ):

        avisos.append(
            "Se menciona una estadística "
            "o estudio que requiere fuente."
        )

    # ======================================
    # GENERAR INFORME
    # ======================================

    return {
        "canal": "alerta_binaria",

        "fase": "AB-19.2",

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "estado": (
            "bloqueado"
            if errores
            else "apto_editorialmente"
        ),

        "tema": tema,

        "palabras_total": total_palabras,

        "palabras_cuerpo": palabras_cuerpo,

        "numero_frases": len(frases),

        "palabras_primera_frase": (
            primeras_palabras
        ),

        "cierre_automatico_identificado": (
            bool(cierre)
        ),

        "palabras_clave_tema": sorted(
            claves
        ),

        "coincidencias_tema": presentes,

        "alertas_de_precision": alertas,

        "errores": errores,

        "avisos": list(
            dict.fromkeys(avisos)
        ),

        "requiere_revision_humana": True,

        "verificacion_factual_automatica": False,
    }


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        required=True,
        choices=["alerta_binaria"]
    )

    args = parser.parse_args()

    # ======================================
    # PROTEGER OTROS CANALES
    # ======================================

    if os.environ.get(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise SystemExit(
            "Canal incorrecto: este revisor "
            "solo sirve para Alerta Binaria."
        )

    # ======================================
    # LEER ARCHIVOS
    # ======================================

    errores_lectura = []

    tema = leer(
        TEMA,
        errores_lectura
    )

    guion = leer(
        GUION,
        errores_lectura
    )

    # ======================================
    # REVISAR GUION
    # ======================================

    resultado = revisar(
        tema,
        guion
    )

    resultado["errores"] = (
        errores_lectura
        + resultado["errores"]
    )

    if resultado["errores"]:

        resultado["estado"] = "bloqueado"

    # ======================================
    # GUARDAR INFORME
    # ======================================

    REPORTE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORTE.write_text(
        json.dumps(
            resultado,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        json.dumps(
            resultado,
            ensure_ascii=False,
            indent=2
        ),
        flush=True
    )

    # ======================================
    # BLOQUEAR SI HAY ERRORES
    # ======================================

    if resultado["errores"]:

        raise SystemExit(
            "AB-19.2: guion bloqueado; "
            "revisa el informe editorial."
        )

    print(
        "AB-19.2: controles editoriales "
        "superados; avisos en el informe.",
        flush=True
    )


if __name__ == "__main__":
    main()
