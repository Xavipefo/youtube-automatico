"""
Alerta Binaria - AB-10
Auditoria editorial previa al montaje.

Uso:
python revisar_guion_alerta.py --canal alerta_binaria

No utiliza APIs.
No modifica el guion.
No publica contenido.
No afecta a Dato Nebular.
"""

import argparse
import json
import os
import re
import unicodedata

from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACION
# ==========================================

RAIZ = Path(__file__).resolve().parent

GUION = RAIZ / "guiones/guion.txt"
TEMA = RAIZ / "guiones/tema_actual.txt"

REPORTE = (
    RAIZ / "guiones/informe_editorial_alerta.json"
)


# ==========================================
# CIERRES AUTOMATICOS DEL CANAL
# ==========================================

CIERRES_AUTOMATICOS = (

    "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital.",

    "Sigue a Alerta Binaria para proteger mejor tu privacidad.",

    "Descubre más consejos de ciberseguridad en Alerta Binaria.",

)


# ==========================================
# PALABRAS GENERICAS
# ==========================================

PALABRAS_VACIAS = {

    "como", "cuando", "donde", "porque",
    "para", "desde", "sobre", "entre",
    "ante", "este", "esta", "estos",
    "estas", "cual", "cuales",
    "puede", "pueden", "hacer",
    "evitar", "reconocer", "identificar",
    "funciona", "funcionan",
    "seguridad", "digital", "digitales",
    "online", "internet",
    "riesgo", "riesgos",
    "que", "una", "uno", "unos",
    "unas", "los", "las",
    "del", "con", "por",
    "sin", "sus", "tus",
    "son", "ser", "hay", "mas",

}


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9]+",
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
            "No se puede leer "
            f"{ruta.relative_to(RAIZ)}: {error}"
        )

        return ""

    if not contenido:

        errores.append(
            "Archivo vacío: "
            f"{ruta.relative_to(RAIZ)}"
        )

    return contenido


# ==========================================
# IDENTIFICAR CIERRE AUTOMATICO
# ==========================================

def separar_cierre(guion):

    for frase in CIERRES_AUTOMATICOS:

        if guion.endswith(frase):

            cuerpo = guion[
                :-len(frase)
            ].strip()

            return cuerpo, frase

    return guion, ""


# ==========================================
# SEPARAR FRASES
# ==========================================

def frases_de(texto):

    texto = " ".join(
        texto.split()
    )

    return [

        frase.strip()

        for frase in re.split(
            r"(?<=[.!?])\s+",
            texto
        )

        if frase.strip()

    ]


# ==========================================
# COMPROBAR RELACION CON EL TEMA
# ==========================================

def coincidencia_tema(tema, narracion):

    claves = {

        palabra

        for palabra in normalizar(
            tema
        ).split()

        if (
            len(palabra) >= 4
            and palabra not in PALABRAS_VACIAS
        )

    }

    palabras_guion = set(
        normalizar(narracion).split()
    )

    presentes = sorted(
        claves & palabras_guion
    )

    return sorted(claves), presentes


# ==========================================
# REVISION EDITORIAL
# ==========================================

def revisar(tema, guion):

    errores = []
    avisos = []

    narracion, cierre = separar_cierre(
        guion
    )

    palabras = guion.split()

    palabras_cuerpo = narracion.split()

    frases = frases_de(
        narracion
    )

    # ======================================
    # EXTENSION
    # ======================================

    if not 40 <= len(palabras) <= 160:

        errores.append(
            "Longitud incompatible con AB-8: "
            f"{len(palabras)} palabras. "
            "Se admiten entre 40 y 160."
        )

    elif not 70 <= len(palabras) <= 115:

        avisos.append(
            "Extensión fuera del objetivo: "
            f"{len(palabras)} palabras. "
            "Se recomiendan aproximadamente "
            "70-115 incluyendo el cierre."
        )

    # ======================================
    # ESTRUCTURA
    # ======================================

    if len(frases) < 3:

        errores.append(
            "El cuerpo del guion tiene "
            "menos de tres frases completas."
        )

    if not narracion:

        errores.append(
            "El cuerpo de la narración está vacío."
        )

    # ======================================
    # RESTOS DEL MODELO
    # ======================================

    patrones = (

        r"<think\b|</think>|"
        r"<\|im_start\|>|<\|im_end\|>",

        r"(?i)\bloading model\b|"
        r"\bprompt eval\b|"
        r"\btokens predicted\b",

        r"(?i)\b(?:tema obligatorio|"
        r"reglas obligatorias|"
        r"tu tarea es)\b",

        r"(?i)\btruncated\b|```",

    )

    for patron in patrones:

        if re.search(
            patron,
            guion
        ):

            errores.append(
                "El guion contiene etiquetas "
                "o instrucciones técnicas."
            )

            break

    # ======================================
    # GANCHO INICIAL
    # ======================================

    primera = (
        frases[0]
        if frases
        else ""
    )

    palabras_gancho = len(
        primera.split()
    )

    if (
        primera
        and not 5 <= palabras_gancho <= 18
    ):

        avisos.append(
            "La primera frase contiene "
            f"{palabras_gancho} palabras. "
            "Conviene un gancho de 6-12."
        )

    # ======================================
    # GANCHOS GENERICOS
    # ======================================

    ganchos_genericos = (

        "sabias que",
        "hoy vamos a",
        "en este video",
        "te voy a explicar",
        "quedate hasta el final",
        "no te lo vas a creer",

    )

    primera_normalizada = normalizar(
        primera
    )

    if any(
        primera_normalizada.startswith(
            expresion
        )

        for expresion in ganchos_genericos
    ):

        avisos.append(
            "La apertura utiliza un "
            "gancho genérico."
        )

    # ======================================
    # FRASES DEMASIADO LARGAS
    # ======================================

    frases_largas = [

        frase

        for frase in frases

        if len(frase.split()) > 34

    ]

    if frases_largas:

        avisos.append(
            f"Hay {len(frases_largas)} "
            "frases de más de 34 palabras."
        )

    # ======================================
    # FRASES REPETIDAS
    # ======================================

    normalizadas = [

        normalizar(frase)

        for frase in frases

        if len(frase.split()) >= 4

    ]

    if len(normalizadas) != len(
        set(normalizadas)
    ):

        errores.append(
            "El guion contiene frases repetidas."
        )

    # ======================================
    # CIERRE AUTOMATICO
    # ======================================

    if not cierre:

        avisos.append(
            "No se reconoce el cierre "
            "automático habitual del canal."
        )

    # ======================================
    # RELACION CON EL TEMA
    # ======================================

    claves, presentes = coincidencia_tema(
        tema,
        narracion
    )

    if claves and not presentes:

        avisos.append(
            "No hay coincidencia literal entre "
            "las palabras clave del tema "
            "y el guion. Revisar coherencia."
        )

    # ======================================
    # CIFRAS SIN VERIFICAR
    # ======================================

    if re.search(
        r"\b\d+(?:[.,]\d+)?\s*%",
        narracion
    ):

        avisos.append(
            "Hay porcentajes: comprobar "
            "fuente y contexto."
        )

    # ======================================
    # AFIRMACIONES ABSOLUTAS
    # ======================================

    if re.search(
        (
            r"(?i)\b(?:garantiza|"
            r"garantizado|infalible|"
            r"100% seguro)\b"
        ),
        narracion
    ):

        avisos.append(
            "Revisar si el guion promete "
            "protección absoluta."
        )

    # ======================================
    # GENERAR RESULTADO
    # ======================================

    return {

        "canal": "alerta_binaria",

        "fase": "AB-10",

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "estado": (
            "bloqueado"
            if errores
            else "apto_editorialmente"
        ),

        "tema": tema,

        "palabras_total": len(
            palabras
        ),

        "palabras_cuerpo": len(
            palabras_cuerpo
        ),

        "numero_frases": len(
            frases
        ),

        "palabras_primera_frase": (
            palabras_gancho
        ),

        "cierre_automatico_identificado": (
            bool(cierre)
        ),

        "palabras_clave_tema": claves,

        "coincidencias_tema": presentes,

        "errores": errores,

        "avisos": avisos,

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

    canal_entorno = os.getenv(
        "CANAL",
        "alerta_binaria"
    )

    if canal_entorno != args.canal:

        raise SystemExit(
            "Bloqueado: el canal no coincide "
            "con el entorno."
        )

    errores_lectura = []

    tema = leer(
        TEMA,
        errores_lectura
    )

    guion = leer(
        GUION,
        errores_lectura
    )

    resultado = revisar(
        tema,
        guion
    )

    # ======================================
    # INCORPORAR ERRORES DE LECTURA
    # ======================================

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
    # BLOQUEAR SI EXISTEN ERRORES
    # ======================================

    if resultado["errores"]:

        raise SystemExit(
            "AB-10: guion bloqueado. "
            "Consulta el informe editorial."
        )

    print(
        "AB-10: revisión editorial superada.",
        flush=True
    )


if __name__ == "__main__":
    main()
