"""Guiones largos de Dato Nebular, independientes de los Shorts.

Nueve secciones: apertura, siete capitulos y cierre.
Los excesos de longitud se ajustan por frases completas.
La duracion real se validara despues con Piper.
"""

import json
import os
import random
import re
import subprocess

from datetime import datetime, timezone
from pathlib import Path


RAIZ = Path(__file__).resolve().parent

TEMAS = (
    RAIZ / "canales/dato_nebular/temas_largos.json"
)

HISTORIAL = (
    RAIZ / "canales/dato_nebular/historial_largos.json"
)

TRABAJO = (
    RAIZ / "videos_largos/trabajo"
)

MODELO = RAIZ / "modelo.gguf"

LLAMA = (
    RAIZ / "llama.cpp/build/bin/llama-cli"
)


# ==========================================
# LIMITES DE EXTENSION
# ==========================================

# Cada elemento contiene:
# minimo solicitado, maximo solicitado,
# minimo admitido, maximo admitido,
# objetivo de recorte.

RANGOS = {
    "apertura": (80, 145, 72, 155, 132),
    "capitulo": (185, 255, 160, 270, 235),
    "cierre": (85, 145, 72, 155, 128),
}

MAX_INTENTOS = 3

MIN_TOTAL = 1200
MAX_TOTAL = 2200

MARCADOR = (
    "<<<FIN_INSTRUCCIONES_DATO_NEBULAR>>>"
)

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
# LIMPIAR RESPUESTA DE QWEN
# ==========================================

def limpiar(texto):

    texto = re.sub(
        r"\x1b\[[0-9;]*[a-zA-Z]",
        "",
        str(texto)
    )

    # Evitar que el prompt aparezca
    # mezclado con la narracion.

    if MARCADOR in texto:

        texto = texto.rsplit(
            MARCADOR,
            1
        )[-1]

    # El razonamiento interno de Qwen
    # no debe formar parte del video.

    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.I | re.S
    )

    if re.search(
        r"</?think>",
        texto,
        flags=re.I
    ):

        raise ValueError(
            "Qwen devolvio razonamiento "
            "sin cerrar"
        )

    # Eliminar registros tecnicos.

    texto = re.split(
        (
            r"(?im)^\s*(?:"
            r"llama_perf_|"
            r"prompt eval|"
            r"eval time|"
            r"total time|"
            r"> Exiting)"
        ),
        texto,
        maxsplit=1
    )[0]

    texto = re.sub(
        r"<\|[^>]+\|>",
        "",
        texto
    )

    texto = re.sub(
        r"(?is)^\s*```[^\n]*\n|\n```\s*$",
        "",
        texto.strip()
    )

    texto = re.sub(
        (
            r"^\s*(?:"
            r"Apertura|"
            r"Conclusi[oó]n|"
            r"Narraci[oó]n|"
            r"Cap[ií]tulo\s*\d+"
            r")\s*:\s*"
        ),
        "",
        texto,
        flags=re.I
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

    # Esta funcion tambien es utilizada
    # por generar_voz_larga.py.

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
# SEPARAR FRASES COMPLETAS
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


# ==========================================
# COMPROBAR FORMATO DEL TEXTO
# ==========================================

def comprobar_formato(
    texto,
    nombre
):

    if not texto:

        raise ValueError(
            f"{nombre}: sin narracion"
        )

    if any(
        x in texto
        for x in (
            "<", ">", "```", "{", "}"
        )
    ):

        raise ValueError(
            f"{nombre}: etiquetas internas"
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
        r"fin_instrucciones_dato_nebular|"
        r"escribe solo la voz de la seccion|"
        r"extension solicitada|"
        r"no copies el prompt|"
        r"contexto anterior)"
    )

    if re.search(
        patron,
        texto
    ):

        raise ValueError(
            f"{nombre}: instrucciones "
            "o registros mezclados con la voz"
        )

    if re.search(
        r"(?:^|\s)(?:#|\*|•)\s",
        texto
    ):

        raise ValueError(
            f"{nombre}: listas o Markdown"
        )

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
# RECORTAR POR FRASES COMPLETAS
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

    contenido = texto.casefold()

    tiene_sub = (
        "suscrib" in contenido
        or "suscríb" in contenido
    )

    tiene_like = (
        "me gusta" in contenido
        or "like" in contenido
    )

    tiene_compartir = (
        "compart" in contenido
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
# AJUSTAR EXTENSION DE UNA SECCION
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

    # Comprobar primero que realmente
    # es texto narrable.

    comprobar_formato(
        texto,
        titulo
    )

    inicial = contar(
        texto
    )

    # ======================================
    # PROTEGER CONCLUSION
    # ======================================

    if tipo == "cierre":

        texto = asegurar_cta(
            texto
        )

    # ======================================
    # RECORTAR EXCESOS
    # ======================================

    if contar(texto) > admitido_max:

        if tipo == "cierre":

            # En la conclusion conservamos
            # el resumen y añadimos una
            # llamada a la accion completa.

            oraciones = dividir_frases(
                texto
            )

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
            )

            texto += (
                " " + CTA
            )

        else:

            texto = seleccionar_frases(
                texto,
                admitido_min,
                admitido_max,
                meta
            )

        print(
            f"{titulo}: ajustado de "
            f"{inicial} a {contar(texto)} "
            "palabras, conservando "
            "frases completas",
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

        contenido = texto.casefold()

        tiene_sub = (
            "suscrib" in contenido
            or "suscríb" in contenido
        )

        tiene_like = (
            "me gusta" in contenido
            or "like" in contenido
        )

        tiene_compartir = (
            "compart" in contenido
        )

        if not (
            tiene_sub
            and tiene_like
            and tiene_compartir
        ):

            raise ValueError(
                "La conclusion ha perdido "
                "la llamada a la accion"
            )

    return texto


# ==========================================
# ELEGIR TEMA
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

        tema

        for tema in temas

        if (
            isinstance(tema, dict)
            and tema.get("id") not in usados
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
        or len(tema["capitulos"]) != 7
    ):

        raise ValueError(
            "Tema sin titulo o "
            "sin sus siete capitulos"
        )

    return tema


# ==========================================
# TITULOS DE LOS CAPITULOS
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
# CREAR PROMPT DE CADA SECCION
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

    for intento in range(
        1,
        MAX_INTENTOS + 1
    ):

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

            # ==================================
            # ACEPTAR O AJUSTAR
            # ==================================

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

            print(
                f"{titulo}, "
                f"intento {intento}/{MAX_INTENTOS}, "
                f"rechazado: {error}",
                flush=True
            )

    raise RuntimeError(
        "No se consiguio una seccion valida: "
        + titulo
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
            titulo_capitulo(
                item,
                indice
            )
        )

        for indice, item in enumerate(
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
    # VALIDAR GUION COMPLETO
    # ======================================

    if not (
        MIN_TOTAL
        <= total
        <= MAX_TOTAL
    ):

        raise RuntimeError(
            f"Guion completo de {total} "
            "palabras fuera del margen "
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
