"""Auditoría editorial de documentales de Dato Nebular.

Se ejecuta después de generar la narración definitiva.
Detecta problemas estructurales y posibles defectos narrativos.

No verifica automáticamente los hechos científicos.
Los documentales siguen requiriendo revisión humana.
"""

import json
import re
import sys
import unicodedata

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACION
# ==========================================

BASE = Path(__file__).resolve().parent

TRABAJO = BASE / "videos_largos" / "trabajo"

INFORME = TRABAJO / "auditoria_editorial.json"

REVISION = TRABAJO / "revision_editorial.txt"


# ==========================================
# LEER ARCHIVOS
# ==========================================

def leer_json(nombre):

    ruta = TRABAJO / nombre

    return json.loads(
        ruta.read_text(encoding="utf-8")
    )


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        texto.casefold()
    )

    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )

    texto = re.sub(
        r"[^a-z0-9\s]",
        " ",
        texto
    )

    return re.sub(
        r"\s+",
        " ",
        texto
    ).strip()


# ==========================================
# EXTRAER FRASES
# ==========================================

def fragmentos(texto):

    return [
        frase.strip()
        for frase in re.split(
            r"(?<=[.!?])\s+",
            texto
        )
        if len(frase.strip().split()) >= 9
    ]


# ==========================================
# REGISTRAR INCIDENCIAS
# ==========================================

def anotar(
    destino,
    codigo,
    detalle,
    seccion=None
):

    entrada = {
        "codigo": codigo,
        "detalle": detalle
    }

    if seccion is not None:
        entrada["seccion"] = seccion

    destino.append(entrada)


# ==========================================
# AUDITORIA PRINCIPAL
# ==========================================

def auditar():

    errores = []
    avisos = []

    # ======================================
    # CARGAR DOCUMENTAL
    # ======================================

    guion = (
        TRABAJO / "guion.txt"
    ).read_text(
        encoding="utf-8"
    ).strip()

    capitulos = leer_json(
        "capitulos.json"
    )

    tema = leer_json(
        "tema.json"
    )

    tiempo = leer_json(
        "audio/timeline.json"
    )

    control = leer_json(
        "control_calidad.json"
    )

    # ======================================
    # COMPROBAR CANAL Y TEMA
    # ======================================

    if (
        not isinstance(tema, dict)
        or not tema.get("id")
    ):

        raise ValueError(
            "Falta la identificación del tema"
        )

    if (
        control.get("canal") != "dato_nebular"
        or control.get("tema_id") != tema["id"]
    ):

        raise ValueError(
            "El control de calidad y el tema "
            "no corresponden a Dato Nebular"
        )

    # ======================================
    # COMPROBAR ESTRUCTURA
    # ======================================

    if (
        not isinstance(capitulos, list)
        or len(capitulos) != 9
    ):

        anotar(
            errores,
            "estructura",
            "Se esperaban nueve secciones"
        )

        capitulos = (
            capitulos
            if isinstance(capitulos, list)
            else []
        )

    tipos = [
        seccion.get("tipo")
        for seccion in capitulos
        if isinstance(seccion, dict)
    ]

    orden_correcto = (
        ["apertura"]
        + ["capitulo"] * 7
        + ["cierre"]
    )

    if (
        len(tipos) == 9
        and tipos != orden_correcto
    ):

        anotar(
            errores,
            "orden",
            "Orden de secciones incorrecto"
        )

    # ======================================
    # COMPROBAR EXTENSION
    # ======================================

    total = len(
        guion.split()
    )

    if not 900 <= total <= 2500:

        anotar(
            errores,
            "extension",
            f"El guion contiene {total} palabras"
        )

    # ======================================
    # COMPROBAR INTEGRIDAD
    # ======================================

    secciones = [
        seccion
        for seccion in capitulos
        if isinstance(seccion, dict)
    ]

    fusion = " ".join(
        str(
            seccion.get("texto", "")
        ).strip()
        for seccion in secciones
    )

    if (
        secciones
        and normalizar(fusion) != normalizar(guion)
    ):

        anotar(
            errores,
            "integridad",
            "El guion no coincide con "
            "los textos de los capítulos"
        )

    # ======================================
    # DETECTAR RESTOS DE IA
    # ======================================

    patron_interno = (
        r"(?i)<think>|</think>|<\|im_|"
        r"loading model|prompt eval|"
        r"\(truncated\)|"
        r"FIN_CONSIGNA_DATO_NEBULAR"
    )

    if re.search(
        patron_interno,
        guion
    ):

        anotar(
            errores,
            "restos_ia",
            "Se detectaron posibles "
            "marcadores internos de IA"
        )

    # ======================================
    # COMPROBAR DURACION
    # ======================================

    duracion = float(
        tiempo.get(
            "duracion_total_segundos",
            0
        )
    )

    if not 600 <= duracion <= 900:

        anotar(
            errores,
            "duracion",
            f"Duración incorrecta: "
            f"{duracion:.1f} segundos"
        )

    if len(
        tiempo.get("secciones", [])
    ) != 9:

        anotar(
            errores,
            "timeline",
            "Faltan secciones en "
            "la línea temporal"
        )

    # ======================================
    # ANALISIS NARRATIVO
    # ======================================

    repetidas = defaultdict(set)

    observaciones = []

    for indice, seccion in enumerate(
        secciones,
        start=1
    ):

        titulo = str(
            seccion.get(
                "titulo",
                f"Sección {indice}"
            )
        ).strip()

        texto = str(
            seccion.get(
                "texto",
                ""
            )
        ).strip()

        palabras = texto.split()

        cantidad = len(palabras)

        # ==================================
        # DETECTAR CAPITULOS BREVES
        # ==================================

        if cantidad < 50:

            anotar(
                avisos,
                "capitulo_breve",
                f"Sección con solo "
                f"{cantidad} palabras",
                titulo
            )

        if len(texto) < 90:

            anotar(
                errores,
                "seccion_vacia",
                "Sección ausente o incompleta",
                titulo
            )

        # ==================================
        # BUSCAR FRASES REPETIDAS
        # ==================================

        for frase in fragmentos(texto):

            repetidas[
                normalizar(frase)
            ].add(titulo)

        # ==================================
        # REVISAR INICIO DE CAPITULO
        # ==================================

        arranque = normalizar(
            " ".join(palabras[:22])
        )

        comienzos_genericos = (
            "hola",
            "bienvenidos",
            "en este video",
            "en el video de hoy",
            "hoy vamos a hablar",
            "a continuacion vamos a"
        )

        if any(
            arranque.startswith(inicio)
            for inicio in comienzos_genericos
        ):

            anotar(
                avisos,
                "entrada_generica",
                "Inicio demasiado introductorio",
                titulo
            )

        # ==================================
        # GUARDAR FRAGMENTOS PARA REVISION
        # ==================================

        if cantidad >= 80:

            observaciones.append({

                "titulo": titulo,

                "palabras": cantidad,

                "inicio": " ".join(
                    palabras[:28]
                ),

                "final": " ".join(
                    palabras[-23:]
                )

            })

    # ======================================
    # IDENTIFICAR REPETICIONES
    # ======================================

    for frase, lugares in repetidas.items():

        if len(lugares) > 1:

            anotar(
                avisos,
                "repeticion",
                "Frase repetida en varios "
                "capítulos: " + frase[:130],
                ", ".join(sorted(lugares))
            )

    # ======================================
    # DETECTAR AFIRMACIONES A CONTRASTAR
    # ======================================

    indicios = (

        (
            "porcentaje",
            r"\b\d+(?:[.,]\d+)?\s*%"
        ),

        (
            "cifra_precisa",
            r"\b\d{4,}\b"
        ),

        (
            "estudio",
            r"\b(?:un estudio|"
            r"una investigaci[oó]n|"
            r"seg[uú]n (?:la |el |un |una )?"
            r"(?:NASA|ESA|OMS|universidad|estudio))\b"
        ),

        (
            "afirmacion_absoluta",
            r"\b(?:nunca|siempre|imposible|"
            r"demostrado definitivamente|"
            r"sin ninguna duda)\b"
        ),

        (
            "certeza_excesiva",
            r"\b(?:el [uú]nico|la [uú]nica|"
            r"por primera vez en la historia)\b"
        )

    )

    indicadores = []

    for capitulo in secciones:

        texto = str(
            capitulo.get(
                "texto",
                ""
            )
        )

        nombre = str(
            capitulo.get(
                "titulo",
                "Sección"
            )
        )

        for etiqueta, patron in indicios:

            coincidencias = list(
                re.finditer(
                    patron,
                    texto,
                    re.IGNORECASE
                )
            )

            for hallazgo in coincidencias[:5]:

                inicio = max(
                    0,
                    hallazgo.start() - 65
                )

                fin = (
                    hallazgo.end() + 85
                )

                contexto = texto[
                    inicio:fin
                ].strip()

                indicadores.append({

                    "tipo": etiqueta,

                    "seccion": nombre,

                    "fragmento": contexto

                })

    if indicadores:

        anotar(
            avisos,
            "verificacion_cientifica",
            f"Se han señalado "
            f"{len(indicadores)} "
            "afirmaciones para revisión científica"
        )

    # ======================================
    # REVISAR INTRODUCCION
    # ======================================

    if secciones:

        introduccion = normalizar(
            str(
                secciones[0].get(
                    "texto",
                    ""
                )
            )[:220]
        )

        comienzos_debiles = (
            "bienvenidos",
            "hola",
            "hoy vamos a",
            "en este documental",
            "antes de empezar",
            "suscribete"
        )

        if (
            not introduccion
            or any(
                introduccion.startswith(inicio)
                for inicio in comienzos_debiles
            )
        ):

            anotar(
                avisos,
                "gancho_inicial",
                "Conviene empezar con una "
                "idea científica concreta"
            )

        # ==================================
        # REVISAR CONCLUSION
        # ==================================

        cierre = normalizar(
            str(
                secciones[-1].get(
                    "texto",
                    ""
                )
            )
        )

        if not any(
            expresion in cierre
            for expresion in (
                "suscrib",
                "dato nebular"
            )
        ):

            anotar(
                avisos,
                "cta_cierre",
                "Revisar invitación final "
                "a seguir descubriendo ciencia"
            )

    # ======================================
    # CREAR INFORME JSON
    # ======================================

    estado = (
        "bloqueado"
        if errores
        else "apto_para_subida_privada_con_revision"
    )

    informe = {

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "canal": "dato_nebular",

        "tema_id": tema["id"],

        "tema": tema.get(
            "tema",
            ""
        ),

        "palabras": total,

        "duracion_minutos": round(
            duracion / 60,
            2
        ),

        "secciones": len(secciones),

        "estado": estado,

        "errores": errores,

        "avisos": avisos,

        "afirmaciones_a_contrastar": indicadores,

        "resumen_capitulos": observaciones,

        "revision_humana_antes_de_publicar": True,

        "nota": (
            "Esta auditoría no verifica "
            "automáticamente la exactitud "
            "científica ni predice la retención."
        )

    }

    # ======================================
    # GUARDAR INFORME
    # ======================================

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    # ======================================
    # CREAR GUIA DE REVISION
    # ======================================

    lineas = [

        "DATO NEBULAR — REVISIÓN EDITORIAL",

        "",

        f"Tema: {informe['tema']}",

        f"Duración: {informe['duracion_minutos']} min",

        f"Guion: {total} palabras",

        f"Estado: {estado}",

        "",

        "CONTROL OBLIGATORIO ANTES DE PUBLICAR:",

        "1. Ver el documental completo.",

        "2. Revisar imágenes y narración.",

        "3. Contrastar datos científicos.",

        "4. Comprobar título y miniaturas.",

        "5. Revisar descripción y créditos.",

        "6. Añadir pantalla final interactiva.",

        "7. Publicar manualmente solo si todo está correcto.",

        "",

        "AVISOS EDITORIALES:"

    ]

    if avisos:

        for aviso in avisos:

            linea = "- " + aviso["detalle"]

            if aviso.get("seccion"):

                linea += (
                    " [" + aviso["seccion"] + "]"
                )

            lineas.append(linea)

    else:

        lineas.append(
            "- Sin avisos automáticos."
        )

    lineas.extend([

        "",

        "AFIRMACIONES QUE CONVIENE CONTRASTAR:"

    ])

    if indicadores:

        for indicador in indicadores[:25]:

            lineas.append(
                "- ["
                + indicador["seccion"]
                + "] "
                + indicador["fragmento"]
            )

    else:

        lineas.append(
            "- No se detectaron indicadores. "
            "Esto no equivale a una verificación científica."
        )

    lineas.extend([

        "",

        "ERRORES BLOQUEANTES:"

    ])

    if errores:

        for error in errores:

            lineas.append(
                "- " + error["detalle"]
            )

    else:

        lineas.append(
            "- Ninguno."
        )

    REVISION.write_text(
        "\n".join(lineas) + "\n",
        encoding="utf-8"
    )

    # ======================================
    # MOSTRAR RESULTADO
    # ======================================

    print(
        json.dumps(
            {
                "tema_id": tema["id"],
                "palabras": total,
                "duracion_minutos": round(
                    duracion / 60,
                    2
                ),
                "estado": estado
            },
            ensure_ascii=False,
            indent=2
        )
    )

    print(
        "Informe editorial:",
        INFORME
    )

    print(
        "Guía de revisión:",
        REVISION
    )

    # ======================================
    # BLOQUEAR SOLO ERRORES ESTRUCTURALES
    # ======================================

    if errores:

        sys.exit(
            "Documental bloqueado por errores "
            "estructurales. Consulta el informe."
        )

    print(
        "Auditoría completada. "
        "Subida PRIVADA permitida. "
        "Revisión manual obligatoria."
    )


if __name__ == "__main__":

    auditar()
