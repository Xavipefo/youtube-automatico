"""Guiones largos de Dato Nebular, independientes de los Shorts.

Nueve secciones: apertura, siete capitulos y cierre. Qwen3/llama.cpp
crea los textos, y se ajustan los excesos de longitud exclusivamente
por frases completas. La duracion real la validara generar_voz_larga.py.
"""

import json
import os
import random
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
TEMAS = RAIZ / "canales/dato_nebular/temas_largos.json"
HISTORIAL = RAIZ / "canales/dato_nebular/historial_largos.json"
TRABAJO = RAIZ / "videos_largos/trabajo"
MODELO = RAIZ / "modelo.gguf"
LLAMA = RAIZ / "llama.cpp/build/bin/llama-cli"

# objetivo_minimo, objetivo_maximo,
# minimo_admitido, maximo_admitido, meta_recorte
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
    "Si quieres seguir descubriendo ciencia, "
    "suscríbete a Dato Nebular, "
    "deja tu Me gusta y comparte este vídeo."
)


# ==========================================
# LEER JSON
# ==========================================

def leer_json(ruta, defecto=None):

    if not ruta.is_file():

        if defecto is not None:
            return defecto

        raise FileNotFoundError(
            f"No existe: {ruta}"
        )

    return json.loads(
        ruta.read_text(
            encoding="utf-8"
        )
    )


# ==========================================
# GUARDAR JSON
# ==========================================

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

    os.replace(
        temporal,
        ruta
    )


# ==========================================
# CONTAR PALABRAS
# ==========================================

def contar(texto):

    return len(
        texto.split()
    )


# ==========================================
# LIMPIAR RESPUESTA DE QWEN3
# ==========================================

def limpiar(texto):

    """
    Elimina marcadores conocidos de Qwen3
    y mensajes tecnicos de llama.cpp.

    Las etiquetas desconocidas se conservan
    para diagnosticar el error exacto.
    """

    texto = re.sub(
        r"\x1b\[[0-9;]*[A-Za-z]",
        "",
        str(texto)
    )

    texto = texto.replace(
        "\r",
        "\n"
    )

    # ======================================
    # EVITAR QUE SE NARRE EL PROMPT
    # ======================================

    if MARCADOR in texto:

        texto = texto.rsplit(
            MARCADOR,
            1
        )[-1]

    # Compatibilidad con versiones anteriores.

    texto = texto.replace(
        "<<<FIN_INSTRUCCIONES_DATO_NEBULAR>>>",
        " "
    )

    # ======================================
    # ELIMINAR TOKENS DE CONVERSACION
    # ======================================

    texto = re.sub(
        r"<\|[^\r\n<>]{1,100}\|>",
        "",
        texto
    )

    texto = re.sub(
        (
            r"(?i)</?(?:"
            r"s|im_start|im_end|assistant|"
            r"user|system|final|answer|"
            r"text|p|br"
            r")\s*/?>"
        ),
        " ",
        texto
    )

    # ======================================
    # ELIMINAR RAZONAMIENTO INTERNO
    # ======================================

    texto = re.sub(
        r"(?is)<think\s*>.*?</think\s*>",
        " ",
        texto
    )

    # Algunos formatos devuelven únicamente
    # el cierre de la zona de razonamiento.

    if re.search(
        r"(?i)</think\s*>",
        texto
    ):

        texto = re.split(
            r"(?i)</think\s*>",
            texto
        )[-1]

    if re.search(
        r"(?i)<think\s*>",
        texto
    ):

        raise ValueError(
            "Qwen devolvio razonamiento "
            "sin cerrar: <think>"
        )

    # ======================================
    # ELIMINAR REGISTROS TECNICOS
    # ======================================

    lineas = []

    inicio_log = re.compile(
        (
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
    )

    for linea in texto.splitlines():

        if inicio_log.search(
            linea
        ):
            continue

        lineas.append(
            linea
        )

    texto = "\n".join(
        lineas
    )

    # ======================================
    # ELIMINAR IDENTIFICADORES DE ROL
    # ======================================

    texto = re.sub(
        r"(?im)^\s*(?:assistant|system|user)\s*:?\s*$",
        "",
        texto
    )

    texto = re.sub(
        r"(?i)^\s*assistant(?=[¿¡A-ZÁÉÍÓÚÜÑ])",
        "",
        texto
    )

    # ======================================
    # ELIMINAR BLOQUES DE MARKDOWN
    # ======================================

    texto = texto.strip()

    match = re.fullmatch(
        (
            r"(?s)```(?:text|plaintext)?"
            r"\s*\n(.*?)\n```"
        ),
        texto
    )

    if match:

        texto = match.group(1).strip()

    # ======================================
    # ELIMINAR ENCABEZADOS DE SECCION
    # ======================================

    texto = re.sub(
        (
            r"(?im)^\s*(?:"
            r"Apertura|"
            r"Conclusi[oó]n|"
            r"Narraci[oó]n|"
            r"Cap[ií]tulo\s*\d+|"
            r"Texto final"
            r")\s*:\s*"
        ),
        "",
        texto
    )

    return re.sub(
        r"\s+",
        " ",
        texto
    ).strip()


# ==========================================
# CONSULTAR QWEN3
# ==========================================

def consultar_qwen(
    prompt,
    max_tokens=680,
    temperatura=0.65
):

    """
    Interfaz compartida con
    generar_voz_larga.py.
    """

    if (
        not LLAMA.is_file()
        or not MODELO.is_file()
    ):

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

    comando = [
        str(LLAMA),

        "-m",
        str(MODELO),

        "-p",
        entrada,

        "-n",
        str(max_tokens),

        "-c",
        "8192",

        "--temp",
        str(temperatura),

        "--no-display-prompt",

        "--simple-io",

        "--no-show-timings",

        "--log-disable",

        "--single-turn",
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
            "Qwen3 fallo: "
            + resultado.stderr[-1200:]
        )

    texto = limpiar(
        resultado.stdout
    )

    if not texto:

        raise ValueError(
            "Qwen3 devolvio texto vacio"
        )

    return texto


# ==========================================
# DIVIDIR EN FRASES COMPLETAS
# ==========================================

def dividir_frases(texto):

    return [
        x.strip()

        for x in re.split(
            r"(?<=[.!?…])\s+",
            texto.strip()
        )

        if x.strip()
    ]


# ==========================================
# IDENTIFICAR ETIQUETAS DESCONOCIDAS
# ==========================================

def resumen_etiquetas(texto):

    """
    Muestra la etiqueta que ha provocado
    el rechazo sin imprimir todo el guion.
    """

    etiquetas = re.findall(
        r"<[^<>\n]{0,90}>",
        texto
    )

    restos = []

    for simbolo in (
        "<", ">", "{", "}"
    ):

        if (
            simbolo in texto
            and not etiquetas
        ):

            posicion = texto.find(
                simbolo
            )

            restos.append(
                repr(
                    texto[
                        max(
                            0,
                            posicion - 35
                        ):
                        posicion + 45
                    ]
                )
            )

    return (
        ", ".join(
            repr(x)
            for x in etiquetas[:4]
        )
        or
        "; ".join(
            restos[:2]
        )
    )


# ==========================================
# VALIDAR TEXTO NARRABLE
# ==========================================

def comprobar_formato(
    texto,
    nombre
):

    if not texto:

        raise ValueError(
            f"{nombre}: sin narracion"
        )

    # ======================================
    # DISTINGUIR ETIQUETAS DE COMPARADORES
    # ======================================

    etiquetas = re.findall(
        r"<[^<>\n]{0,90}>",
        texto
    )

    hay_plantilla = re.search(
        (
            r"(?i)(?:"
            r"\{\{|\}\}|"
            r"\{%|%\}|"
            r"```|"
            r"<\||"
            r"\|>"
            r")"
        ),
        texto
    )

    if (
        etiquetas
        or hay_plantilla
        or "{" in texto
        or "}" in texto
    ):

        detalle = resumen_etiquetas(
            texto
        )

        raise ValueError(
            f"{nombre}: etiquetas internas "
            f"detectadas "
            f"[{detalle or 'marcador de plantilla o llaves'}]"
        )

    # Los signos matematicos < y >
    # no se rechazan por si solos.

    # ======================================
    # DETECTAR INSTRUCCIONES FILTRADAS
    # ======================================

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

    if re.search(
        patron,
        texto
    ):

        raise ValueError(
            f"{nombre}: instrucciones "
            "o registros mezclados con la voz"
        )

    # ======================================
    # DETECTAR MARKDOWN
    # ======================================

    if re.search(
        r"(?:^|\s)(?:#|\*|•)\s",
        texto
    ):

        raise ValueError(
            f"{nombre}: listas o Markdown"
        )

    # ======================================
    # COMPROBAR FRASES
    # ======================================

    if len(
        dividir_frases(texto)
    ) < 3:

        raise ValueError(
            f"{nombre}: menos de "
            "tres frases completas"
        )

    if not re.search(
        r'[.!?…]["»]?\s*$',
        texto
    ):

        raise ValueError(
            f"{nombre}: termina con "
            "una frase incompleta"
        )


# ==========================================
# AJUSTAR LONGITUD SIN ROMPER FRASES
# ==========================================

def seleccionar_frases(
    texto,
    minimo,
    maximo,
    meta
):

    oraciones = dividir_frases(
        texto
    )

    salida = []
    actual = 0

    for frase in oraciones:

        n = contar(
            frase
        )

        if actual + n > maximo:
            break

        if (
            salida
            and actual >= meta
            and actual >= minimo
        ):
            break

        salida.append(
            frase
        )

        actual += n

        if (
            actual >= meta
            and actual >= minimo
        ):
            break

    if actual < minimo:

        raise ValueError(
            "No hay suficientes frases "
            "completas para recortar "
            f"({actual} de {minimo} palabras)"
        )

    return " ".join(
        salida
    )


# ==========================================
# ASEGURAR LLAMADAS A LA ACCION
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

    tiene_compartir = (
        "compart" in t
    )

    if (
        tiene_sub
        and tiene_like
        and tiene_compartir
    ):

        return texto

    return (
        texto.rstrip()
        + " "
        + CTA
    )


# ==========================================
# AJUSTAR TEXTO DE UNA SECCION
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

    comprobar_formato(
        texto,
        titulo
    )

    inicial = contar(
        texto
    )

    if tipo == "cierre":

        texto = asegurar_cta(
            texto
        )

    # ======================================
    # RECORTAR EXCESOS
    # ======================================

    if contar(texto) > admitido_max:

        if tipo == "cierre":

            oraciones = dividir_frases(
                texto
            )

            sin_cta = [
                f for f in oraciones

                if not any(
                    k in f.casefold()

                    for k in (
                        "suscrib",
                        "suscríb",
                        "me gusta",
                        "like",
                        "compart"
                    )
                )
            ]

            cuerpo = " ".join(
                sin_cta
            )

            presupuesto = (
                meta - contar(CTA)
            )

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
            f"{titulo}: ajustado "
            f"de {inicial} "
            f"a {contar(texto)} palabras",
            flush=True
        )

    # ======================================
    # VALIDACION FINAL
    # ======================================

    numero = contar(
        texto
    )

    if not (
        admitido_min
        <= numero
        <= admitido_max
    ):

        raise ValueError(
            f"{titulo}: {numero} palabras "
            f"(admitidas "
            f"{admitido_min}-{admitido_max})"
        )

    comprobar_formato(
        texto,
        titulo
    )

    # ======================================
    # VALIDAR CONCLUSION
    # ======================================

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
                "La conclusion ha perdido "
                "la llamada a la accion"
            )

    return texto


# ==========================================
# ELEGIR TEMA INDEPENDIENTE
# ==========================================

def elegir_tema():

    temas = leer_json(
        TEMAS
    )

    historial = leer_json(
        HISTORIAL,
        []
    )

    if (
        not isinstance(temas, list)
        or not temas
    ):

        raise ValueError(
            "temas_largos.json debe "
            "ser una lista no vacia"
        )

    if not isinstance(
        historial,
        list
    ):

        raise ValueError(
            "historial_largos.json "
            "debe ser una lista"
        )

    usados = {
        item
        if isinstance(item, str)
        else item.get("id")

        for item in historial

        if isinstance(
            item,
            (str, dict)
        )
    }

    disponibles = [
        t for t in temas

        if (
            isinstance(t, dict)
            and t.get("id") not in usados
        )
    ]

    if not disponibles:

        raise RuntimeError(
            "No quedan temas nuevos "
            "de documentales"
        )

    tema = random.choice(
        disponibles
    )

    if (
        not isinstance(
            tema.get("tema"),
            str
        )
        or not tema["tema"].strip()
        or not isinstance(
            tema.get("capitulos"),
            list
        )
        or len(
            tema["capitulos"]
        ) != 7
    ):

        raise ValueError(
            "Tema sin titulo o "
            "sin sus siete capitulos"
        )

    return tema


# ==========================================
# OBTENER TITULO DE CAPITULO
# ==========================================

def titulo_capitulo(
    item,
    indice
):

    if (
        isinstance(item, str)
        and item.strip()
    ):

        return item.strip()

    if isinstance(
        item,
        dict
    ):

        for campo in (
            "titulo",
            "tema",
            "nombre"
        ):

            if (
                isinstance(
                    item.get(campo),
                    str
                )
                and item[campo].strip()
            ):

                return item[campo].strip()

    raise ValueError(
        f"Capitulo {indice} mal configurado"
    )


# ==========================================
# CREAR PROMPT PARA QWEN3
# ==========================================

def prompt_seccion(
    tema,
    nombre,
    tipo,
    previos,
    intento
):

    minimo, maximo, _, _, _ = (
        RANGOS[tipo]
    )

    anterior = (
        " ".join(
            previos[-2:]
        )[-950:]
        if previos
        else "ninguno"
    )

    detalle = {
        "apertura": (
            "Empieza con una pregunta intrigante. "
            "Abre una incognita y promete "
            "explicaciones, sin adelantar "
            "todas las respuestas."
        ),

        "capitulo": (
            "Desarrolla el concepto con una "
            "explicacion rigurosa, un ejemplo "
            "comprensible y una transicion natural. "
            "No repitas capitulos anteriores."
        ),

        "cierre": (
            "Resume las conclusiones, plantea "
            "una pregunta final y recomienda "
            "suscribirse a Dato Nebular, "
            "dar Me gusta y compartir."
        ),
    }[tipo]

    aviso = (
        "En el intento anterior no se respeto "
        "el formato o la extension. "
        "Corrige el problema. "

        if intento > 1

        else ""
    )

    return (
        f"Escribe SOLO la voz de la seccion "
        f"'{nombre}' de un documental "
        f"cientifico en ESPANOL. "

        f"Tema: {tema['tema']}. "

        f"Enfoque: {tema.get('enfoque', '')}. "

        f"{detalle} {aviso}"

        f"Extension solicitada: "
        f"{minimo}-{maximo} palabras. "

        "No inventes estudios, cifras, fechas "
        "o nombres; distingue hechos de hipotesis. "

        "Evita relleno y repeticiones, "
        "usa frases completas y naturales. "

        f"Contexto anterior (no copiar): "
        f"{anterior}. "

        "Nada de titulos, Markdown, etiquetas, "
        "instrucciones ni introducciones. "

        "No copies el prompt: escribe "
        "solamente el texto hablado."
    )


# ==========================================
# GENERAR Y VALIDAR UNA SECCION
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

            inicial = contar(
                texto
            )

            texto = ajustar_texto(
                texto,
                titulo,
                tipo
            )

            print(
                f"{titulo}: {contar(texto)} "
                f"palabras "
                f"(original {inicial}; "
                f"intento {intento})",
                flush=True
            )

            return texto

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            mensaje = str(
                error
            )

            errores.append(
                mensaje
            )

            print(
                f"{titulo}, intento "
                f"{intento}/{MAX_INTENTOS}, "
                f"rechazado: {mensaje}",
                flush=True
            )

            # ==================================
            # GUARDAR DIAGNOSTICO
            # ==================================

            TRABAJO.mkdir(
                parents=True,
                exist_ok=True
            )

            ruta = (
                TRABAJO
                / "diagnostico_guion.json"
            )

            previo = leer_json(
                ruta,
                {}
            )

            if not isinstance(
                previo,
                dict
            ):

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
                ),
            })

            guardar_json(
                ruta,
                previo
            )

    raise RuntimeError(
        "No se consiguio una seccion valida: "
        f"{titulo}. "
        f"Motivos: {'; '.join(errores)[-300:]}"
    )


# ==========================================
# GENERAR DOCUMENTAL COMPLETO
# ==========================================

def generar_documental(
    tema
):

    secciones = []

    previos = []

    apartados = [
        (
            "apertura",
            "Apertura"
        )
    ]

    apartados.extend(

        (
            "capitulo",
            titulo_capitulo(
                x,
                i
            )
        )

        for i, x in enumerate(
            tema["capitulos"],
            start=1
        )
    )

    apartados.append(
        (
            "cierre",
            "Conclusión"
        )
    )

    total = 0

    # ======================================
    # GENERAR LAS NUEVE SECCIONES
    # ======================================

    for i, (
        tipo,
        titulo
    ) in enumerate(
        apartados
    ):

        texto = generar_seccion(
            tema,
            titulo,
            tipo,
            previos
        )

        n = contar(
            texto
        )

        secciones.append({

            "indice": i,

            "tipo": tipo,

            "titulo": titulo,

            "texto": texto,

            "palabras": n,

            "palabra_inicial": total,

            "palabra_final": total + n,
        })

        total += n

        previos.append(
            texto
        )

    # ======================================
    # VALIDAR LONGITUD TOTAL
    # ======================================

    if not (
        MIN_TOTAL
        <= total
        <= MAX_TOTAL
    ):

        raise RuntimeError(
            f"Guion completo de {total} "
            "palabras fuera del "
            f"margen {MIN_TOTAL}-{MAX_TOTAL}."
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
            s["texto"]
            for s in secciones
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

            "revision_cientifica_manual_obligatoria": (
                True
            ),

            "creado_utc": (
                datetime.now(
                    timezone.utc
                ).isoformat()
            ),

            "estado": (
                "guion_generado_pendiente_voz"
            ),
        }
    )

    print(
        f"GUION COMPLETO: "
        f"{total} palabras "
        "en 9 secciones",
        flush=True
    )

    return secciones


# ==========================================
# MAIN
# ==========================================

def main():

    print(
        "Generador de documentales largos: "
        "Dato Nebular",
        flush=True
    )

    tema = elegir_tema()

    print(
        "Tema seleccionado:",
        tema["tema"],
        flush=True
    )

    generar_documental(
        tema
    )


if __name__ == "__main__":

    main()
