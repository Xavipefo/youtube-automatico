"""ALERTA BINARIA — AB-17: subtítulos legibles y gancho mejorado.

Ejecutar DESPUÉS de insertar_visuales_alerta.py.
Compatible con comprobar_calidad_alerta.py (AB-8).
No modifica audio, minijuego ni privacidad de YouTube.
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


# =====================================================
# CONFIGURACIÓN
# =====================================================

RAIZ = Path(__file__).resolve().parent

VIDEO = RAIZ / "videos/short.mp4"
GUION = RAIZ / "guiones/guion.txt"
TEMA = RAIZ / "guiones/tema_actual.txt"
AUDIO = RAIZ / "audio/narracion.wav"

INFORME = (
    RAIZ / "videos/informe_presentacion_alerta.json"
)

ANCHO = 540
ALTO = 960

ZONA_MINIJUEGO = 480


# =====================================================
# PALABRAS DE ENLACE
# =====================================================

ENLACES = {
    "de", "del", "a", "al",
    "la", "el", "las", "los",
    "y", "o", "en", "con",
    "sin", "un", "una", "unos",
    "unas", "por", "para",
    "que", "su", "sus",
    "tu", "tus"
}


# =====================================================
# PALABRAS QUE SE RESALTARÁN
# =====================================================

ALERTAS = {
    "falso",
    "falsa",
    "falsos",
    "fraude",
    "estafa",
    "phishing",
    "smishing",
    "riesgo",
    "nunca",
    "evita",
    "sospechoso",
    "sospechosa"
}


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
# FUENTES
# =====================================================

def fuente(tamano):

    rutas = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    )

    for ruta in rutas:

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# =====================================================
# EJECUTAR COMANDOS
# =====================================================

def ejecutar(
    comando,
    *,
    cwd=None,
    timeout=240
):

    proceso = subprocess.run(
        comando,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False
    )

    if proceso.returncode:

        raise RuntimeError(
            (
                proceso.stderr
                or "Error en FFmpeg"
            )[-1200:]
        )

    return proceso.stdout


# =====================================================
# COMPROBAR VÍDEO
# =====================================================

def inspeccionar_video(ruta):

    datos = json.loads(
        ejecutar(
            [
                "ffprobe",
                "-v",
                "error",

                "-show_entries",
                (
                    "format=duration:"
                    "stream=codec_type,codec_name,width,height"
                ),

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

    if (
        not video
        or not audio
        or (
            video.get("width"),
            video.get("height")
        ) != (ANCHO, ALTO)
    ):

        raise RuntimeError(
            "Se necesita un MP4 de "
            "540x960 con audio"
        )

    duracion = float(
        datos["format"]["duration"]
    )

    if not 8 <= duracion <= 180:

        raise RuntimeError(
            "Duración fuera del margen admitido"
        )

    return duracion


# =====================================================
# DURACIÓN DE AUDIO
# =====================================================

def duracion_audio(ruta):

    with wave.open(
        str(ruta),
        "rb"
    ) as wav:

        return (
            wav.getnframes()
            / wav.getframerate()
        )


# =====================================================
# DETECTAR PAUSAS
# =====================================================

def detectar_pausas(ruta):

    """
    Detecta silencios de al menos 140 ms.

    No realiza alineación fonética exacta.
    """

    try:

        with wave.open(
            str(ruta),
            "rb"
        ) as wav:

            if (
                wav.getsampwidth() != 2
                or wav.getcomptype() != "NONE"
                or wav.getnchannels() not in (1, 2)
            ):

                return []

            hz = wav.getframerate()

            ventana = max(
                1,
                round(hz * 0.02)
            )

            energias = []

            while True:

                bruto = wav.readframes(
                    ventana
                )

                if not bruto:
                    break

                valores = array("h")

                valores.frombytes(
                    bruto
                )

                if sys.byteorder != "little":
                    valores.byteswap()

                energias.append(
                    sum(
                        abs(v)
                        for v in valores
                    ) / max(
                        1,
                        len(valores)
                    )
                )

        if not energias:
            return []

        referencia = sorted(
            energias
        )[
            int(
                (len(energias) - 1)
                * 0.85
            )
        ]

        umbral = max(
            55.0,
            referencia * 0.065
        )

        inicio = None
        pausas = []

        for i, nivel in enumerate(
            energias + [float("inf")]
        ):

            if (
                nivel < umbral
                and inicio is None
            ):

                inicio = i

            elif (
                nivel >= umbral
                and inicio is not None
            ):

                if i - inicio >= 7:

                    instante = (
                        i + inicio
                    ) * 0.01

                    if (
                        0.25 < instante
                        < len(energias) * 0.02 - 0.25
                    ):

                        pausas.append(
                            round(
                                instante,
                                3
                            )
                        )

                inicio = None

        return pausas

    except (
        OSError,
        ValueError,
        EOFError,
        wave.Error
    ):

        return []


# =====================================================
# DIVIDIR ORACIONES
# =====================================================

def separar_oraciones(texto):

    limpio = " ".join(
        texto.split()
    )

    return [
        s.strip().split()

        for s in re.split(
            r"(?<=[.!?;:])\s+",
            limpio
        )

        if s.strip()
    ]


# =====================================================
# AGRUPAR PALABRAS
# =====================================================

def agrupar_palabras(frase):

    grupos = []
    actual = []

    for palabra in frase:

        propuesta = (
            actual + [palabra]
        )

        if actual and (
            len(propuesta) > 5
            or len(
                " ".join(propuesta)
            ) > 34
        ):

            grupos.append(
                actual
            )

            actual = [
                palabra
            ]

        else:

            actual = propuesta

    if actual:
        grupos.append(actual)

    # Evitar palabras solas al final.

    if (
        len(grupos) > 1
        and len(grupos[-1]) == 1
    ):

        if len(
            " ".join(
                grupos[-2] + grupos[-1]
            )
        ) <= 42:

            grupos[-2].extend(
                grupos.pop()
            )

    # Evitar cortes tras artículos
    # y conectores cuando sea posible.

    for i in range(
        len(grupos) - 1
    ):

        if (
            len(grupos[i]) > 1
            and normalizar(
                grupos[i][-1]
            ) in ENLACES
        ):

            if len(
                grupos[i + 1]
            ) < 5:

                grupos[i + 1].insert(
                    0,
                    grupos[i].pop()
                )

    return [
        g for g in grupos
        if g
    ]


# =====================================================
# DURACIÓN RELATIVA DE CADA GRUPO
# =====================================================

def peso_grupo(palabras):

    total = sum(
        1.0 + 0.10 * min(
            12,
            len(
                normalizar(p)
            )
        )

        for p in palabras
    )

    if (
        palabras
        and palabras[-1].endswith(
            (".", "?", "!", ";", ":")
        )
    ):

        total += 0.65

    return max(
        0.4,
        total
    )


# =====================================================
# CONSTRUIR SUBTÍTULOS
# =====================================================

def construir_subtitulos(
    guion,
    duracion,
    pausas
):

    grupos = []

    for frase in separar_oraciones(
        guion
    ):

        grupos.extend(
            agrupar_palabras(frase)
        )

    if not grupos:

        raise ValueError(
            "No hay palabras para los subtítulos"
        )

    pesos = [
        peso_grupo(g)
        for g in grupos
    ]

    total = sum(
        pesos
    )

    tiempos = [
        0.0
    ]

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

        ultimo = grupos[i][-1]

        if ultimo.endswith(
            (".", "?", "!", ";", ":")
        ):

            margen = 0.65

        elif ultimo.endswith(
            ","
        ):

            margen = 0.3

        else:

            margen = 0.0

        if margen:

            candidatos = [
                s for s in pausas

                if (
                    abs(
                        s - estimado
                    ) <= margen

                    and s > tiempos[-1] + 0.12
                )
            ]

            if candidatos:

                estimado = min(
                    candidatos,
                    key=lambda s: abs(
                        s - estimado
                    )
                )

        minimo = (
            tiempos[-1]
            + 0.11
        )

        maximo = (
            duracion
            - (
                len(grupos)
                - i
                - 1
            ) * 0.11
        )

        if minimo >= maximo:

            raise RuntimeError(
                "Narración demasiado corta "
                "para los bloques de subtítulos"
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

def marca_ass(segundos):

    centesimas = max(
        0,
        int(
            round(
                segundos * 100
            )
        )
    )

    horas, resto = divmod(
        centesimas,
        360000
    )

    minutos, resto = divmod(
        resto,
        6000
    )

    seg, cent = divmod(
        resto,
        100
    )

    return (
        f"{horas}:"
        f"{minutos:02d}:"
        f"{seg:02d}."
        f"{cent:02d}"
    )


# =====================================================
# PREPARAR TEXTO ASS
# =====================================================

def texto_ass(texto):

    texto = (
        texto
        .replace("\\", "\\\\")
        .replace("{", "(")
        .replace("}", ")")
    )

    palabras = texto.split()

    if len(palabras) < 4:
        return texto

    opciones = [
        (
            abs(
                len(
                    " ".join(
                        palabras[:i]
                    )
                )
                -
                len(
                    " ".join(
                        palabras[i:]
                    )
                )
            ),
            i
        )

        for i in range(
            1,
            len(palabras)
        )
    ]

    _, corte = min(
        opciones
    )

    if len(texto) > 24:

        return (
            " ".join(
                palabras[:corte]
            )
            + r"\N"
            + " ".join(
                palabras[corte:]
            )
        )

    return texto


# =====================================================
# GENERAR ARCHIVO ASS
# =====================================================

def escribir_ass(
    ruta,
    bloques
):

    cabecera = """[Script Info]
Title: Alerta Binaria AB-17
ScriptType: v4.00+
PlayResX: 540
PlayResY: 960
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Normal,DejaVu Sans,27,&H00FFFFFF,&H00FFFFFF,&H00081621,&H85081826,-1,0,0,0,100,100,0,0,3,6,0,5,30,30,0,1
Style: Alerta,DejaVu Sans,27,&H00B8DBFF,&H00FFFFFF,&H00081621,&H85081826,-1,0,0,0,100,100,0,0,3,6,0,5,30,30,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    partes = [
        cabecera
    ]

    for ini, fin, texto in bloques:

        if fin <= ini:
            continue

        palabras = set(
            normalizar(texto).split()
        )

        if ALERTAS.intersection(
            palabras
        ):

            estilo = "Alerta"

        else:

            estilo = "Normal"

        partes.append(
            f"Dialogue: 0,"
            f"{marca_ass(ini)},"
            f"{marca_ass(fin)},"
            f"{estilo},,0,0,0,,"

            + r"{\an5\pos(270,363)\fad(45,45)}"

            + texto_ass(texto)

            + "\n"
        )

    ruta.write_text(
        "".join(partes),
        encoding="utf-8-sig"
    )


# =====================================================
# IDENTIFICAR CATEGORÍA DEL GANCHO
# =====================================================

def categoria(texto):

    t = normalizar(
        texto
    )

    if any(
        x in t
        for x in (
            "proveedor falso",
            "proveedores falsos",
            "suplantacion",
            "estafa",
            "fraude"
        )
    ):

        return "POSIBLE SUPLANTACIÓN"

    if any(
        x in t
        for x in (
            "sms",
            "smishing",
            "mensaje urgente",
            "mensaje falso"
        )
    ):

        return "MENSAJE SOSPECHOSO"

    if any(
        x in t
        for x in (
            "phishing",
            "correo falso",
            "email"
        )
    ):

        return "CORREO SOSPECHOSO"

    if any(
        x in t
        for x in (
            "codigo de verificacion",
            "doble factor",
            "2fa",
            "contrasena"
        )
    ):

        return "PROTEGE TUS ACCESOS"

    if any(
        x in t
        for x in (
            "wifi",
            "router",
            "vpn"
        )
    ):

        return "REDES Y PRIVACIDAD"

    if any(
        x in t
        for x in (
            "malware",
            "virus",
            "ransomware"
        )
    ):

        return "AMENAZAS DIGITALES"

    return "SEGURIDAD DIGITAL"


# =====================================================
# PRIMERA FRASE
# =====================================================

def primera_frase(guion):

    frase = re.split(
        r"(?<=[.!?])\s+",
        " ".join(
            guion.split()
        ),
        maxsplit=1
    )[0]

    if len(
        frase.split()
    ) > 15:

        frase = (
            " ".join(
                frase.split()[:15]
            )
            .rstrip(".,;:")
            + "…"
        )

    return frase


# =====================================================
# AJUSTAR TEXTO EN EL GANCHO
# =====================================================

def envolver(
    draw,
    texto,
    f,
    ancho,
    maximo=3
):

    lineas = []
    actual = ""

    for palabra in texto.split():

        nuevo = (
            actual
            + " "
            + palabra
        ).strip()

        if (
            actual
            and draw.textbbox(
                (0, 0),
                nuevo,
                font=f
            )[2] > ancho
        ):

            lineas.append(
                actual
            )

            actual = palabra

        else:

            actual = nuevo

    if actual:

        lineas.append(
            actual
        )

    if len(
        lineas
    ) > maximo:

        lineas = lineas[:maximo]

        while (
            lineas[-1]
            and draw.textbbox(
                (0, 0),
                lineas[-1] + "…",
                font=f
            )[2] > ancho
        ):

            lineas[-1] = (
                lineas[-1][:-1]
            )

        lineas[-1] = (
            lineas[-1]
            .rstrip(" .,;")
            + "…"
        )

    return lineas


# =====================================================
# CREAR GANCHO VISUAL
# =====================================================

def crear_gancho(
    guion,
    tema,
    destino
):

    texto = primera_frase(
        guion
    )

    etiqueta = categoria(
        tema
        + " "
        + guion[:100]
    )

    imagen = Image.new(
        "RGBA",
        (480, 154),
        (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(
        imagen
    )

    d.rounded_rectangle(
        (3, 3, 476, 150),
        radius=19,
        fill=(6, 25, 43, 249),
        outline=(73, 233, 224, 255),
        width=3
    )

    d.rounded_rectangle(
        (17, 12, 462, 39),
        radius=8,
        fill=(21, 71, 87, 255)
    )

    d.text(
        (240, 25),
        etiqueta,
        font=fuente(14),
        fill="white",
        anchor="mm"
    )

    for tam in (
        21,
        20,
        19,
        18,
        17,
        16
    ):

        lineas = envolver(
            d,
            texto,
            fuente(tam),
            422,
            3
        )

        if len(lineas) <= 3:
            break

    salto = tam + 7

    comienzo = (
        92
        - (
            len(lineas) - 1
        ) * salto / 2
    )

    for i, linea in enumerate(
        lineas
    ):

        d.text(
            (
                240,
                round(
                    comienzo
                    + i * salto
                )
            ),
            linea,
            font=fuente(tam),
            anchor="mm",
            fill="white"
        )

    d.rounded_rectangle(
        (34, 136, 446, 141),
        radius=2,
        fill=(76, 182, 188, 255)
    )

    imagen.save(
        destino
    )

    return {
        "texto": texto,
        "categoria": etiqueta
    }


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

    # ======================================
    # PROTEGER DATO NEBULAR
    # ======================================

    if os.getenv(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise RuntimeError(
            "Este archivo solo se ejecuta "
            "para Alerta Binaria"
        )

    # ======================================
    # ARCHIVOS OBLIGATORIOS
    # ======================================

    for ruta in (
        VIDEO,
        GUION,
        TEMA,
        AUDIO
    ):

        if not ruta.is_file():

            raise FileNotFoundError(
                "Falta el archivo "
                f"{ruta.relative_to(RAIZ)}"
            )

    # ======================================
    # LEER CONTENIDO
    # ======================================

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

    # ======================================
    # VERIFICAR DURACIONES
    # ======================================

    duracion = inspeccionar_video(
        VIDEO
    )

    duracion_wav = duracion_audio(
        AUDIO
    )

    if abs(
        duracion - duracion_wav
    ) > 0.7:

        raise RuntimeError(
            "La duración del vídeo "
            "no coincide con la narración"
        )

    # ======================================
    # CONSTRUIR SUBTÍTULOS
    # ======================================

    pausas = detectar_pausas(
        AUDIO
    )

    bloques = construir_subtitulos(
        guion,
        duracion,
        pausas
    )

    segundos_gancho = min(
        2.5,
        max(
            1.5,
            duracion * 0.12
        )
    )

    # ======================================
    # ARCHIVOS TEMPORALES
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="ab17_",
        dir=VIDEO.parent
    ) as t:

        carpeta = Path(
            t
        )

        png = (
            carpeta / "gancho.png"
        )

        ass = (
            carpeta / "subtitulos.ass"
        )

        resultado = (
            carpeta / "short_ab17.mp4"
        )

        meta = crear_gancho(
            guion,
            tema,
            png
        )

        escribir_ass(
            ass,
            bloques
        )

        fin_fundido = max(
            0.25,
            segundos_gancho - 0.35
        )

        # ==================================
        # FILTROS VISUALES
        # ==================================

        filtros = (
            "[0:v]"
            "drawbox=x=0:y=246:w=iw:h=227:"
            "color=0x091D31:t=fill,"
            "subtitles=subtitulos.ass"
            "[base];"

            "[1:v]"
            "format=rgba,"

            f"fade=t=out:"
            f"st={fin_fundido:.3f}:"
            "d=0.35:alpha=1"
            "[gancho];"

            "[base][gancho]"

            f"overlay=x=30:y=70:"
            f"enable='between(t,0,{segundos_gancho:.3f})':"
            "eof_action=pass:"
            "repeatlast=0"
            "[v]"
        )

        # ==================================
        # GENERAR MP4 FINAL
        # ==================================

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

            cwd=carpeta,
            timeout=420
        )

        # ==================================
        # COMPROBAR RESULTADO
        # ==================================

        nueva_duracion = inspeccionar_video(
            resultado
        )

        if (
            abs(
                nueva_duracion
                - duracion
            ) > 0.35

            or resultado.stat().st_size < 30_000
        ):

            raise RuntimeError(
                "El vídeo final está incompleto "
                "o cambió de duración"
            )

        # ==================================
        # SUSTITUIR VÍDEO
        # ==================================

        os.replace(
            resultado,
            VIDEO
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    INFORME.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    informe = {
        "canal": "alerta_binaria",

        "fase": "AB-17",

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

            "sincronizacion_exacta": False,

            "estilos": "normal_y_advertencia"
        },

        "zona_minijuego": (
            "y=480..960 "
            "(sin modificaciones)"
        ),

        "privacidad_modificada": False
    }

    INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        f"AB-17: {len(bloques)} bloques; "
        f"{len(pausas)} pausas; "
        f"gancho {segundos_gancho:.2f}s.",
        flush=True
    )


if __name__ == "__main__":
    main()
