"""
Dato Nebular: narracion larga con ajuste limitado de duracion.

Lee el guion largo y sus nueve secciones, narra con Piper y comprueba
la duracion REAL. Si hace falta, utiliza Qwen3 local para ampliar o
resumir el desarrollo de algunos capitulos (nunca la apertura o cierre).

Solo guarda la nueva narracion, guion, capitulos y timeline cuando el
resultado final dura entre 10 y 15 minutos. No sube ni publica videos.
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import wave
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
TRABAJO = RAIZ / "videos_largos" / "trabajo"
GUION = TRABAJO / "guion.txt"
CAPITULOS = TRABAJO / "capitulos.json"
TEMA = TRABAJO / "tema.json"
CONTROL = TRABAJO / "control_calidad.json"
MODELO = RAIZ / "voz" / "es_ES-sharvard-medium.onnx"
CONFIG_MODELO = RAIZ / "voz" / "es_ES-sharvard-medium.onnx.json"

AUDIO_DIR = TRABAJO / "audio"
SECCIONES_DIR = AUDIO_DIR / "secciones"
NARRACION = AUDIO_DIR / "narracion.wav"
TIMELINE = AUDIO_DIR / "timeline.json"
CAPITULOS_YOUTUBE = TRABAJO / "capitulos_youtube.txt"
DIAGNOSTICO = TRABAJO / "diagnostico_duracion.json"

MIN_SEGUNDOS = 600
MAX_SEGUNDOS = 900

# Objetivos con margen respecto a los limites.
OBJETIVO_SI_CORTO = 645
OBJETIVO_SI_LARGO = 850

PAUSA_SEGUNDOS = 0.4
TIMEOUT_PIPER = 360

# Evitar un consumo indefinido de GitHub Actions.
MAX_AJUSTES = 6
INTENTOS_QWEN = 2


# ==========================================
# LEER JSON
# ==========================================

def leer_json(ruta, defecto=None):

    if not ruta.is_file():
        return defecto

    return json.loads(
        ruta.read_text(
            encoding="utf-8"
        )
    )


# ==========================================
# GUARDAR JSON
# ==========================================

def guardar_json(ruta, datos):

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporal = ruta.with_name(
        ruta.name + ".tmp"
    )

    temporal.write_text(
        json.dumps(
            datos,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    os.replace(
        temporal,
        ruta
    )


# ==========================================
# GUARDAR TEXTO
# ==========================================

def guardar_texto(ruta, texto):

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporal = ruta.with_name(
        ruta.name + ".tmp"
    )

    temporal.write_text(
        texto,
        encoding="utf-8"
    )

    os.replace(
        temporal,
        ruta
    )


# ==========================================
# LIMPIAR ESPACIOS
# ==========================================

def limpio(texto):

    return re.sub(
        r"\s+",
        " ",
        str(texto)
    ).strip()


# ==========================================
# CONTAR PALABRAS
# ==========================================

def palabras(texto):

    return len(
        limpio(texto).split()
    )


# ==========================================
# VALIDAR ENTRADAS
# ==========================================

def validar_entradas():

    archivos = (
        GUION,
        CAPITULOS,
        MODELO,
        CONFIG_MODELO
    )

    for archivo in archivos:

        if (
            not archivo.is_file()
            or archivo.stat().st_size == 0
        ):

            raise FileNotFoundError(
                "Falta archivo necesario: "
                f"{archivo}"
            )

    if shutil.which("piper") is None:

        raise RuntimeError(
            "No se encuentra piper. "
            "El workflow debe instalar piper-tts."
        )

    secciones = leer_json(
        CAPITULOS
    )

    if (
        not isinstance(secciones, list)
        or len(secciones) != 9
    ):

        raise ValueError(
            "capitulos.json debe contener "
            "nueve secciones."
        )

    tipos = [
        s.get("tipo")
        if isinstance(s, dict)
        else None

        for s in secciones
    ]

    estructura = (
        ["apertura"]
        + ["capitulo"] * 7
        + ["cierre"]
    )

    if tipos != estructura:

        raise ValueError(
            "Las secciones deben ser "
            "apertura, siete capitulos y cierre."
        )

    # ======================================
    # VALIDAR TEXTOS
    # ======================================

    for i, seccion in enumerate(
        secciones
    ):

        titulo = seccion.get(
            "titulo"
        )

        texto = seccion.get(
            "texto"
        )

        if (
            not isinstance(titulo, str)
            or not titulo.strip()
        ):

            raise ValueError(
                f"Titulo no valido en "
                f"seccion {i + 1}."
            )

        if (
            not isinstance(texto, str)
            or palabras(texto) < 20
        ):

            raise ValueError(
                f"Texto insuficiente en "
                f"seccion {i + 1}."
            )

    # ======================================
    # COMPROBAR GUION COMPLETO
    # ======================================

    original = limpio(
        GUION.read_text(
            encoding="utf-8"
        )
    )

    unido = limpio(
        " ".join(
            s["texto"]
            for s in secciones
        )
    )

    if original != unido:

        raise ValueError(
            "guion.txt y capitulos.json "
            "no coinciden."
        )

    tema = leer_json(
        TEMA,
        {}
    )

    if not isinstance(tema, dict):

        raise ValueError(
            "tema.json debe ser un objeto."
        )

    return (
        secciones,
        tema
    )


# ==========================================
# GENERAR FRAGMENTO CON PIPER
# ==========================================

def generar_fragmento(texto, destino):

    comando = [
        "piper",
        "--model",
        str(MODELO),
        "--output_file",
        str(destino)
    ]

    resultado = subprocess.run(
        comando,
        input=limpio(texto) + "\n",
        text=True,
        capture_output=True,
        timeout=TIMEOUT_PIPER,
        cwd=RAIZ,
        check=False
    )

    if resultado.returncode != 0:

        raise RuntimeError(
            "Error de Piper: "
            + resultado.stderr[-1200:]
        )

    if (
        not destino.is_file()
        or destino.stat().st_size < 1024
    ):

        raise RuntimeError(
            "Piper genero audio vacio: "
            + destino.name
        )


# ==========================================
# LEER INFORMACION WAV
# ==========================================

def info_wav(ruta):

    with wave.open(
        str(ruta),
        "rb"
    ) as audio:

        if (
            audio.getcomptype() != "NONE"
            or audio.getframerate() <= 0
            or audio.getnchannels() not in (1, 2)
            or audio.getsampwidth() != 2
            or audio.getnframes() <= 0
        ):

            raise ValueError(
                "WAV PCM de 16 bits invalido: "
                + ruta.name
            )

        return {
            "frecuencia": audio.getframerate(),

            "canales": audio.getnchannels(),

            "ancho": audio.getsampwidth(),

            "frames": audio.getnframes(),

            "segundos": (
                audio.getnframes()
                / audio.getframerate()
            ),
        }


# ==========================================
# CALCULAR DURACION TOTAL
# ==========================================

def segundos_totales(piezas):

    voces = sum(
        pieza["info"]["segundos"]
        for pieza in piezas
    )

    pausas = (
        PAUSA_SEGUNDOS
        * (len(piezas) - 1)
    )

    return voces + pausas


# ==========================================
# CALCULAR RITMO DE NARRACION
# ==========================================

def palabras_por_segundo(
    secciones,
    piezas
):

    duracion_voz = sum(
        pieza["info"]["segundos"]
        for pieza in piezas
    )

    total_palabras = sum(
        palabras(s["texto"])
        for s in secciones
    )

    return (
        total_palabras
        / max(1, duracion_voz)
    )


# ==========================================
# DIVIDIR TEXTO EN FRASES
# ==========================================

def frases(texto):

    return [
        parte.strip()

        for parte in re.split(
            r"(?<=[.!?])\s+",
            limpio(texto)
        )

        if parte.strip()
    ]


# ==========================================
# COMPROBAR TEXTO DE QWEN
# ==========================================

def comprobar_texto_modelo(texto, minimo_frases=2):

    texto = limpio(
        texto
    )

    contiene_etiquetas = (
        "<" in texto
        or ">" in texto
        or "```" in texto
    )

    formato_incorrecto = re.search(
        r"(?i)(\bcap[ií]tulo\s+\d+\b|"
        r"\bcomo modelo de lenguaje\b)",
        texto
    )

    contiene_listas = re.search(
        r"(?:^|\s)[#*•]",
        texto
    )

    if (
        not texto
        or contiene_etiquetas
        or formato_incorrecto
        or contiene_listas
    ):

        raise ValueError(
            "Qwen devolvio etiquetas "
            "o un formato no narrable."
        )

    if len(
        frases(texto)
    ) < minimo_frases or not re.search(r"[.!?]$", texto):

        raise ValueError(
            "Qwen devolvio muy pocas "
            "frases completas."
        )

    return texto


# ==========================================
# REUTILIZAR QWEN3 DEL GENERADOR
# ==========================================

def obtener_qwen():

    # Se carga unicamente cuando
    # necesitamos corregir la duracion.

    from generar_guion_largo import (
        consultar_qwen
    )

    return consultar_qwen


# ==========================================
# AMPLIAR O RESUMIR UN CAPITULO
# ==========================================

def corregir_capitulo(
    texto,
    titulo,
    tema,
    acortar,
    cantidad
):

    partes = frases(
        texto
    )

    if len(partes) < 5:

        raise ValueError(
            "Capitulo con muy pocas frases "
            "para ajustar con seguridad."
        )

    consulta = obtener_qwen()

    tema_nombre = str(
        tema.get(
            "tema",
            "Tema cientifico"
        )
    )

    enfoque = str(
        tema.get(
            "enfoque",
            ""
        )
    )

    # ======================================
    # CASO 1: DOCUMENTAL DEMASIADO LARGO
    # ======================================

    if acortar:

        primera = partes[0]
        ultima = partes[-1]

        centro = " ".join(
            partes[1:-1]
        )

        originales = palabras(
            centro
        )

        meta = max(
            45,
            originales - cantidad
        )

        rango_bajo = max(
            40,
            meta - 16
        )

        rango_alto = (
            meta + 12
        )

        prompt = f"""
Redacta UNICAMENTE una version mas concisa
del DESARROLLO CENTRAL de este capitulo
de un documental cientifico en español.

TEMA:
{tema_nombre}

CAPITULO:
{titulo}

ENFOQUE:
{enfoque}

Debes conservar los hechos y la explicacion,
sin añadir datos, cifras o afirmaciones nuevas.

Conserva las peticiones de Me gusta
si existen.

Primera frase que se mantiene:
{primera}

Ultima frase que se mantiene:
{ultima}

DESARROLLO ORIGINAL:
{centro}

Escribe entre {rango_bajo} y {rango_alto}
palabras del desarrollo central.

No incluyas la primera ni la ultima frase.

No utilices Markdown, encabezados,
etiquetas ni comentarios sobre la tarea.

DEVUELVE SOLO EL DESARROLLO NARRABLE:
""".strip()

    # ======================================
    # CASO 2: DOCUMENTAL DEMASIADO CORTO
    # ======================================

    else:

        minimo = max(
            18,
            cantidad - 18
        )

        maximo = (
            cantidad + 25
        )

        prompt = f"""
Escribe SOLO una breve AMPLIACION para
insertar dentro de un capitulo de un
documental cientifico en español.

TEMA:
{tema_nombre}

CAPITULO:
{titulo}

ENFOQUE:
{enfoque}

CAPITULO EXISTENTE:
{texto}

Explica con una analogia o razonamiento
adicional un concepto YA mencionado.

No aportes datos nuevos que requieran fuentes,
cifras, nombres, fechas o descubrimientos.

No repitas ideas ni frases. Escribe frases completas con puntuacion final.

Mantén un tono cientifico preciso y natural.

No presentes hipotesis como hechos.

Escribe entre {minimo} y {maximo} palabras.

No cierres el capitulo ni añadas
llamadas a la accion.

No utilices listas, Markdown ni encabezados.

DEVUELVE SOLO EL TEXTO A INSERTAR:
""".strip()

    # ======================================
    # INTENTAR GENERAR CORRECCION
    # ======================================

    errores = []

    for intento in range(
        1,
        INTENTOS_QWEN + 1
    ):

        try:

            respuesta = (
                comprobar_texto_modelo(
                    consulta(
                        prompt + ("\nCorrige el intento anterior: " + errores[-1][:250] if errores else ""),
                        max_tokens=(
                            950
                            if acortar
                            else 420
                        )
                    ),
                    minimo_frases=2 if acortar else 1
                )
            )

            n = palabras(
                respuesta
            )

            # ==================================
            # VALIDAR RESUMEN
            # ==================================

            if acortar:

                candidato = limpio(
                    primera
                    + " "
                    + respuesta
                    + " "
                    + ultima
                )

                reduccion = (
                    palabras(texto)
                    - palabras(candidato)
                )

                if not (
                    12
                    <= reduccion
                    <= cantidad + 38
                ):

                    raise ValueError(
                        "Reduccion insuficiente "
                        "o excesiva: "
                        f"{reduccion} palabras."
                    )

            # ==================================
            # VALIDAR AMPLIACION
            # ==================================

            else:

                if not (
                    minimo <= n <= maximo
                ):

                    raise ValueError(
                        f"Ampliacion de {n} palabras; "
                        f"solicitadas {minimo}-{maximo}."
                    )

                posicion = max(
                    2,
                    min(
                        len(partes) - 2,
                        round(
                            len(partes) * 0.60
                        )
                    )
                )

                candidato = limpio(
                    " ".join(
                        partes[:posicion]
                        + [respuesta]
                        + partes[posicion:]
                    )
                )

            # ==================================
            # CONSERVAR LLAMADAS A LA ACCION
            # ==================================

            anterior = limpio(
                texto
            ).casefold()

            nuevo = candidato.casefold()

            llamadas = (
                "me gusta",
                "suscríb",
                "suscrib",
                "comparte",
                "compartir"
            )

            for llamada in llamadas:

                if (
                    llamada in anterior
                    and llamada not in nuevo
                ):

                    raise ValueError(
                        "El ajuste ha eliminado "
                        "una llamada a la accion."
                    )

            if palabras(candidato) < 95:

                raise ValueError(
                    "El capitulo resultante "
                    "es demasiado corto."
                )

            print(
                f"Qwen aceptado en intento {intento}: "
                f"{palabras(texto)} -> "
                f"{palabras(candidato)} palabras",
                flush=True
            )

            return candidato

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            errores.append(
                str(error)
            )

            print(
                "Ajuste Qwen rechazado "
                f"({intento}/{INTENTOS_QWEN}): "
                f"{error}",
                flush=True
            )

    raise RuntimeError(
        "No se pudo ajustar el capitulo: "
        + "; ".join(errores)[-500:]
    )


# ==========================================
# AJUSTAR DURACION DEL DOCUMENTAL
# ==========================================

def ajustar_duracion(
    secciones,
    piezas,
    carpeta,
    tema
):

    inicial = segundos_totales(
        piezas
    )

    duracion = inicial

    cambios = []

    # Priorizamos capitulos centrales.
    # El capitulo 5 queda para el final,
    # porque contiene la peticion de Me gusta.

    orden = [
        2,
        3,
        4,
        6,
        7,
        1,
        5
    ]

    for indice in orden:

        # ==================================
        # COMPROBAR DURACION
        # ==================================

        if (
            MIN_SEGUNDOS
            <= duracion
            <= MAX_SEGUNDOS
        ):

            break

        if len(cambios) >= MAX_AJUSTES:

            break

        acortar = (
            duracion > MAX_SEGUNDOS
        )

        objetivo = (
            OBJETIVO_SI_LARGO
            if acortar
            else OBJETIVO_SI_CORTO
        )

        diferencia = abs(
            objetivo - duracion
        )

        pendiente = max(
            1,
            MAX_AJUSTES - len(cambios)
        )

        ritmo = palabras_por_segundo(
            secciones,
            piezas
        )

        incremento_estimado = round(
            diferencia
            * ritmo
            / pendiente
        )

        # ==================================
        # LIMITAR CANTIDAD DE TEXTO
        # ==================================

        if acortar:

            cantidad = max(
                25,
                min(
                    85,
                    incremento_estimado
                )
            )

        else:

            cantidad = max(
                60,
                min(
                    115,
                    incremento_estimado
                )
            )

        anterior = secciones[
            indice
        ]["texto"]

        titulo = secciones[
            indice
        ]["titulo"]

        print(
            "Ajustando:",
            titulo,
            "-",
            "resumir"
            if acortar
            else "ampliar",
            f"{cantidad} palabras aprox.",
            flush=True
        )

        # ==================================
        # INTENTAR CAMBIO DE CAPITULO
        # ==================================

        try:

            candidato = corregir_capitulo(
                anterior,
                titulo,
                tema,
                acortar,
                cantidad
            )

            # ==================================
            # NARRAR SOLO EL CAPITULO MODIFICADO
            # ==================================

            nueva_ruta = (
                carpeta
                / f"ajuste_{indice:02d}.wav"
            )

            generar_fragmento(
                candidato,
                nueva_ruta
            )

            nueva_info = info_wav(
                nueva_ruta
            )

            vieja_info = piezas[
                indice
            ]["info"]

            formato_viejo = (
                vieja_info["frecuencia"],
                vieja_info["canales"],
                vieja_info["ancho"]
            )

            formato_nuevo = (
                nueva_info["frecuencia"],
                nueva_info["canales"],
                nueva_info["ancho"]
            )

            if (
                formato_viejo
                != formato_nuevo
            ):

                raise ValueError(
                    "El nuevo audio tiene "
                    "un formato diferente."
                )

            # ==================================
            # MEDIR MEJORA REAL
            # ==================================

            delta = (
                nueva_info["segundos"]
                - vieja_info["segundos"]
            )

            resultado = (
                duracion + delta
            )

            if acortar:

                mejora_invalida = (
                    delta >= -1.0
                    or resultado < MIN_SEGUNDOS
                )

            else:

                mejora_invalida = (
                    delta <= 1.0
                    or resultado > MAX_SEGUNDOS
                )

            if mejora_invalida:

                raise ValueError(
                    "El audio corregido no mejora "
                    "la duracion: "
                    f"{delta:+.1f} segundos."
                )

            # ==================================
            # ACEPTAR EL FRAGMENTO
            # ==================================

            os.replace(
                nueva_ruta,
                piezas[indice]["ruta"]
            )

            piezas[indice]["info"] = (
                nueva_info
            )

            secciones[indice]["texto"] = (
                candidato
            )

            secciones[indice]["palabras"] = (
                palabras(candidato)
            )

            duracion = segundos_totales(
                piezas
            )

            cambios.append({

                "capitulo": indice,

                "titulo": titulo,

                "modo": (
                    "resumen"
                    if acortar
                    else "ampliacion"
                ),

                "segundos_diferencia": round(
                    delta,
                    2
                ),

                "duracion_acumulada_segundos": (
                    round(
                        duracion,
                        2
                    )
                ),
            })

            print(
                "Nueva duracion estimada: "
                f"{duracion / 60:.2f} minutos",
                flush=True
            )

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            print(
                "Se conserva el capitulo "
                "original:",
                error,
                flush=True
            )

    return (
        inicial,
        segundos_totales(piezas),
        cambios
    )


# ==========================================
# FORMATO DE TIEMPO YOUTUBE
# ==========================================

def marca_tiempo(segundos):

    total = max(
        0,
        int(segundos)
    )

    horas, resto = divmod(
        total,
        3600
    )

    minutos, segundos = divmod(
        resto,
        60
    )

    if horas:

        return (
            f"{horas:02d}:"
            f"{minutos:02d}:"
            f"{segundos:02d}"
        )

    return (
        f"{minutos:02d}:"
        f"{segundos:02d}"
    )


# ==========================================
# MONTAR NARRACION COMPLETA
# ==========================================

def montar_wav(
    piezas,
    secciones,
    destino
):

    formato = piezas[0]["info"]

    frecuencia = formato[
        "frecuencia"
    ]

    canales = formato[
        "canales"
    ]

    ancho = formato[
        "ancho"
    ]

    pausa_frames = round(
        PAUSA_SEGUNDOS * frecuencia
    )

    silencio = (
        b"\0"
        * pausa_frames
        * canales
        * ancho
    )

    frames = 0

    timeline = []

    # ======================================
    # CREAR ARCHIVO WAV FINAL
    # ======================================

    with wave.open(
        str(destino),
        "wb"
    ) as salida:

        salida.setnchannels(
            canales
        )

        salida.setsampwidth(
            ancho
        )

        salida.setframerate(
            frecuencia
        )

        for i, (
            pieza,
            seccion
        ) in enumerate(
            zip(
                piezas,
                secciones
            )
        ):

            info = pieza["info"]

            formato_actual = (
                info["frecuencia"],
                info["canales"],
                info["ancho"]
            )

            formato_esperado = (
                frecuencia,
                canales,
                ancho
            )

            if (
                formato_actual
                != formato_esperado
            ):

                raise ValueError(
                    "Formatos WAV inconsistentes."
                )

            inicio = (
                frames / frecuencia
            )

            # ==================================
            # AÑADIR FRAGMENTO
            # ==================================

            with wave.open(
                str(pieza["ruta"]),
                "rb"
            ) as origen:

                while True:

                    bloque = origen.readframes(
                        65536
                    )

                    if not bloque:
                        break

                    salida.writeframesraw(
                        bloque
                    )

            frames += info[
                "frames"
            ]

            fin_voz = (
                frames / frecuencia
            )

            # ==================================
            # PAUSA ENTRE SECCIONES
            # ==================================

            if i < len(piezas) - 1:

                salida.writeframesraw(
                    silencio
                )

                frames += (
                    pausa_frames
                )

            fin_seccion = (
                frames / frecuencia
            )

            # ==================================
            # GUARDAR TIEMPOS
            # ==================================

            timeline.append({

                "indice": i,

                "tipo": seccion["tipo"],

                "titulo": seccion["titulo"],

                "texto": seccion["texto"],

                "palabras": palabras(
                    seccion["texto"]
                ),

                "archivo_audio": str(
                    (
                        SECCIONES_DIR
                        / pieza["ruta"].name
                    ).relative_to(RAIZ)
                ),

                "inicio_segundos": round(
                    inicio,
                    3
                ),

                "fin_voz_segundos": round(
                    fin_voz,
                    3
                ),

                "fin_seccion_segundos": round(
                    fin_seccion,
                    3
                ),

                "duracion_voz_segundos": round(
                    info["segundos"],
                    3
                ),

                "marca_youtube": (
                    marca_tiempo(inicio)
                ),
            })

    # ======================================
    # COMPROBAR DURACION
    # ======================================

    duracion = info_wav(
        destino
    )["segundos"]

    calculada = (
        frames / frecuencia
    )

    if abs(
        duracion - calculada
    ) > 0.01:

        raise RuntimeError(
            "El WAV final no coincide "
            "con la suma de fragmentos."
        )

    return (
        timeline,
        duracion
    )


# ==========================================
# GUARDAR RESULTADOS VALIDADOS
# ==========================================

def guardar_resultados(
    secciones,
    piezas,
    audio,
    timeline,
    duracion,
    original,
    cambios
):

    # ======================================
    # COMPROBAR LIMITES
    # ======================================

    if not (
        MIN_SEGUNDOS
        <= duracion
        <= MAX_SEGUNDOS
    ):

        raise RuntimeError(
            "La duracion final "
            "no es valida."
        )

    for seccion in timeline:

        tiempo_seccion = (
            seccion["fin_seccion_segundos"]
            - seccion["inicio_segundos"]
        )

        if tiempo_seccion < 10:

            raise RuntimeError(
                "Una seccion dura "
                "menos de diez segundos."
            )

    # ======================================
    # RECONSTRUIR GUION
    # ======================================

    texto_final = (
        "\n\n".join(
            limpio(
                s["texto"]
            )
            for s in secciones
        )
        + "\n"
    )

    cuenta = 0

    for seccion in secciones:

        n = palabras(
            seccion["texto"]
        )

        seccion["palabras"] = n

        seccion["palabra_inicial"] = (
            cuenta
        )

        cuenta += n

        seccion["palabra_final"] = (
            cuenta
        )

    # ======================================
    # GUARDAR AUDIOS
    # ======================================

    AUDIO_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if SECCIONES_DIR.exists():

        shutil.rmtree(
            SECCIONES_DIR
        )

    SECCIONES_DIR.mkdir(
        parents=True
    )

    for pieza in piezas:

        shutil.copy2(
            pieza["ruta"],
            SECCIONES_DIR
            / pieza["ruta"].name
        )

    os.replace(
        audio,
        NARRACION
    )

    # ======================================
    # GUARDAR GUION ACTUALIZADO
    # ======================================

    guardar_texto(
        GUION,
        texto_final
    )

    guardar_json(
        CAPITULOS,
        secciones
    )

    # ======================================
    # GUARDAR CAPITULOS YOUTUBE
    # ======================================

    texto_capitulos = (
        "\n".join(

            f"{s['marca_youtube']} "
            f"{s['titulo']}"

            for s in timeline

        )
        + "\n"
    )

    guardar_texto(
        CAPITULOS_YOUTUBE,
        texto_capitulos
    )

    # ======================================
    # GUARDAR TIMELINE
    # ======================================

    guardar_json(
        TIMELINE,
        {

            "canal": "dato_nebular",

            "formato": "documental_largo",

            "archivo_audio": str(
                NARRACION.relative_to(RAIZ)
            ),

            "duracion_total_segundos": round(
                duracion,
                3
            ),

            "duracion_total_minutos": round(
                duracion / 60,
                2
            ),

            "pausa_entre_secciones_segundos": (
                PAUSA_SEGUNDOS
            ),

            "secciones": timeline,
        }
    )

    # ======================================
    # ACTUALIZAR CONTROL DE CALIDAD
    # ======================================

    control = leer_json(
        CONTROL,
        {}
    )

    if not isinstance(
        control,
        dict
    ):

        raise ValueError(
            "control_calidad.json "
            "debe ser un objeto."
        )

    control.update({

        "palabras": cuenta,

        "duracion_inicial_segundos": round(
            original,
            3
        ),

        "duracion_real_segundos": round(
            duracion,
            3
        ),

        "duracion_real_minutos": round(
            duracion / 60,
            2
        ),

        "audio_validado": True,

        "guion_ajustado_automaticamente": (
            bool(cambios)
        ),

        "numero_ajustes": len(
            cambios
        ),

        "estado": (
            "audio_generado_pendiente_"
            "montaje_y_revision"
        ),

        "audio_generado_utc": (
            datetime.now(
                timezone.utc
            ).isoformat()
        ),

        "archivo_audio": str(
            NARRACION.relative_to(RAIZ)
        ),

        "archivo_timeline": str(
            TIMELINE.relative_to(RAIZ)
        ),

        "revision_cientifica_manual_obligatoria": (
            True
        ),
    })

    guardar_json(
        CONTROL,
        control
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    secciones, tema = (
        validar_entradas()
    )

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # PREPARAR CARPETA TEMPORAL
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="voz_larga_",
        dir=TRABAJO
    ) as temporal:

        carpeta = Path(
            temporal
        )

        piezas = []

        # ==================================
        # GENERAR NUEVE FRAGMENTOS
        # ==================================

        for i, seccion in enumerate(
            secciones
        ):

            nombre = (
                f"{i:02d}_"
                f"{seccion['tipo']}.wav"
            )

            ruta = (
                carpeta / nombre
            )

            print(
                f"Piper: {i + 1}/9 - "
                f"{seccion['titulo']}",
                flush=True
            )

            generar_fragmento(
                seccion["texto"],
                ruta
            )

            info = info_wav(
                ruta
            )

            # ==============================
            # VALIDAR FORMATO
            # ==============================

            if piezas:

                previo = piezas[0][
                    "info"
                ]

                formato_actual = (
                    info["frecuencia"],
                    info["canales"],
                    info["ancho"]
                )

                formato_previo = (
                    previo["frecuencia"],
                    previo["canales"],
                    previo["ancho"]
                )

                if (
                    formato_actual
                    != formato_previo
                ):

                    raise RuntimeError(
                        "Piper produjo WAV "
                        "de distinto formato."
                    )

            piezas.append({

                "ruta": ruta,

                "info": info
            })

        # ==================================
        # MEDIR DURACION INICIAL
        # ==================================

        inicial = segundos_totales(
            piezas
        )

        print(
            "Narracion inicial: "
            f"{inicial / 60:.2f} minutos",
            flush=True
        )

        cambios = []

        estimado = inicial

        # ==================================
        # AJUSTAR SOLO SI ES NECESARIO
        # ==================================

        if not (
            MIN_SEGUNDOS
            <= inicial
            <= MAX_SEGUNDOS
        ):

            print(
                "Ajuste automatico de "
                "duracion activado "
                "(Qwen3 local).",
                flush=True
            )

            (
                inicial,
                estimado,
                cambios
            ) = ajustar_duracion(
                secciones,
                piezas,
                carpeta,
                tema
            )

        # ==================================
        # GUARDAR DIAGNOSTICO
        # ==================================

        diagnostico = {

            "duracion_inicial_segundos": round(
                inicial,
                2
            ),

            "duracion_tras_ajustes_segundos": round(
                estimado,
                2
            ),

            "objetivo_segundos": [
                MIN_SEGUNDOS,
                MAX_SEGUNDOS
            ],

            "ajustes": cambios,

            "resultado": (
                "valido"
                if (
                    MIN_SEGUNDOS
                    <= estimado
                    <= MAX_SEGUNDOS
                )
                else "fuera_de_rango"
            ),
        }

        guardar_json(
            DIAGNOSTICO,
            diagnostico
        )

        # ==================================
        # CANCELAR SI NO SE CONSIGUE
        # ==================================

        if not (
            MIN_SEGUNDOS
            <= estimado
            <= MAX_SEGUNDOS
        ):

            raise RuntimeError(
                "No se consiguio una narracion "
                "de 10-15 minutos. "
                f"Inicial: {inicial / 60:.2f} min; "
                f"final: {estimado / 60:.2f} min. "
                "No se montara ni subira ningun video. "
                "Consulta diagnostico_duracion.json."
            )

        # ==================================
        # MONTAR AUDIO COMPLETO
        # ==================================

        audio = (
            carpeta
            / "narracion_completa.wav"
        )

        (
            timeline,
            duracion
        ) = montar_wav(
            piezas,
            secciones,
            audio
        )

        # ==================================
        # GUARDAR RESULTADOS
        # ==================================

        guardar_resultados(
            secciones,
            piezas,
            audio,
            timeline,
            duracion,
            inicial,
            cambios
        )

        print(
            "NARRACION LISTA: "
            f"{duracion / 60:.2f} minutos. "
            f"Ajustes automaticos: "
            f"{len(cambios)}. "
            "Sin publicaciones.",
            flush=True
        )


if __name__ == "__main__":
    main()
