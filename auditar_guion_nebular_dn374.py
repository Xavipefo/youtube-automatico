#!/usr/bin/env python3
"""DN-37.4: auditoría editorial orientativa de Shorts de Dato Nebular.

No invoca IA, no altera narraciones ni publica. Analiza el guion terminado y
escribe un informe JSON para futuras mejoras editoriales.
"""

import argparse
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CARPETA = RAIZ / "guiones"
INFORME = CARPETA / "auditoria_guion_dn374.json"

PALABRAS_VACIAS = {
    "a", "al", "ante", "con", "de", "del", "desde", "el", "ella", "en",
    "es", "esta", "este", "estos", "hay", "la", "las", "lo", "los",
    "mas", "no", "o", "para", "por", "que", "se", "si", "sin", "son",
    "su", "sus", "un", "una", "uno", "unos", "unas", "y", "ya",
    "como", "cual", "cuando", "donde", "puede", "pueden", "funciona",
    "funcionan", "estudia", "estudian", "estudiar", "hace", "hacen",
}

ENTRADAS_VACIAS = (
    "sabias que", "hoy vamos", "en este video", "en este short",
    "te voy a explicar", "vamos a hablar", "vamos a descubrir",
    "quedate hasta el final", "no te lo vas a creer", "preparate para",
    "lo que nadie te cuenta", "en el mundo de la ciencia",
    "desde tiempos inmemoriales", "alguna vez te has preguntado",
)

FINALES_VACIOS = (
    "y eso es todo", "ahora ya lo sabes", "la ciencia es fascinante",
    "que te ha parecido", "dejalo en comentarios", "suscribete",
    "dale like", "no olvides seguir", "que opinas",
)


# ==========================================
# NORMALIZACION
# ==========================================

def normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto).casefold())
    texto = "".join(
        c for c in texto if unicodedata.category(c) != "Mn"
    )
    return re.sub(
        r"\s+",
        " ",
        re.sub(r"[^a-z0-9]+", " ", texto)
    ).strip()


def palabras(texto):
    return re.findall(
        r"[\wÁÉÍÓÚÜÑáéíóúüñ]+",
        texto,
        re.UNICODE
    )


def frases_del_guion(texto):
    # División orientativa, no análisis lingüístico completo.
    partes = re.split(
        r"(?<=[.!?…])\s+",
        texto.strip()
    )
    return [
        parte.strip()
        for parte in partes
        if parte.strip()
    ]


def raices_clave(texto):
    claves = set()

    for palabra in normalizar(texto).split():

        if (
            len(palabra) < 4
            or palabra in PALABRAS_VACIAS
        ):
            continue

        clave = (
            palabra[:5]
            if len(palabra) >= 7
            else palabra.rstrip("s")
        )

        claves.add(clave)

    return claves


def semejanza(a, b):
    x = raices_clave(a)
    y = raices_clave(b)

    if len(x) < 3 or len(y) < 3:
        return 0.0

    return (
        len(x & y) / len(x | y)
        if x | y
        else 0.0
    )


# ==========================================
# AUDITORIA EDITORIAL
# ==========================================

def auditar(tema, guion):

    if (
        not isinstance(tema, str)
        or not tema.strip()
    ):
        raise ValueError(
            "Falta el tema del Short"
        )

    if (
        not isinstance(guion, str)
        or not guion.strip()
    ):
        raise ValueError(
            "Falta el guion del Short"
        )

    oraciones = frases_del_guion(guion)

    inicio = (
        oraciones[0]
        if oraciones
        else ""
    )

    cierre = (
        oraciones[-1]
        if oraciones
        else ""
    )

    numero_palabras = len(
        palabras(guion)
    )

    palabras_inicio = len(
        palabras(inicio)
    )

    avisos = []
    nota = 100

    def avisar(codigo, descripcion, penalizacion):

        nonlocal nota

        nota -= penalizacion

        avisos.append({
            "codigo": codigo,
            "detalle": descripcion,
            "impacto_heuristico": penalizacion,
        })

    # ======================================
    # LONGITUD DEL GUION
    # ======================================

    # El generador permite 55-110 palabras.
    # El objetivo editorial es 65-85.

    if numero_palabras < 65:

        avisar(
            "guion_breve",
            "El objetivo editorial es 65-85 palabras.",
            6
        )

    elif numero_palabras > 85:

        avisar(
            "guion_largo",
            "El objetivo editorial es 65-85 palabras.",
            6
        )

    # ======================================
    # NUMERO DE FRASES
    # ======================================

    if not 4 <= len(oraciones) <= 6:

        avisar(
            "cantidad_frases",
            "El prompt recomienda entre 4 y 6 frases; "
            "el conteo es aproximado.",
            5
        )

    # ======================================
    # GANCHO INICIAL
    # ======================================

    if palabras_inicio > 18:

        avisar(
            "gancho_largo",
            "La primera frase supera 18 palabras.",
            15
        )

    elif palabras_inicio > 12:

        avisar(
            "gancho_extenso",
            "La primera frase supera 12 palabras.",
            5
        )

    if palabras_inicio <= 3:

        avisar(
            "gancho_muy_breve",
            "Revisar que el gancho tenga contexto.",
            4
        )

    # ======================================
    # DETECTAR INTRODUCCIONES GENERICAS
    # ======================================

    if normalizar(inicio).startswith(
        ENTRADAS_VACIAS
    ):

        avisar(
            "gancho_generico",
            "El Short empieza con una fórmula de relleno.",
            20
        )

    # ======================================
    # RELEVANCIA DEL TEMA EN EL INICIO
    # ======================================

    tema_claves = raices_clave(tema)

    inicio_claves = raices_clave(
        " ".join(oraciones[:2])
    )

    coincidencias = sorted(
        tema_claves & inicio_claves
    )

    if (
        tema_claves
        and not coincidencias
    ):

        avisar(
            "tema_tardio",
            "No se reconoce una palabra clave del tema "
            "en las dos primeras frases; "
            "revisar manualmente.",
            12
        )

    # ======================================
    # DETECTAR SUSPENSE ARTIFICIAL
    # ======================================

    if len(oraciones) >= 2:

        segunda = normalizar(
            oraciones[1]
        )

        if segunda.startswith((
            "pero espera",
            "y eso no es todo",
            "lo mas interesante es que",
            "lo sorprendente viene ahora",
            "antes de contartelo",
        )):

            avisar(
                "respuesta_retrasada",
                "La segunda frase parece retrasar "
                "la explicación.",
                14
            )

    # ======================================
    # EVALUAR CIERRE
    # ======================================

    if normalizar(cierre).startswith(
        FINALES_VACIOS
    ):

        avisar(
            "cierre_generico",
            "El cierre no aporta una "
            "conclusión científica.",
            14
        )

    # ======================================
    # DETECTAR POSIBLES REPETICIONES
    # ======================================

    for i in range(
        len(oraciones) - 1
    ):

        if semejanza(
            oraciones[i],
            oraciones[i + 1]
        ) >= 0.72:

            avisar(
                "posible_repeticion",
                f"Las frases {i+1} y {i+2} "
                "parecen repetir conceptos.",
                9
            )

    # ======================================
    # OBSERVAR DENSIDAD DEL VOCABULARIO
    # ======================================

    largas = sorted({
        normalizar(x)
        for x in palabras(guion)
        if len(normalizar(x)) >= 15
    })

    if len(largas) >= 4:

        avisar(
            "vocabulario_denso",
            "Hay varias palabras extensas; "
            "conviene revisar si se explican.",
            4
        )

    # ======================================
    # CALCULAR VALORACION ORIENTATIVA
    # ======================================

    nota = max(
        0,
        min(100, nota)
    )

    if nota >= 85:
        nivel = "sin_avisos_importantes"

    elif nota >= 65:
        nivel = "revisar_si_es_posible"

    else:
        nivel = "revision_editorial_recomendada"

    # ======================================
    # CREAR INFORME
    # ======================================

    return {
        "fase": "DN-37.4",
        "canal": "dato_nebular",

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "tema": tema.strip(),

        "palabras": numero_palabras,

        "frases_aproximadas": len(
            oraciones
        ),

        "palabras_primera_frase": palabras_inicio,

        "primera_frase": inicio,

        "palabras_clave_detectadas_inicio": coincidencias,

        "valoracion_heuristica": nota,

        "nivel": nivel,

        "avisos": avisos,

        "guion_modificado": False,

        "publicacion_bloqueada": False,

        "llamadas_ia_adicionales": 0,

        "nota_metodologica": (
            "La puntuación es un indicador editorial "
            "aproximado; no mide retención real "
            "ni verifica la exactitud científica."
        ),
    }


# ==========================================
# AUTOPRUEBA SEGURA
# ==========================================

def autoprueba():

    bueno = auditar(
        "Por qué flotan los barcos",

        "¿Por qué flotan los barcos? "
        "El agua ejerce un empuje hacia arriba "
        "sobre la parte sumergida del casco. "
        "Si ese empuje equilibra el peso "
        "total del barco, la embarcación puede "
        "mantenerse a flote incluso cuando "
        "está construida con acero. "
        "La forma hueca del casco permite "
        "desplazar una gran cantidad de agua "
        "sin que la densidad media del "
        "conjunto sea demasiado alta. "
        "Por eso, no basta con saber de qué "
        "material está hecho: también importa "
        "su forma."
    )

    malo = auditar(
        "Por qué flotan los barcos",

        "Hoy vamos a hablar de los barcos. "
        "Pero espera, lo importante viene "
        "después. Todo esto es muy interesante. "
        "Y eso es todo."
    )

    assert bueno["canal"] == "dato_nebular"

    assert bueno["guion_modificado"] is False

    assert (
        bueno["valoracion_heuristica"]
        > malo["valoracion_heuristica"]
    )

    assert "gancho_generico" in {
        x["codigo"]
        for x in malo["avisos"]
    }

    assert json.loads(
        json.dumps(bueno)
    )["fase"] == "DN-37.4"

    print(
        "DN-37.4: autoprueba correcta. "
        "No se han modificado archivos."
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--canal",
        choices=("dato_nebular",),
        required=True
    )

    parser.add_argument(
        "--autoprueba",
        action="store_true"
    )

    args = parser.parse_args()

    if args.autoprueba:

        autoprueba()
        return

    # ======================================
    # LOCALIZAR GUION Y TEMA
    # ======================================

    tema_ruta = (
        CARPETA / "tema_actual.txt"
    )

    guion_ruta = (
        CARPETA / "guion.txt"
    )

    if (
        not tema_ruta.is_file()
        or not guion_ruta.is_file()
    ):

        raise FileNotFoundError(
            "DN-37.4 requiere "
            "tema_actual.txt y guion.txt"
        )

    # ======================================
    # ANALIZAR EL GUION
    # ======================================

    informe = auditar(
        tema_ruta.read_text(
            encoding="utf-8"
        ),

        guion_ruta.read_text(
            encoding="utf-8"
        ),
    )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    CARPETA.mkdir(
        parents=True,
        exist_ok=True
    )

    temporal = INFORME.with_suffix(
        ".json.tmp"
    )

    temporal.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    os.replace(
        temporal,
        INFORME
    )

    # ======================================
    # RESULTADO EN GITHUB
    # ======================================

    print(
        "DN-37.4: auditoría completada. "
        f"Puntuación orientativa: "
        f"{informe['valoracion_heuristica']}/100; "
        f"avisos: {len(informe['avisos'])}; "
        "sin modificar el guion ni "
        "bloquear la publicación."
    )

    for aviso in informe["avisos"]:

        print(
            "AVISO:",
            aviso["codigo"],
            "-",
            aviso["detalle"]
        )


if __name__ == "__main__":
    main()
