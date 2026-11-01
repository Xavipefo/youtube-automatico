"""Alerta Binaria - AB-4: gancho visual y subtitulos mas naturales.

Se ejecuta DESPUES de insertar_visuales_alerta.py y ANTES de publicar.
No toca Dato Nebular, la narracion, el minijuego ni la privacidad.
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
import wave

from array import array
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


RAIZ = Path(__file__).resolve().parent

VIDEO = RAIZ / "videos/short.mp4"
GUION = RAIZ / "guiones/guion.txt"
TEMA = RAIZ / "guiones/tema_actual.txt"
AUDIO = RAIZ / "audio/narracion.wav"

INFORME = RAIZ / "videos/informe_presentacion_alerta.json"

ANCHO = 540
ALTO = 960


PALABRAS_ENLACE = {
    "el", "la", "los", "las",
    "un", "una", "unos", "unas",
    "de", "del", "al", "a",
    "por", "para", "con", "sin",
    "en", "que", "se", "su",
    "sus", "y", "o", "como",
    "cuando", "entre", "sobre"
}


# =====================================================
# EJECUTAR COMANDOS
# =====================================================

def ejecutar(comando, cwd=None, timeout=180):

    resultado = subprocess.run(
        comando,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False
    )

    if resultado.returncode:

        raise RuntimeError(
            resultado.stderr[-900:]
            or str(comando)
        )

    return resultado.stdout


# =====================================================
# VERIFICAR VIDEO
# =====================================================

def inspeccionar_video(ruta):

    datos = json.loads(
        ejecutar(
            [
                "ffprobe",
                "-v",
                "error",

                "-show_entries",
                "format=duration:stream=codec_type,codec_name,width,height",

                "-of",
                "json",

                str(ruta)
            ],
            timeout=30
        )
    )

    pistas = datos.get(
        "streams",
        []
    )

    video = next(
        (
            p for p in pistas
            if p.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            p for p in pistas
            if p.get("codec_type") == "audio"
        ),
        None
    )

    if not video or not audio:

        raise RuntimeError(
            "El MP4 carece de vídeo o audio"
        )

    if (
        video.get("width"),
        video.get("height")
    ) != (ANCHO, ALTO):

        raise RuntimeError(
            "Resolución incorrecta: se esperan 540 x 960"
        )

    duracion = float(
        datos["format"]["duration"]
    )

    if not 8 <= duracion <= 180:

        raise RuntimeError(
            "Duración fuera del margen de Shorts"
        )

    return duracion


# =====================================================
# TIPOGRAFIA
# =====================================================

def fuente(tamano):

    for ruta in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
    ):

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# =====================================================
# NORMALIZAR TEXTO
# =====================================================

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
        r"[^a-z0-9]+",
        " ",
        texto
    ).strip()


# =====================================================
# IDENTIFICAR CATEGORIA
# =====================================================

def categoria(texto):

    t = " " + normalizar(texto) + " "

    opciones = (

        (
            "MENSAJES FRAUDULENTOS",
            (
                "sms",
                "smishing",
                "mensaje falso",
                "paqueteria"
            )
        ),

        (
            "CORREO SOSPECHOSO",
            (
                "phishing",
                "correo",
                "email",
                "remitente"
            )
        ),

        (
            "PROTEGE TU ACCESO",
            (
                "contrasena",
                "codigo",
                "2fa",
                "autenticacion"
            )
        ),

        (
            "VERIFICA LA IDENTIDAD",
            (
                "estafa",
                "banco",
                "vishing",
                "suplantacion"
            )
        ),

        (
            "REDES Y PRIVACIDAD",
            (
                "wifi",
                "router",
                "vpn",
                "privacidad"
            )
        ),

        (
            "AMENAZAS DIGITALES",
            (
                "malware",
                "ransomware",
                "virus",
                "troyano"
            )
        ),

        (
            "CUIDA TUS DATOS",
            (
                "copia de seguridad",
                "backup",
                "permisos"
            )
        )

    )

    for etiqueta, terminos in opciones:

        if any(
            " " + termino + " " in t
            for termino in terminos
        ):

            return etiqueta

    return "SEGURIDAD DIGITAL"


# =====================================================
# EXTRAER PRIMERA FRASE
# =====================================================

def primera_frase(texto):

    frase = re.split(
        r"(?<=[.!?])\s+",
        texto.strip(),
        maxsplit=1
    )[0]

    palabras = frase.split()

    if len(palabras) > 13:

        frase = (
            " ".join(palabras[:13])
            .rstrip(".,;:")
            + "…"
        )

    return frase


# =====================================================
# AJUSTAR TEXTO AL ESPACIO
# =====================================================

def envolver(
    dibujo,
    texto,
    letra,
    max_ancho,
    max_lineas=3
):

    lineas = []
    actual = ""

    for palabra in texto.split():

        nuevo = (
            actual + " " + palabra
        ).strip()

        if (
            actual
            and dibujo.textbbox(
                (0, 0),
                nuevo,
                font=letra
            )[2] > max_ancho
        ):

            lineas.append(actual)
            actual = palabra

        else:

            actual = nuevo

    if actual:
        lineas.append(actual)

    if len(lineas) > max_lineas:

        lineas = lineas[:max_lineas]

        ultima = lineas[-1]

        while (
            ultima
            and dibujo.textbbox(
                (0, 0),
                ultima + "…",
                font=letra
            )[2] > max_ancho
        ):

            ultima = (
                ultima.rsplit(" ", 1)[0]
                if " " in ultima
                else ultima[:-1]
            )

        lineas[-1] = (
            ultima.rstrip() + "…"
        )

    return lineas


# =====================================================
# CREAR GANCHO VISUAL
# =====================================================

def crear_gancho(guion, tema, destino):

    frase = primera_frase(
        guion
    )

    etiqueta = categoria(
        frase + " " + tema
    )

    imagen = Image.new(
        "RGBA",
        (480, 154),
        (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(
        imagen
    )

    # Fondo del panel

    d.rounded_rectangle(
        (2, 2, 477, 151),

        radius=21,

        fill=(5, 23, 41, 250),

        outline=(86, 227, 237, 255),

        width=3
    )

    # Etiqueta de ciberseguridad

    d.rounded_rectangle(
        (14, 12, 466, 39),

        radius=9,

        fill=(21, 79, 94, 255)
    )

    d.text(
        (240, 25),

        etiqueta,

        font=fuente(14),

        anchor="mm",

        fill=(237, 255, 255, 255)
    )

    # Frase inicial

    for tamano in (
        22,
        20,
        18,
        16
    ):

        letra = fuente(
            tamano
        )

        lineas = envolver(
            d,
            frase,
            letra,
            440,
            3
        )

        if len(lineas) <= 3:
            break

    alto_linea = tamano + 7

    y_inicio = (
        91
        - (len(lineas) - 1)
        * alto_linea / 2
    )

    for i, linea in enumerate(
        lineas
    ):

        d.text(
            (
                240,
                int(
                    y_inicio
                    + i * alto_linea
                )
            ),

            linea,

            font=letra,

            anchor="mm",

            fill=(255, 255, 255, 255)
        )

    # Separador decorativo

    d.rounded_rectangle(
        (32, 139, 448, 143),

        radius=2,

        fill=(62, 130, 144, 255)
    )

    imagen.save(
        destino
    )

    return {
        "texto": frase,
        "categoria": etiqueta
    }


# =====================================================
# DETECTAR PAUSAS EN LA NARRACION
# =====================================================

def detectar_pausas(ruta):

    try:

        with wave.open(
            str(ruta),
            "rb"
        ) as wav:

            if (
                wav.getsampwidth() != 2
                or wav.getcomptype() != "NONE"
            ):

                return []

            hz = wav.getframerate()
            canales = wav.getnchannels()

            ventana = max(
                1,
                round(hz * 0.02)
            )

            niveles = []

            while True:

                bloque = wav.readframes(
                    ventana
                )

                if not bloque:
                    break

                muestras = array("h")

                muestras.frombytes(
                    bloque
                )

                if sys.byteorder != "little":
                    muestras.byteswap()

                niveles.append(
                    sum(
                        abs(v)
                        for v in muestras
                    )
                    / max(1, len(muestras))
                )

        if (
            not niveles
            or canales not in (1, 2)
        ):

            return []

        referencia = sorted(
            niveles
        )[
            int(
                (len(niveles) - 1)
                * 0.85
            )
        ]

        umbral = max(
            55.0,
            referencia * 0.065
        )

        pausas = []
        inicio = None

        for i, energia in enumerate(
            niveles + [float("inf")]
        ):

            if energia < umbral:

                if inicio is None:
                    inicio = i

            elif inicio is not None:

                if i - inicio >= 7:

                    centro = (
                        i + inicio
                    ) * 0.01

                    if (
                        0.2 < centro
                        < len(niveles) * 0.02 - 0.2
                    ):

                        pausas.append(
                            round(centro, 3)
                        )

                inicio = None

        return pausas

    except (
        OSError,
        ValueError,
        wave.Error,
        EOFError
    ):

        return []


# =====================================================
# CALCULAR DURACION DE PALABRAS
# =====================================================

def peso(palabras):

    total = 0.0

    for palabra in palabras:

        letras = re.sub(
            r"[^a-záéíóúüñ0-9]",
            "",
            palabra.lower()
        )

        total += (
            1.0
            + min(12, len(letras))
            * 0.1
        )

    if (
        palabras
        and palabras[-1].endswith(
            (".", "?", "!", ";", ":")
        )
    ):

        total += 0.65

    return total


# =====================================================
# AGRUPAR PALABRAS NATURALMENTE
# =====================================================

def agrupar(oracion):

    n = len(oracion)

    coste = [
        float("inf")
    ] * (n + 1)

    cortes = [
        []
        for _ in range(n + 1)
    ]

    coste[n] = 0

    for i in range(
        n - 1,
        -1,
        -1
    ):

        for j in range(
            i + 1,
            min(n, i + 5) + 1
        ):

            palabras = oracion[i:j]

            longitud = len(
                " ".join(palabras)
            )

            if (
                longitud > 38
                and j > i + 1
            ):
                continue

            penalizacion = (
                len(palabras) - 3.5
            ) ** 2

            if (
                len(palabras) == 1
                and n > 1
            ):

                penalizacion += 9

            if j < n:

                ultima = normalizar(
                    palabras[-1]
                )

                if ultima in PALABRAS_ENLACE:
                    penalizacion += 9

            if longitud > 38:
                penalizacion += 12

            nuevo_coste = (
                penalizacion
                + coste[j]
            )

            if nuevo_coste < coste[i]:

                coste[i] = nuevo_coste

                cortes[i] = (
                    [palabras]
                    + cortes[j]
                )

    return (
        cortes[0]
        or [oracion]
    )


# =====================================================
# GENERAR SUBTITULOS
# =====================================================

def subtitulos(
    guion,
    duracion,
    pausas
):

    frases = [
        f.split()

        for f in re.split(
            r"(?<=[.!?;:])\s+",
            guion.strip()
        )

        if f.strip()
    ]

    if not frases:

        raise RuntimeError(
            "Guion vacío"
        )

    grupos = []

    for frase in frases:

        grupos.extend(
            agrupar(frase)
        )

    pesos = [
        peso(grupo)
        for grupo in grupos
    ]

    total = sum(
        pesos
    )

    tiempos = [0.0]
    acumulado = 0.0

    for i, p in enumerate(
        pesos[:-1]
    ):

        acumulado += p

        estimado = (
            duracion
            * acumulado
            / total
        )

        final_frase = grupos[i][-1].endswith(
            (".", "?", "!", ";", ":")
        )

        si_coma = grupos[i][-1].endswith(
            ","
        )

        margen = (
            0.65
            if final_frase
            else (
                0.28
                if si_coma
                else 0
            )
        )

        if margen:

            posibles = [
                x
                for x in pausas

                if (
                    abs(x - estimado) <= margen
                    and x > tiempos[-1] + 0.14
                )
            ]

            if posibles:

                estimado = min(
                    posibles,
                    key=lambda x: abs(
                        x - estimado
                    )
                )

        minimo = (
            tiempos[-1]
            + 0.12
        )

        maximo = (
            duracion
            - (len(grupos) - i - 1)
            * 0.12
        )

        if minimo > maximo:

            raise RuntimeError(
                "Audio demasiado corto "
                "para los subtítulos"
            )

        tiempos.append(
            max(
                minimo,
                min(
                    maximo,
                    estimado
                )
            )
        )

    tiempos.append(
        duracion
    )

    return [
        (
            tiempos[i],
            tiempos[i + 1],
            " ".join(g)
        )

        for i, g in enumerate(
            grupos
        )
    ]


# =====================================================
# FORMATO DE TIEMPO ASS
# =====================================================

def marca_ass(t):

    centesimas = max(
        0,
        int(round(t * 100))
    )

    horas, resto = divmod(
        centesimas,
        360000
    )

    minutos, resto = divmod(
        resto,
        6000
    )

    segundos, cc = divmod(
        resto,
        100
    )

    return (
        f"{horas}:"
        f"{minutos:02d}:"
        f"{segundos:02d}."
        f"{cc:02d}"
    )


# =====================================================
# PROTEGER TEXTO PARA SUBTITULOS
# =====================================================

def texto_ass(texto):

    limpio = (
        texto
        .replace("\\", "\\\\")
        .replace("{", "(")
        .replace("}", ")")
    )

    palabras = limpio.split()

    if (
        len(limpio) > 26
        and len(palabras) >= 4
    ):

        mitad = (
            len(palabras) // 2
        )

        limpio = (
            " ".join(
                palabras[:mitad]
            )
            + r"\N"
            + " ".join(
                palabras[mitad:]
            )
        )

    return limpio


# =====================================================
# CREAR ARCHIVO DE SUBTITULOS
# =====================================================

def escribir_ass(
    ruta,
    bloques
):

    cabecera = """[Script Info]
Title: Alerta Binaria - AB4
ScriptType: v4.00+
PlayResX: 540
PlayResY: 960
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Principal,DejaVu Sans,27,&H00FFFFFF,&H0000FFFF,&H000A0A1A,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,5,25,25,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    lineas = [
        cabecera
    ]

    for inicio, fin, texto in bloques:

        if fin <= inicio:
            continue

        lineas.append(
            f"Dialogue: 0,"
            f"{marca_ass(inicio)},"
            f"{marca_ass(fin)},"
            f"Principal,,0,0,0,,"

            + r"{\an5\pos(270,370)\fad(75,75)}"

            + texto_ass(texto)

            + "\n"
        )

    ruta.write_text(
        "".join(lineas),
        encoding="utf-8-sig"
    )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        required=True,
        choices=["alerta_binaria"]
    )

    args = parser.parse_args()

    # Proteger otros canales

    if os.environ.get(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise RuntimeError(
            "Protección: canal distinto "
            "de Alerta Binaria"
        )

    # Comprobar archivos

    for ruta in (
        VIDEO,
        GUION,
        TEMA,
        AUDIO
    ):

        if not ruta.is_file():

            raise FileNotFoundError(
                f"Falta {ruta.relative_to(RAIZ)}"
            )

    guion = GUION.read_text(
        encoding="utf-8"
    ).strip()

    tema = TEMA.read_text(
        encoding="utf-8"
    ).strip()

    if not guion or not tema:

        raise ValueError(
            "Guion o tema vacío"
        )

    # Comprobar el MP4

    duracion = inspeccionar_video(
        VIDEO
    )

    # Detectar pausas

    pausas = detectar_pausas(
        AUDIO
    )

    # Generar bloques

    bloques = subtitulos(
        guion,
        duracion,
        pausas
    )

    # Calcular duración del gancho

    segundos_gancho = min(
        2.5,
        max(
            1.5,
            duracion * 0.12
        )
    )

    # ======================================
    # PREPARAR ARCHIVOS TEMPORALES
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="alerta_ab4_",
        dir=VIDEO.parent
    ) as temp:

        trabajo = Path(
            temp
        )

        png = (
            trabajo / "gancho.png"
        )

        ass = (
            trabajo / "subtitulos.ass"
        )

        resultado = (
            trabajo / "short_ab4.mp4"
        )

        # Crear apertura visual

        meta = crear_gancho(
            guion,
            tema,
            png
        )

        # Crear subtítulos

        escribir_ass(
            ass,
            bloques
        )

        inicio_fundido = max(
            0.25,
            segundos_gancho - 0.35
        )

        # ======================================
        # FILTROS VISUALES
        # ======================================

        filtros = (
            "[0:v]"
            "drawbox=x=0:y=244:w=iw:h=229:"
            "color=0x091D31:t=fill,"
            "subtitles=subtitulos.ass"
            "[montaje];"

            "[1:v]format=rgba,"

            f"fade=t=out:"
            f"st={inicio_fundido:.3f}:"
            f"d=0.35:alpha=1"
            "[gancho];"

            "[montaje][gancho]"

            f"overlay=x=30:y=70:"
            f"enable='between(t,0,{segundos_gancho:.3f})':"
            "eof_action=pass"
            "[v]"
        )

        # ======================================
        # GENERAR VIDEO FINAL
        # ======================================

        ejecutar(
            [
                "ffmpeg",
                "-nostdin",
                "-y",
                "-loglevel",
                "error",

                "-i",
                str(VIDEO),

                "-loop",
                "1",

                "-framerate",
                "24",

                "-i",
                "gancho.png",

                "-filter_complex",
                filtros,

                "-map",
                "[v]",

                "-map",
                "0:a:0",

                "-c:v",
                "libx264",

                "-preset",
                "veryfast",

                "-crf",
                "23",

                "-pix_fmt",
                "yuv420p",

                "-c:a",
                "copy",

                "-t",
                f"{duracion:.3f}",

                "-movflags",
                "+faststart",

                str(resultado)
            ],

            cwd=trabajo,

            timeout=420
        )

        # ======================================
        # COMPROBAR RESULTADO
        # ======================================

        nueva_duracion = inspeccionar_video(
            resultado
        )

        if abs(
            nueva_duracion - duracion
        ) > 0.35:

            raise RuntimeError(
                "El vídeo cambió de duración"
            )

        if resultado.stat().st_size < 30_000:

            raise RuntimeError(
                "El archivo resultante "
                "parece incompleto"
            )

        # Sustituir únicamente tras validar

        os.replace(
            resultado,
            VIDEO
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    INFORME.write_text(
        json.dumps(
            {
                "canal": "alerta_binaria",

                "fase": "AB-4",

                "fecha_utc": datetime.now(
                    timezone.utc
                ).isoformat(),

                "video": "videos/short.mp4",

                "duracion_s": round(
                    duracion,
                    3
                ),

                "gancho": {
                    **meta,

                    "duracion_s": round(
                        segundos_gancho,
                        3
                    )
                },

                "subtitulos": {
                    "bloques": len(
                        bloques
                    ),

                    "pausas_detectadas": len(
                        pausas
                    ),

                    "metodo": (
                        "estimacion_por_palabras_y_pausas"
                    ),

                    "sincronizacion_exacta": False
                },

                "zona_minijuego": (
                    "y=480..960 "
                    "(sin modificaciones)"
                ),

                "privacidad_modificada": False
            },

            ensure_ascii=False,
            indent=2
        ) + "\n",

        encoding="utf-8"
    )

    print(
        f"AB-4: {len(bloques)} subtítulos, "
        f"{len(pausas)} pausas; "
        f"gancho {segundos_gancho:.2f}s. "
        "MP4 listo; privacidad sin cambios.",

        flush=True
    )


if __name__ == "__main__":
    main()
