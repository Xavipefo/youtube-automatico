"""Generador de documentales de Dato Nebular.

Fase 8: narrativa científica optimizada.
Nueve secciones: apertura, siete capítulos y conclusión.

Mantiene compatibilidad con:
- generar_voz_larga.py
- auditar_guion_largo_nebular.py
- generar_imagenes_largas.py
- generar_video_largo.py
- subir_youtube_largo.py

La respuesta de llama-cli se obtiene mediante -o.
Nunca se utiliza stdout como narración.
"""

import json
import os
import random
import re
import subprocess
import tempfile

from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACIÓN
# ==========================================

RAIZ = Path(__file__).resolve().parent

TEMAS = RAIZ / "canales/dato_nebular/temas_largos.json"
HISTORIAL = RAIZ / "canales/dato_nebular/historial_largos.json"

TRABAJO = RAIZ / "videos_largos/trabajo"

MODELO = RAIZ / "modelo.gguf"
LLAMA = RAIZ / "llama.cpp/build/bin/llama-cli"

RANGOS = {
    "apertura": (80, 145, 72, 155, 132),
    "capitulo": (185, 255, 160, 270, 235),
    "cierre": (85, 145, 72, 155, 128),
}

MAX_INTENTOS = 3

MIN_TOTAL = 1200
MAX_TOTAL = 2200

MARCADOR = "FIN_CONSIGNA_DATO_NEBULAR_9F31"

CTA = (
    "Si quieres más ciencia, suscríbete a Dato Nebular, "
    "dale a Me gusta y comparte el vídeo."
)


# ==========================================
# LEER Y GUARDAR JSON
# ==========================================

def leer_json(ruta, defecto=None):

    if not ruta.is_file():

        if defecto is not None:
            return defecto

        raise FileNotFoundError(
            f"No existe: {ruta}"
        )

    return json.loads(
        ruta.read_text(encoding="utf-8")
    )


def guardar_json(ruta, datos):

    temporal = ruta.with_name(
        ruta.name + ".tmp"
    )

    temporal.write_text(
        json.dumps(
            datos,
            indent=2,
            ensure_ascii=False
        ) + "\n",
        encoding="utf-8"
    )

    os.replace(temporal, ruta)


def contar(texto):

    return len(texto.split())


# ==========================================
# LIMPIAR RESPUESTAS DE QWEN
# ==========================================

def limpiar(texto):

    texto = re.sub(
        r"\x1b\[[0-9;]*[A-Za-z]",
        "",
        str(texto)
    )

    texto = texto.replace("\r", "\n")

    if MARCADOR in texto:
        texto = texto.rsplit(MARCADOR, 1)[-1]

    texto = texto.replace(
        "<<<FIN_INSTRUCCIONES_DATO_NEBULAR>>>",
        " "
    )

    texto = re.sub(
        r"<\|[^\r\n<>]{1,100}\|>",
        "",
        texto
    )

    texto = re.sub(
        r"(?i)</?(?:s|im_start|im_end|assistant|user|system|final|answer|text|p|br)\s*/?>",
        " ",
        texto
    )

    texto = re.sub(
        r"(?is)<think\s*>.*?</think\s*>",
        " ",
        texto
    )

    if re.search(r"(?i)</think\s*>", texto):

        texto = re.split(
            r"(?i)</think\s*>",
            texto
        )[-1]

    if re.search(r"(?i)<think\s*>", texto):

        raise ValueError(
            "Qwen devolvió razonamiento sin cerrar."
        )

    patron_logs = re.compile(
        r"(?i)^\s*(?:"
        r"llama_[\w.-]+\s*[:=]|"
        r"llama\s+build\s*[:=]|"
        r"prompt eval|"
        r"eval time|"
        r"total time|"
        r"sample time|"
        r"load time|"
        r"main\s*[:=]|"
        r"ggml_[\w.-]+\s*[:=]|"
        r"system_info\s*[:=]|"
        r"\[\s*end of text\s*\]"
        r")"
    )

    lineas = []

    for linea in texto.splitlines():

        if patron_logs.search(linea):
            continue

        lineas.append(linea)

    texto = "\n".join(lineas)

    texto = re.sub(
        r"(?im)^\s*(?:assistant|system|user)\s*:?\s*$",
        "",
        texto
    )

    texto = texto.strip()

    coincidencia = re.fullmatch(
        r"(?s)```(?:text|plaintext)?\s*\n(.*?)\n```",
        texto
    )

    if coincidencia:
        texto = coincidencia.group(1).strip()

    texto = re.sub(
        r"(?im)^\s*(?:Apertura|Conclusi[oó]n|Narraci[oó]n|Cap[ií]tulo\s*\d+|Texto final)\s*:\s*",
        "",
        texto
    )

    return re.sub(
        r"\s+",
        " ",
        texto
    ).strip()


# ==========================================
# EXTRAER RESPUESTA DEL MODELO
# ==========================================

def extraer_respuesta_del_registro(registro):

    bloques = re.split(
        r"(?m)^Assistant:[ \t]*$",
        registro
    )

    if len(bloques) < 2:

        raise ValueError(
            "llama-cli no guardó una respuesta "
            "Assistant válida."
        )

    respuesta = bloques[-1].strip()

    respuesta = re.sub(
        r"(?is)\[Start thinking\].*?\[End thinking\]",
        " ",
        respuesta
    )

    if re.search(
        r"(?i)\[(?:Start|End) thinking\]",
        respuesta
    ):

        raise ValueError(
            "Bloque de razonamiento incompleto."
        )

    return respuesta


# ==========================================
# CONSULTAR INTELIGENCIA ARTIFICIAL
# ==========================================

def consultar_qwen(
    prompt,
    max_tokens=680,
    temperatura=0.65
):

    if not LLAMA.is_file() or not MODELO.is_file():

        raise FileNotFoundError(
            "Falta llama-cli o modelo.gguf"
        )

    entrada = (
        "/no_think\n"
        + prompt
        + "\n\n"
        + MARCADOR
        + "\n"
    )

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    with tempfile.TemporaryDirectory(
        prefix="respuesta_qwen_",
        dir=TRABAJO
    ) as temporal:

        salida = (
            Path(temporal)
            / "conversacion.txt"
        )

        comando = [
            str(LLAMA),
            "-m", str(MODELO),
            "-p", entrada,
            "-n", str(max_tokens),
            "-c", "8192",
            "--temp", str(temperatura),
            "--no-display-prompt",
            "--simple-io",
            "--no-show-timings",
            "--log-disable",
            "--single-turn",
            "-o", str(salida),
        ]

        resultado = subprocess.run(
            comando,
            cwd=RAIZ,
            text=True,
            capture_output=True,
            timeout=300,
            check=False
        )

        if resultado.returncode != 0:

            raise RuntimeError(
                "Qwen3 falló: "
                + resultado.stderr[-900:]
            )

        if (
            not salida.is_file()
            or not salida.stat().st_size
        ):

            raise RuntimeError(
                "llama-cli no creó el archivo "
                "de respuesta."
            )

        texto_crudo = extraer_respuesta_del_registro(
            salida.read_text(
                encoding="utf-8",
                errors="replace"
            )
        )

    texto = limpiar(texto_crudo)

    if not texto:

        raise ValueError(
            "Qwen3 devolvió una respuesta vacía."
        )

    return texto


# ==========================================
# VALIDACIÓN DE TEXTO
# ==========================================

def dividir_frases(texto):

    return [
        frase.strip()
        for frase in re.split(
            r"(?<=[.!?…])\s+",
            texto.strip()
        )
        if frase.strip()
    ]


def resumen_etiquetas(texto):

    etiquetas = re.findall(
        r"<[^<>\n]{0,90}>",
        texto
    )

    restos = []

    for simbolo in ("<", ">", "{", "}"):

        if simbolo in texto and not etiquetas:

            posicion = texto.find(simbolo)

            restos.append(
                repr(
                    texto[
                        max(0, posicion - 35):
                        posicion + 45
                    ]
                )
            )

    return (
        ", ".join(repr(x) for x in etiquetas[:4])
        or "; ".join(restos[:2])
    )


def comprobar_formato(texto, nombre):

    if not texto:

        raise ValueError(
            f"{nombre}: sin narración."
        )

    etiquetas = re.findall(
        r"<[^<>\n]{0,90}>",
        texto
    )

    hay_plantilla = re.search(
        r"(?i)(?:\{\{|\}\}|\{%|%\}|```|<\||\|>)",
        texto
    )

    if (
        etiquetas
        or hay_plantilla
        or "{" in texto
        or "}" in texto
    ):

        detalle = resumen_etiquetas(texto)

        raise ValueError(
            f"{nombre}: etiquetas internas "
            f"detectadas [{detalle}]."
        )

    patron = (
        r"(?i)(?:"
        r"como modelo de lenguaje|"
        r"loading model|"
        r"tokens predicted|"
        r"escribe unicamente la narracion|"
        r"devuelve solamente la voz narrable|"
        r"objetivo:\s*entre|"
        r"contexto de secciones anteriores|"
        r"fin_consigna_dato_nebular|"
        r"escribe solo la voz de la seccion|"
        r"extension solicitada|"
        r"no copies el prompt|"
        r"contexto anterior"
        r")"
    )

    if re.search(patron, texto):

        raise ValueError(
            f"{nombre}: instrucciones mezcladas "
            "con la narración."
        )

    if re.search(
        r"(?:^|\s)(?:#|\*|•)\s",
        texto
    ):

        raise ValueError(
            f"{nombre}: formato Markdown no permitido."
        )

    if len(dividir_frases(texto)) < 3:

        raise ValueError(
            f"{nombre}: menos de tres frases completas."
        )

    if not re.search(
        r'[.!?…]["»]?\s*$',
        texto
    ):

        raise ValueError(
            f"{nombre}: termina con una frase incompleta."
        )


# ==========================================
# AJUSTAR EXTENSIÓN
# ==========================================

def seleccionar_frases(
    texto,
    minimo,
    maximo,
    meta
):

    oraciones = dividir_frases(texto)

    salida = []
    actual = 0

    for frase in oraciones:

        n = contar(frase)

        if actual + n > maximo:
            break

        if (
            salida
            and actual >= meta
            and actual >= minimo
        ):
            break

        salida.append(frase)
        actual += n

        if actual >= meta and actual >= minimo:
            break

    if actual < minimo:

        raise ValueError(
            "No hay suficientes frases completas "
            f"para recortar ({actual}/{minimo})."
        )

    return " ".join(salida)


# ==========================================
# CIERRE DEL DOCUMENTAL
# ==========================================

def asegurar_cta(texto):

    t = texto.casefold()

    tiene_sub = (
        "suscrib" in t
        or "suscríb" in t
    )

    tiene_like = (
        "me gusta" in t
        or "like" in t
    )

    tiene_compartir = "compart" in t

    if (
        tiene_sub
        and tiene_like
        and tiene_compartir
    ):

        return texto

    return texto.rstrip() + " " + CTA


# ==========================================
# VALIDAR LONGITUD DE CADA SECCIÓN
# ==========================================

def ajustar_texto(
    texto,
    titulo,
    tipo
):

    (
        objetivo_min,
        objetivo_max,
        admitido_min,
        admitido_max,
        meta
    ) = RANGOS[tipo]

    comprobar_formato(texto, titulo)

    inicial = contar(texto)

    if tipo == "cierre":
        texto = asegurar_cta(texto)

    if contar(texto) > admitido_max:

        if tipo == "cierre":

            oraciones = dividir_frases(texto)

            sin_cta = [
                frase
                for frase in oraciones
                if not any(
                    palabra in frase.casefold()
                    for palabra in (
                        "suscrib",
                        "suscríb",
                        "me gusta",
                        "like",
                        "compart"
                    )
                )
            ]

            cuerpo = " ".join(sin_cta)

            presupuesto = meta - contar(CTA)

            texto = seleccionar_frases(
                cuerpo,
                max(
                    42,
                    admitido_min - contar(CTA)
                ),
                max(
                    50,
                    admitido_max - contar(CTA)
                ),
                presupuesto
            ) + " " + CTA

        else:

            texto = seleccionar_frases(
                texto,
                admitido_min,
                admitido_max,
                meta
            )

        print(
            f"{titulo}: ajustado de "
            f"{inicial} a {contar(texto)} palabras.",
            flush=True
        )

    numero = contar(texto)

    if not admitido_min <= numero <= admitido_max:

        raise ValueError(
            f"{titulo}: {numero} palabras. "
            f"Rango admitido: "
            f"{admitido_min}-{admitido_max}."
        )

    comprobar_formato(texto, titulo)

    if tipo == "cierre":

        t = texto.casefold()

        if not (
            (
                "suscrib" in t
                or "suscríb" in t
            )
            and (
                "me gusta" in t
                or "like" in t
            )
            and "compart" in t
        ):

            raise ValueError(
                "La conclusión ha perdido "
                "la llamada a la acción."
            )

    return texto


# ==========================================
# SELECCIÓN DE TEMAS
# ==========================================

def elegir_tema():

    temas = leer_json(TEMAS)

    historial = leer_json(
        HISTORIAL,
        []
    )

    if not isinstance(temas, list) or not temas:

        raise ValueError(
            "temas_largos.json debe contener "
            "una lista de temas."
        )

    if not isinstance(historial, list):

        raise ValueError(
            "historial_largos.json debe ser una lista."
        )

    usados = {
        item
        if isinstance(item, str)
        else item.get("id")
        for item in historial
        if isinstance(item, (str, dict))
    }

    disponibles = [
        tema
        for tema in temas
        if (
            isinstance(tema, dict)
            and tema.get("id") not in usados
        )
    ]

    if not disponibles:

        raise RuntimeError(
            "No quedan temas nuevos de documentales."
        )

    tema = random.choice(disponibles)

    if (
        not isinstance(tema.get("tema"), str)
        or not tema["tema"].strip()
        or not isinstance(tema.get("capitulos"), list)
        or len(tema["capitulos"]) != 7
    ):

        raise ValueError(
            "El tema no contiene los siete capítulos."
        )

    return tema


# ==========================================
# OBTENER TÍTULO DE CAPÍTULO
# ==========================================

def titulo_capitulo(item, indice):

    if isinstance(item, str) and item.strip():
        return item.strip()

    if isinstance(item, dict):

        for campo in (
            "titulo",
            "tema",
            "nombre"
        ):

            if (
                isinstance(item.get(campo), str)
                and item[campo].strip()
            ):

                return item[campo].strip()

    raise ValueError(
        f"Capítulo {indice} mal configurado."
    )


# ==========================================
# FASE 8: PROMPTS NARRATIVOS MEJORADOS
# ==========================================

def prompt_seccion(
    tema,
    nombre,
    tipo,
    previos,
    intento
):

    minimo, maximo, _, _, _ = RANGOS[tipo]

    capitulos = [
        titulo_capitulo(item, indice)
        for indice, item in enumerate(
            tema["capitulos"],
            start=1
        )
    ]

    titulos = (
        ["Apertura"]
        + capitulos
        + ["Conclusión"]
    )

    try:

        posicion = titulos.index(nombre)

    except ValueError:

        posicion = (
            0
            if tipo == "apertura"
            else 8
            if tipo == "cierre"
            else 1
        )

    # ======================================
    # MAPA COMPLETO DEL DOCUMENTAL
    # ======================================

    mapa = " | ".join(
        f"{numero + 1}. {titulo}"
        for numero, titulo in enumerate(capitulos)
    )

    # ======================================
    # RECORDAR LAS SECCIONES ANTERIORES
    # ======================================

    anterior = (
        "Ninguno; esta es la primera sección."
    )

    if previos:

        partes = []

        if len(previos) >= 2:

            partes.append(
                "Sección anterior a la última: "
                + previos[-2][-380:]
            )

        partes.append(
            "Sección inmediata anterior: "
            + previos[-1][-600:]
        )

        anterior = " ".join(partes)

    # ======================================
    # APERTURA: GANCHO CIENTÍFICO
    # ======================================

    if tipo == "apertura":

        objetivo = (
            "Inicia DIRECTAMENTE con un fenómeno "
            "científico concreto que pueda imaginarse "
            "o con un contraste verificable. "

            "En las dos primeras frases explica "
            "por qué importa. "

            "Formula la pregunta central sin aplazar "
            "artificialmente la respuesta; "
            "ofrece una primera pista real. "

            "Anuncia el recorrido con naturalidad, "
            "sin enumerar capítulos. "

            "No saludes, no pidas suscripciones "
            "ni uses la frase 'en este vídeo'. "

            "No empieces siempre con una pregunta."
        )

    # ======================================
    # DESARROLLO: EXPLICACIONES Y RETENCIÓN
    # ======================================

    elif tipo == "capitulo":

        proximo = (
            titulos[posicion + 1]
            if posicion + 1 < 8
            else "Conclusión"
        )

        objetivo = (
            f"Esta sección desarrolla ÚNICAMENTE: "
            f"{nombre}. "

            "Comienza con el punto científico principal, "
            "sin repasar todo lo anterior. "

            "A continuación explica el mecanismo "
            "(causa y efecto), usa un ejemplo visual "
            "preciso y termina con una consecuencia "
            "que ayude a comprenderlo. "

            f"Si encaja, enlaza suavemente hacia "
            f"'{proximo}', pero sin anunciar un "
            "capítulo nuevo ni prometer secretos. "

            "Distingue observaciones, modelos e "
            "hipótesis cuando proceda. "

            "No repitas definiciones de "
            "secciones anteriores."
        )

    # ======================================
    # CONCLUSIÓN: RECOMPENSA Y SUSCRIPCIÓN
    # ======================================

    else:

        objetivo = (
            "Resuelve con claridad la pregunta "
            "que dejó la apertura. "

            "Relaciona dos o tres ideas científicas "
            "que se hayan explicado, sin enumerar "
            "todos los capítulos ni añadir datos nuevos. "

            "Cierra con una consecuencia memorable "
            "pero comprobable. "

            "Integra naturalmente UNA invitación breve "
            "a suscribirse a Dato Nebular, "
            "dar Me gusta y compartir. "

            "No añadas preguntas artificiales "
            "ni una segunda despedida."
        )

    # ======================================
    # REINTENTOS
    # ======================================

    aviso = (
        "La propuesta anterior no superó el control: "
        "cambia la redacción, respeta la extensión "
        "y termina con una frase completa. "
        if intento > 1
        else ""
    )

    # ======================================
    # PROMPT DEFINITIVO
    # ======================================

    return (
        "Eres un divulgador científico y guionista "
        "de documentales en español de España. "

        "Escribe EXCLUSIVAMENTE la narración de "
        "una sección, con ritmo humano, "
        "claridad y precisión. "

        "Tema general: "
        + str(tema["tema"])
        + ". "

        "Enfoque concreto: "
        + str(tema.get("enfoque", ""))
        + ". "

        "Mapa editorial de los siete capítulos: "
        + mapa
        + ". "

        "Sección que debes escribir ahora: "
        + nombre
        + ". "

        "Misión narrativa: "
        + objetivo
        + " "

        "CONTINUIDAD: "
        + anterior
        + " "

        "Escribe entre "
        + str(minimo)
        + " y "
        + str(maximo)
        + " palabras. "

        "Cada tres o cuatro frases debe aparecer "
        "un concepto, ejemplo o consecuencia nueva; "
        "evita relleno, analogías dudosas "
        "y frases repetidas. "

        "Usa oraciones variadas, "
        "comprensibles al escucharlas. "

        "En ciencia: no inventes estudios, "
        "datos exactos, fechas ni fuentes. "

        "Cuando haya incertidumbre, "
        "dilo con naturalidad. "

        "No expreses opiniones como si fueran "
        "resultados científicos. "

        "No incluyas encabezados, numeración, "
        "marcas de tiempo, acotaciones de edición, "
        "emojis, Markdown, etiquetas ni notas. "

        "No copies el mapa, la continuidad "
        "ni estas instrucciones. "

        "Devuelve solo un párrafo "
        "de texto oral en español. "

        + aviso
    )


# ==========================================
# GENERAR CADA SECCIÓN
# ==========================================

def generar_seccion(
    tema,
    titulo,
    tipo,
    textos_anteriores
):

    errores = []

    for intento in range(
        1,
        MAX_INTENTOS + 1
    ):

        texto = ""

        try:

            texto = consultar_qwen(
                prompt_seccion(
                    tema,
                    titulo,
                    tipo,
                    textos_anteriores,
                    intento
                ),

                max_tokens=(
                    370
                    if tipo != "capitulo"
                    else 760
                ),

                temperatura=(
                    0.56
                    + 0.05 * (intento - 1)
                )
            )

            inicial = contar(texto)

            texto = ajustar_texto(
                texto,
                titulo,
                tipo
            )

            print(
                f"{titulo}: {contar(texto)} palabras "
                f"(original {inicial}; intento {intento})",
                flush=True
            )

            return texto

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            mensaje = str(error)

            errores.append(mensaje)

            print(
                f"{titulo}, intento "
                f"{intento}/{MAX_INTENTOS}, "
                f"rechazado: {mensaje}",
                flush=True
            )

            TRABAJO.mkdir(
                parents=True,
                exist_ok=True
            )

            ruta = (
                TRABAJO
                / "diagnostico_guion.json"
            )

            previo = leer_json(ruta, {})

            if not isinstance(previo, dict):
                previo = {}

            previo.setdefault(
                "rechazos",
                []
            ).append({
                "seccion": titulo,
                "intento": intento,
                "motivo": mensaje,
                "muestra_texto": (
                    texto[:700]
                    if texto
                    else ""
                )
            })

            guardar_json(ruta, previo)

    raise RuntimeError(
        "No se consiguió una sección válida: "
        f"{titulo}. Motivos: "
        f"{'; '.join(errores)[-300:]}"
    )


# ==========================================
# GENERAR DOCUMENTAL COMPLETO
# ==========================================

def generar_documental(tema):

    secciones = []
    previos = []

    apartados = [
        ("apertura", "Apertura")
    ]

    apartados.extend(
        (
            "capitulo",
            titulo_capitulo(item, indice)
        )

        for indice, item in enumerate(
            tema["capitulos"],
            start=1
        )
    )

    apartados.append(
        ("cierre", "Conclusión")
    )

    total = 0

    # ======================================
    # GENERAR LAS NUEVE SECCIONES
    # ======================================

    for indice, (tipo, titulo) in enumerate(apartados):

        texto = generar_seccion(
            tema,
            titulo,
            tipo,
            previos
        )

        n = contar(texto)

        secciones.append({
            "indice": indice,
            "tipo": tipo,
            "titulo": titulo,
            "texto": texto,
            "palabras": n,
            "palabra_inicial": total,
            "palabra_final": total + n
        })

        total += n

        previos.append(texto)

    # ======================================
    # COMPROBAR EXTENSIÓN TOTAL
    # ======================================

    if not MIN_TOTAL <= total <= MAX_TOTAL:

        raise RuntimeError(
            f"Guion completo de {total} palabras "
            f"fuera del margen "
            f"{MIN_TOTAL}-{MAX_TOTAL}."
        )

    # ======================================
    # GUARDAR RESULTADOS
    # ======================================

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    guion = (
        "\n\n".join(
            seccion["texto"]
            for seccion in secciones
        )
        + "\n"
    )

    (
        TRABAJO / "guion.txt"
    ).write_text(
        guion,
        encoding="utf-8"
    )

    guardar_json(
        TRABAJO / "capitulos.json",
        secciones
    )

    guardar_json(
        TRABAJO / "tema.json",
        tema
    )

    guardar_json(
        TRABAJO / "control_calidad.json",
        {
            "canal": "dato_nebular",
            "tema_id": tema["id"],
            "palabras": total,
            "secciones": 9,

            "duracion_pendiente_piper": True,

            "revision_cientifica_manual_obligatoria": True,

            "creado_utc": datetime.now(
                timezone.utc
            ).isoformat(),

            "estado": "guion_generado_pendiente_voz"
        }
    )

    print(
        f"GUION COMPLETO: {total} palabras "
        "en 9 secciones",
        flush=True
    )

    return secciones


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    print(
        "Generador de documentales largos: "
        "Dato Nebular — Fase 8",
        flush=True
    )

    tema = elegir_tema()

    print(
        "Tema seleccionado:",
        tema["tema"],
        flush=True
    )

    generar_documental(tema)


if __name__ == "__main__":
    main()
