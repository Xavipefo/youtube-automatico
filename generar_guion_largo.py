
"""
Guiones documentales de Dato Nebular.

Independiente de los Shorts.

Genera una introduccion, siete capitulos
y una conclusion con Qwen3 local.

No publica videos ni modifica historiales.
"""

import argparse
import json
import random
import re
import subprocess
import unicodedata

from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACION
# ==========================================

RAIZ = Path(__file__).resolve().parent

TEMAS = (
    RAIZ /
    "canales/dato_nebular/temas_largos.json"
)

HISTORIAL = (
    RAIZ /
    "canales/dato_nebular/historial_largos.json"
)

SALIDA = (
    RAIZ /
    "videos_largos/trabajo"
)

LLAMA = (
    RAIZ /
    "llama.cpp/build/bin/llama-cli"
)

MODELO = (
    RAIZ /
    "modelo.gguf"
)

NUM_CAPITULOS = 7

MIN_PALABRAS = 1450
MAX_PALABRAS = 2100

INTENTOS_POR_SECCION = 3


# ==========================================
# NORMALIZACION
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    texto = "".join(
        c
        for c in texto
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"\s+",
        " ",
        texto
    ).strip()


# ==========================================
# LEER JSON
# ==========================================

def cargar_json(
    ruta,
    obligatorio=True
):

    if not ruta.is_file():

        if obligatorio:
            raise FileNotFoundError(
                f"No existe {ruta}"
            )

        return []

    return json.loads(
        ruta.read_text(
            encoding="utf-8"
        )
    )


# ==========================================
# SELECCION DE TEMA
# ==========================================

def seleccionar_tema(
    id_solicitado=None
):

    temas = cargar_json(
        TEMAS
    )

    if (
        not isinstance(temas, list)
        or not temas
    ):
        raise ValueError(
            "temas_largos.json debe contener "
            "una lista no vacia"
        )

    ids = set()

    for tema in temas:

        if not isinstance(tema, dict):
            raise ValueError(
                "Cada tema debe ser un objeto"
            )

        if not all(
            tema.get(k)
            for k in (
                "id",
                "tema",
                "enfoque"
            )
        ):
            raise ValueError(
                "Cada tema necesita "
                "id, tema y enfoque"
            )

        capitulos = tema.get(
            "capitulos"
        )

        if (
            not isinstance(capitulos, list)
            or len(capitulos) != NUM_CAPITULOS
        ):
            raise ValueError(
                f"El tema {tema['id']} "
                f"necesita {NUM_CAPITULOS} "
                "capitulos"
            )

        if any(
            not isinstance(c, str)
            or not c.strip()
            for c in capitulos
        ):
            raise ValueError(
                "Hay capitulos vacios en "
                + tema["id"]
            )

        if tema["id"] in ids:
            raise ValueError(
                "ID repetido: "
                + tema["id"]
            )

        ids.add(
            tema["id"]
        )

    # ======================================
    # TEMA SELECCIONADO MANUALMENTE
    # ======================================

    if id_solicitado:

        for tema in temas:
            if tema["id"] == id_solicitado:
                return tema

        raise ValueError(
            "Tema no encontrado: "
            + id_solicitado
        )

    # ======================================
    # HISTORIAL INDEPENDIENTE
    # ======================================

    historial = cargar_json(
        HISTORIAL,
        obligatorio=False
    )

    if not isinstance(historial, list):
        raise ValueError(
            "historial_largos.json debe "
            "contener una lista"
        )

    usados = {
        (
            elemento
            if isinstance(elemento, str)
            else elemento.get("id", "")
        )
        for elemento in historial
        if isinstance(
            elemento,
            (str, dict)
        )
    }

    disponibles = [
        t
        for t in temas
        if t["id"] not in usados
    ]

    if not disponibles:
        raise RuntimeError(
            "No quedan temas largos "
            "sin utilizar"
        )

    return random.choice(
        disponibles
    )


# ==========================================
# LIMPIAR SALIDA DE QWEN3
# ==========================================

def limpiar_salida_modelo(salida):

    salida = re.sub(
        r"\x1b\[[0-9;]*m",
        "",
        salida
    )

    truncado = re.search(
        r"\.\.\.\s*\(truncated\)",
        salida,
        re.I
    )

    if truncado:

        salida = salida[
            truncado.end():
        ]

    elif (
        "Loading model..." in salida
        or "available commands:" in salida
    ):
        raise ValueError(
            "La salida de llama-cli "
            "contiene cabeceras o el prompt"
        )

    salida = re.split(
        r">\s*Exiting\.\.\.|"
        r"llama_perf_|prompt eval|eval time",
        salida,
        maxsplit=1,
        flags=re.I
    )[0]

    salida = re.sub(
        r"<think>.*?</think>",
        "",
        salida,
        flags=re.I | re.S
    )

    if re.search(
        r"</?think>|<\|[^>]+\|>",
        salida,
        re.I
    ):
        raise ValueError(
            "La respuesta incluye "
            "etiquetas internas"
        )

    salida = re.sub(
        r"^```(?:text|markdown)?\s*|\s*```$",
        "",
        salida.strip(),
        flags=re.I
    )

    salida = re.sub(
        r"\s+",
        " ",
        salida
    ).strip().strip('"“”')

    instrucciones = (
        r"\b(?:TEMA OBLIGATORIO|"
        r"INSTRUCCIONES|"
        r"NO INCLUYAS|"
        r"TU TAREA ES|"
        r"LOADING MODEL|"
        r"NARRACION:)\b"
    )

    if re.search(
        instrucciones,
        normalizar(salida),
        re.I
    ):
        raise ValueError(
            "El modelo devolvio instrucciones"
        )

    if any(
        c in salida
        for c in "{}<>"
    ):
        raise ValueError(
            "La respuesta contiene "
            "marcadores internos"
        )

    return salida


# ==========================================
# GENERAR TEXTO CON QWEN3
# ==========================================

def consultar_qwen(
    prompt,
    max_tokens=820
):

    if (
        not LLAMA.is_file()
        or not MODELO.is_file()
    ):
        raise FileNotFoundError(
            "Falta llama-cli o modelo.gguf. "
            "Deben prepararse en GitHub Actions."
        )

    comando = [
        str(LLAMA),
        "-m",
        str(MODELO),
        "-p",
        "/no_think\n" + prompt,
        "-n",
        str(max_tokens),
        "-c",
        "4096",
        "--temp",
        "0.45",
        "--no-display-prompt",
        "--simple-io",
        "--no-show-timings",
    ]

    resultado = subprocess.run(
        comando,
        cwd=RAIZ,
        capture_output=True,
        text=True,
        timeout=420,
        check=False
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            "Fallo Qwen3: "
            + resultado.stderr[-700:]
        )

    return limpiar_salida_modelo(
        resultado.stdout
    )


# ==========================================
# VALIDAR NARRACION
# ==========================================

def validar_narracion(
    texto,
    minimo,
    maximo,
    nombre
):

    cantidad = len(
        texto.split()
    )

    if not minimo <= cantidad <= maximo:
        raise ValueError(
            f"{nombre}: {cantidad} palabras "
            f"(admitidas {minimo}-{maximo})"
        )

    if len(
        re.findall(
            r"[.!?]",
            texto
        )
    ) < 4:
        raise ValueError(
            f"{nombre}: faltan frases completas"
        )

    if re.search(
        r"(^|\s)(?:\d+[.)]|[-*] |#|\[|\])",
        texto
    ):
        raise ValueError(
            f"{nombre}: parece contener "
            "listas o instrucciones"
        )

    if re.search(
        r"(?i)\b(?:como modelo de lenguaje|"
        r"eres un experto|guion:|"
        r"capitulo \d+:)\b",
        texto
    ):
        raise ValueError(
            f"{nombre}: instrucciones visibles"
        )

    return cantidad


# ==========================================
# GENERAR UNA SECCION
# ==========================================

def generar_seccion(
    tema,
    etiqueta,
    objetivo,
    instrucciones,
    anterior,
    minimo,
    maximo
):

    contexto_previo = (
        anterior[-420:]
        if anterior
        else "Aun no se ha narrado nada."
    )

    prompt = f"""
Eres un guionista de documentales científicos
para el canal Dato Nebular.

Tu respuesta se convierte directamente
en una voz española sintética.

TEMA CENTRAL:
{tema['tema']}

ENFOQUE:
{tema['enfoque']}

SECCIÓN ACTUAL:
{etiqueta}

PROPÓSITO NARRATIVO:
{objetivo}

CONTEXTO DE LA SECCIÓN ANTERIOR:
{contexto_previo}

REGLAS:

- Escribe entre {minimo + 15} y {maximo - 15} palabras, aproximadamente.
- Utiliza español de España natural.
- Devuelve únicamente un párrafo narrable.
- No incluyas títulos ni etiquetas.
- Cada dos o tres frases aporta un descubrimiento,
  una comparación útil o una respuesta.
- Explica causas y consecuencias.
- Utiliza ejemplos concretos sin inventar datos.
- No inventes investigaciones, cifras,
  fechas, citas, nombres o resultados.
- Diferencia claramente los hechos establecidos,
  las hipótesis y las preguntas abiertas.
- No confundas correlación con causalidad.
- No presentes especulaciones como hechos.
- No repitas la explicación del contexto previo.
- No te desvíes del capítulo.
- No anuncies números de capítulo.
- No te refieras al guion ni a su estructura.
- Evita frases vacías como "Hoy vamos a",
  "¿Sabías que?" o "Increíble pero cierto".
- No utilices preguntas retóricas constantemente.
- Responde las preguntas que plantees.
- No incluyas descripciones de imágenes o música.
- No incluyas listas, encabezados ni Markdown.
- No pidas suscripciones ni Me gusta excepto
  cuando se indique expresamente.

REQUISITOS ESPECIALES:
{instrucciones}

Escribe ahora exclusivamente la narración:
""".strip()

    for intento in range(
        1,
        INTENTOS_POR_SECCION + 1
    ):

        try:

            texto = consultar_qwen(
                prompt,
                max_tokens=950
            )

            n = validar_narracion(
                texto,
                minimo,
                maximo,
                etiqueta
            )

            print(
                f"{etiqueta}: "
                f"{n} palabras "
                f"(intento {intento})",
                flush=True
            )

            return texto

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            print(
                f"{etiqueta}, intento {intento}, "
                f"rechazado: {error}",
                flush=True
            )

    raise RuntimeError(
        "No se consiguio una seccion "
        "valida: "
        + etiqueta
    )


# ==========================================
# GENERAR DOCUMENTAL COMPLETO
# ==========================================

def generar_documental(tema):

    secciones = []
    previo = ""

    # ======================================
    # APERTURA
    # ======================================

    apertura = generar_seccion(
        tema,
        "Apertura",
        (
            "Presentar la pregunta principal "
            "y una promesa concreta "
            "de explicacion"
        ),
        (
            "Primera frase de 8-17 palabras "
            "con un gancho real y especifico. "
            "Introduce el problema e invita "
            "a descubrir su solucion. "
            "No lo resuelvas todo aun."
        ),
        previo,
        80,
        145
    )

    secciones.append({
        "tipo": "apertura",
        "titulo": "Introducción",
        "texto": apertura
    })

    previo = apertura

    # ======================================
    # SIETE CAPITULOS
    # ======================================

    for indice, nombre in enumerate(
        tema["capitulos"],
        start=1
    ):

        instrucciones = (
            "Empieza conectando con la "
            "pregunta del capitulo, sin "
            "anunciar el numero. "
            "Aporta informacion nueva "
            "y termina con una transicion "
            "natural al siguiente punto."
        )

        # ==================================
        # INVITACION A DAR ME GUSTA
        # ==================================

        if indice == 5:

            instrucciones += (
                " Tras haber aportado "
                "informacion valiosa, "
                "incluye una invitacion "
                "muy breve y natural a dar "
                "Me gusta si la explicacion "
                "esta siendo util."
            )

        capitulo = generar_seccion(
            tema,
            f"Capítulo {indice}",
            nombre,
            instrucciones,
            previo,
            185,
            255
        )

        secciones.append({
            "tipo": "capitulo",
            "titulo": nombre,
            "texto": capitulo
        })

        previo = capitulo

    # ======================================
    # CONCLUSION Y LLAMADAS A LA ACCION
    # ======================================

    cierre = generar_seccion(
        tema,
        "Cierre",
        (
            "Resolver la pregunta inicial "
            "y dejar una conclusion util"
        ),
        (
            "Cierra con una reflexion basada "
            "en lo explicado. "
            "Incluye UNA invitacion natural "
            "a suscribirse a Dato Nebular "
            "y compartir el video con alguien "
            "a quien le pueda interesar. "
            "Deja una frase breve que enlace "
            "con la recomendacion de otro "
            "documental, pero no inventes "
            "su titulo."
        ),
        previo,
        85,
        145
    )

    secciones.append({
        "tipo": "cierre",
        "titulo": "Conclusión",
        "texto": cierre
    })

    # ======================================
    # UNIR GUION
    # ======================================

    guion = "\n\n".join(
        s["texto"]
        for s in secciones
    )

    total = len(
        guion.split()
    )

    if not MIN_PALABRAS <= total <= MAX_PALABRAS:

        raise RuntimeError(
            f"Guion de {total} palabras "
            f"fuera del rango "
            f"{MIN_PALABRAS}-{MAX_PALABRAS}. "
            "No se generara el video."
        )

    return (
        secciones,
        guion,
        total
    )


# ==========================================
# GUARDAR RESULTADOS
# ==========================================

def guardar(
    tema,
    secciones,
    guion,
    palabras
):

    SALIDA.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # GUION COMPLETO
    # ======================================

    (
        SALIDA / "guion.txt"
    ).write_text(
        guion + "\n",
        encoding="utf-8"
    )

    # ======================================
    # TEMA ORIGINAL
    # ======================================

    (
        SALIDA / "tema.json"
    ).write_text(
        json.dumps(
            tema,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    # ======================================
    # INFORMACION POR CAPITULOS
    # ======================================

    resultado_capitulos = []
    acumulado = 0

    for item in secciones:

        n = len(
            item["texto"].split()
        )

        resultado_capitulos.append({
            "tipo": item["tipo"],
            "titulo": item["titulo"],
            "texto": item["texto"],
            "palabras": n,
            "palabra_inicial": acumulado,
            "palabra_final": acumulado + n
        })

        acumulado += n

    (
        SALIDA / "capitulos.json"
    ).write_text(
        json.dumps(
            resultado_capitulos,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    # ======================================
    # INFORME DE CONTROL
    # ======================================

    informe = {
        "canal": "dato_nebular",
        "formato": "documental_largo",
        "id_tema": tema["id"],
        "tema": tema["tema"],
        "numero_capitulos": NUM_CAPITULOS,
        "palabras": palabras,
        "objetivo_duracion_segundos": [
            600,
            900
        ],
        "duracion_real_segundos": None,
        "estado": "pendiente_generar_audio_y_revisar",
        "creado_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "advertencias": [
            "Comprobar duracion real con Piper.",
            "Revisar rigor cientifico antes de publicar.",
            "No se ha subido ningun video.",
            "No se ha modificado el historial."
        ]
    }

    (
        SALIDA / "control_calidad.json"
    ).write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        f"Guion largo generado: "
        f"{palabras} palabras",
        flush=True
    )

    print(
        "Tema:",
        tema["tema"],
        flush=True
    )

    print(
        "Archivos:",
        SALIDA,
        flush=True
    )


# ==========================================
# MAIN
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--tema-id",
        default=None,
        help="ID opcional del tema largo"
    )

    args = parser.parse_args()

    tema = seleccionar_tema(
        args.tema_id
    )

    secciones, guion, palabras = (
        generar_documental(tema)
    )

    guardar(
        tema,
        secciones,
        guion,
        palabras
    )


if __name__ == "__main__":
    main()
