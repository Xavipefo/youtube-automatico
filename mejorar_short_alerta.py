"""AB-22: subtitulos mas estables y sincronizacion aproximada con pausas.

Ejecutar despues de insertar_visuales_alerta.py. Solo Alerta Binaria.
No altera el audio, la zona del minijuego ni la configuracion de subida.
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

INFORME = RAIZ / "videos/informe_presentacion_alerta.json"

ANCHO = 540
ALTO = 960
INICIO_JUEGO = 480

PALABRAS_ENLACE = {
    "a", "al", "de", "del",
    "el", "la", "los", "las",
    "un", "una", "unos", "unas",
    "en", "con", "sin", "por",
    "para", "que", "su", "sus",
    "tu", "tus", "y", "o"
}

PALABRAS_ALERTA = {
    "falso", "falsa", "falsos", "falsas",
    "fraude", "estafa", "phishing",
    "smishing", "riesgo", "nunca",
    "evita", "sospechoso", "sospechosa",
    "suplantacion", "verificacion",
    "codigo", "codigos"
}


# =====================================================
# NORMALIZAR TEXTO
# =====================================================

def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


# =====================================================
# FUENTES
# =====================================================

def fuente(tamano):
    for ruta in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ):
        if Path(ruta).is_file():
            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# =====================================================
# EJECUTAR COMANDOS
# =====================================================

def ejecutar(comando, cwd=None, timeout=420):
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
            (
                resultado.stderr
                or "Error al ejecutar FFmpeg"
            )[-1600:]
        )

    return resultado.stdout


# =====================================================
# INSPECCIONAR VÍDEO
# =====================================================

def inspeccionar_video(ruta):
    info = json.loads(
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

    pistas = info.get(
        "streams",
        []
    )

    v = next(
        (
            p for p in pistas
            if p.get("codec_type") == "video"
        ),
        None
    )

    a = next(
        (
            p for p in pistas
            if p.get("codec_type") == "audio"
        ),
        None
    )

    if (
        not v
        or not a
        or (
            v.get("width"),
            v.get("height")
        ) != (ANCHO, ALTO)
    ):
        raise ValueError(
            "Se requiere video vertical "
            "540x960 con audio"
        )

    duracion = float(
        info.get(
            "format",
            {}
        ).get(
            "duration",
            0
        )
    )

    if not 8 <= duracion <= 180:
        raise ValueError(
            "Duracion de Short no admitida"
        )

    return duracion


# =====================================================
# DETECTAR PAUSAS DEL AUDIO
# =====================================================

def leer_audio(ruta):
    """
    Devuelve la duración y las posiciones
    aproximadas de las pausas.

    No utiliza reconocimiento de voz.
    """

    with wave.open(
        str(ruta),
        "rb"
    ) as wav:

        duracion = (
            wav.getnframes()
            / wav.getframerate()
        )

        if (
            wav.getsampwidth() != 2
            or wav.getcomptype() != "NONE"
            or wav.getnchannels() not in (1, 2)
        ):
            return duracion, []

        hz = wav.getframerate()

        ventana = max(
            1,
            round(hz * 0.02)
        )

        rms = []

        while True:
            bytes_audio = wav.readframes(
                ventana
            )

            if not bytes_audio:
                break

            valores = array("h")

            valores.frombytes(
                bytes_audio
            )

            if sys.byteorder != "little":
                valores.byteswap()

            if not valores:
                continue

            energia = math.sqrt(
                sum(
                    v * v
                    for v in valores
                ) / len(valores)
            )

            rms.append(
                energia
            )

    if not rms:
        return duracion, []

    sorted_rms = sorted(
        rms
    )

    referencia = sorted_rms[
        int(
            (len(sorted_rms) - 1)
            * 0.85
        )
    ]

    piso = sorted_rms[
        int(
            (len(sorted_rms) - 1)
            * 0.15
        )
    ]

    umbral = max(
        45.0,
        piso * 1.6,
        referencia * 0.075
    )

    pausas = []
    inicio = None

    for indice, energia in enumerate(
        rms + [float("inf")]
    ):

        if (
            energia <= umbral
            and inicio is None
        ):
            inicio = indice

        elif (
            energia > umbral
            and inicio is not None
        ):

            if indice - inicio >= 7:
                instante = (
                    indice + inicio
                ) * 0.01

                if (
                    0.15 < instante
                    < duracion - 0.15
                ):
                    pausas.append(
                        round(
                            instante,
                            3
                        )
                    )

            inicio = None

    return duracion, pausas


# =====================================================
# AGRUPAR PALABRAS
# =====================================================

def agrupar_palabras(guion):
    """
    Construye bloques cortos y evita
    separar artículos de sus palabras.
    """

    oraciones = [
        s.split()

        for s in re.split(
            r"(?<=[.!?;:])\s+",
            " ".join(guion.split())
        )

        if s.strip()
    ]

    grupos = []

    for oracion in oraciones:
        actual = []

        for palabra in oracion:
            nuevo = actual + [palabra]

            if actual and (
                len(nuevo) > 6
                or len(
                    " ".join(nuevo)
                ) > 39
            ):
                grupos.append(actual)
                actual = [palabra]

            else:
                actual = nuevo

        if actual:
            grupos.append(actual)

    # Evitar que los bloques terminen
    # con artículos y preposiciones.

    for i in range(
        len(grupos) - 1
    ):

        if (
            len(grupos[i]) > 2

            and normalizar(
                grupos[i][-1]
            ).strip(
                ".,;:!? "
            ) in PALABRAS_ENLACE

            and len(
                grupos[i + 1]
            ) < 6

            and len(
                " ".join(
                    [grupos[i][-1]]
                    + grupos[i + 1]
                )
            ) <= 39
        ):
            grupos[i + 1].insert(
                0,
                grupos[i].pop()
            )

    # Unir bloques de una o dos palabras
    # cuando sea posible.

    i = 0

    while i < len(grupos):

        if (
            len(grupos[i]) <= 2
            and len(grupos) > 1
        ):
            vecinos = []

            if (
                i > 0

                and len(
                    " ".join(
                        grupos[i - 1]
                        + grupos[i]
                    )
                ) <= 43
            ):
                vecinos.append(
                    "anterior"
                )

            if (
                i + 1 < len(grupos)

                and len(
                    " ".join(
                        grupos[i]
                        + grupos[i + 1]
                    )
                ) <= 43
            ):
                vecinos.append(
                    "siguiente"
                )

            if vecinos:

                if "anterior" in vecinos:
                    grupos[i - 1].extend(
                        grupos.pop(i)
                    )

                    i = max(
                        0,
                        i - 1
                    )

                else:
                    grupos[i + 1][:0] = (
                        grupos.pop(i)
                    )

                continue

        i += 1

    return [
        g for g in grupos
        if g
    ]


# =====================================================
# CALCULAR PESO DE CADA FRASE
# =====================================================

def peso(grupo):
    total = 0.0

    for palabra in grupo:
        n = normalizar(
            palabra
        ).strip(
            ".,;:!? "
        )

        total += (
            0.9
            + min(
                len(n),
                13
            ) * 0.085
        )

    if grupo[-1].endswith(
        (".", "?", "!", ";", ":")
    ):
        total += 0.48

    elif grupo[-1].endswith(","):
        total += 0.18

    return max(
        0.5,
        total
    )


# =====================================================
# DISTRIBUIR TIEMPOS
# =====================================================

def calcular_tiempos(
    grupos,
    duracion,
    pausas
):
    """
    Distribuye los tiempos según
    las palabras y las pausas.

    Las pausas solo ajustan los límites
    cuando existe puntuación cercana.
    """

    pesos = [
        peso(g)
        for g in grupos
    ]

    suma = sum(
        pesos
    )

    limites = [
        0.0
    ]

    acumulado = 0.0

    minimo = min(
        0.75,
        duracion
        / (len(grupos) + 1)
        * 0.70
    )

    for indice, p in enumerate(
        pesos[:-1]
    ):
        acumulado += p

        ideal = (
            duracion
            * acumulado
            / suma
        )

        final = grupos[indice][-1]

        if final.endswith(
            (".", "!", "?", ";", ":")
        ):
            margen = 0.55

        elif final.endswith(","):
            margen = 0.23

        else:
            margen = 0

        if margen:
            opciones = [
                t for t in pausas

                if abs(
                    t - ideal
                ) <= margen
            ]

            if opciones:
                ideal = min(
                    opciones,
                    key=lambda t: abs(
                        t - ideal
                    )
                )

        bajo = (
            limites[-1]
            + minimo
        )

        alto = (
            duracion
            - (
                len(grupos)
                - indice
                - 1
            ) * minimo
        )

        limites.append(
            max(
                bajo,
                min(
                    ideal,
                    alto
                )
            )
        )

    limites.append(
        duracion
    )

    return [
        (
            limites[i],
            limites[i + 1],
            " ".join(g)
        )

        for i, g in enumerate(
            grupos
        )
    ]


# =====================================================
# CONSTRUIR SUBTÍTULOS
# =====================================================

def construir_subtitulos(
    guion,
    duracion,
    pausas
):
    grupos = agrupar_palabras(
        guion
    )

    if not grupos:
        raise ValueError(
            "No se encontraron palabras en el guion"
        )

    # Evitar cambios demasiado rápidos.

    for _ in range(3):
        bloques = calcular_tiempos(
            grupos,
            duracion,
            pausas
        )

        cortos = [
            i

            for i, (
                inicio,
                fin,
                _
            ) in enumerate(bloques)

            if fin - inicio < 0.82
        ]

        if (
            not cortos
            or len(grupos) <= 2
        ):
            break

        cambiado = False

        for i in cortos:

            if i >= len(grupos):
                continue

            if (
                i + 1 < len(grupos)

                and len(
                    " ".join(
                        grupos[i]
                        + grupos[i + 1]
                    )
                ) <= 45
            ):
                grupos[i] += grupos.pop(
                    i + 1
                )

                cambiado = True
                break

            if (
                i > 0

                and len(
                    " ".join(
                        grupos[i - 1]
                        + grupos[i]
                    )
                ) <= 45
            ):
                grupos[i - 1] += grupos.pop(i)

                cambiado = True
                break

        if not cambiado:
            break

    return calcular_tiempos(
        grupos,
        duracion,
        pausas
    )


# =====================================================
# CONVERTIR TIEMPOS A FORMATO ASS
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
# FORMATO DE LOS SUBTÍTULOS
# =====================================================

def formatear_ass(texto):
    """
    Máximo dos líneas por bloque.

    Resalta palabras concretas
    relacionadas con la seguridad.
    """

    palabras = texto.split()

    corte = 0

    if (
        len(texto) > 24
        and len(palabras) > 2
    ):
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

        corte = min(
            opciones
        )[1]

    salida = []

    for i, palabra in enumerate(
        palabras
    ):
        if i:
            salida.append(
                r"\N"
                if i == corte
                else " "
            )

        segura = (
            palabra
            .replace("\\", "")
            .replace("{", "(")
            .replace("}", ")")
        )

        token = normalizar(
            segura
        ).strip(
            ".,;:!? "
        )

        if token in PALABRAS_ALERTA:
            salida.append(
                r"{\c&H99E9FF&}"
                + segura
                + r"{\c&HFFFFFF&}"
            )

        else:
            salida.append(
                segura
            )

    return "".join(
        salida
    )


# =====================================================
# CREAR ARCHIVO ASS
# =====================================================

def crear_ass(ruta, bloques):
    texto = """[Script Info]
Title: Alerta Binaria AB-22
ScriptType: v4.00+
PlayResX: 540
PlayResY: 960
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Normal,DejaVu Sans,27,&H00FFFFFF,&H00FFFFFF,&H00051325,&H90051325,-1,0,0,0,100,100,0,0,3,5,0,5,28,28,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    for ini, fin, frase in bloques:

        if fin <= ini:
            raise ValueError(
                "Bloque de subtítulos "
                "con tiempos invalidos"
            )

        texto += (
            f"Dialogue: 0,"
            f"{marca_ass(ini)},"
            f"{marca_ass(fin)},"
            "Normal,,0,0,0,,"

            + r"{\an5\pos(270,365)\fad(60,60)}"

            + formatear_ass(frase)

            + "\n"
        )

    ruta.write_text(
        texto,
        encoding="utf-8-sig"
    )


# =====================================================
# CATEGORÍA DEL GANCHO
# =====================================================

def categoria_gancho(tema, guion):
    t = normalizar(
        tema
        + " "
        + guion[:110]
    )

    if any(
        x in t
        for x in (
            "codigo de confirmacion",
            "codigo de verificacion",
            "doble factor",
            "2fa"
        )
    ):
        return "NO COMPARTAS TUS CÓDIGOS"

    if any(
        x in t
        for x in (
            "proveedor falso",
            "suplantacion",
            "estafa",
            "fraude"
        )
    ):
        return "VERIFICA LA IDENTIDAD"

    if any(
        x in t
        for x in (
            "sms",
            "smishing",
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
            "qr",
            "quishing"
        )
    ):
        return "CÓDIGO QR SOSPECHOSO"

    if any(
        x in t
        for x in (
            "password",
            "contrasena",
            "clave de acceso"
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

    return "SEGURIDAD DIGITAL"


# =====================================================
# DIVIDIR TEXTO DEL GANCHO
# =====================================================

def lineas_gancho(
    d,
    texto,
    f,
    ancho
):
    lineas = []
    actual = ""

    for palabra in texto.split():
        intento = (
            actual
            + " "
            + palabra
        ).strip()

        caja = d.textbbox(
            (0, 0),
            intento,
            font=f
        )

        if (
            actual
            and caja[2] - caja[0] > ancho
        ):
            lineas.append(
                actual
            )

            actual = palabra

        else:
            actual = intento

    if actual:
        lineas.append(actual)

    return lineas


# =====================================================
# CREAR GANCHO VISUAL
# =====================================================

def crear_gancho(
    guion,
    tema,
    destino
):
    oracion = re.split(
        r"(?<=[.!?])\s+",
        " ".join(
            guion.split()
        ),
        maxsplit=1
    )[0]

    palabras = oracion.split()

    if len(palabras) > 12:
        oracion = (
            " ".join(
                palabras[:12]
            ).rstrip(
                ".,;:"
            )
            + "…"
        )

    etiqueta = categoria_gancho(
        tema,
        guion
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
        (
            2, 2,
            477, 151
        ),
        radius=18,
        fill=(5, 24, 43, 248),
        outline=(76, 230, 210, 255),
        width=3
    )

    d.rounded_rectangle(
        (
            15, 11,
            465, 42
        ),
        radius=9,
        fill=(21, 68, 86, 255)
    )

    d.text(
        (240, 26),
        etiqueta,
        font=fuente(15),
        anchor="mm",
        fill="white"
    )

    for tam in range(
        22,
        13,
        -1
    ):
        f = fuente(tam)

        lineas = lineas_gancho(
            d,
            oracion,
            f,
            425
        )

        if (
            len(lineas) <= 3

            and max(
                d.textbbox(
                    (0, 0),
                    x,
                    font=f
                )[2]
                for x in lineas
            ) <= 425
        ):
            break

    if len(lineas) > 3:
        lineas = lineas[:3]

    salto = tam + 7

    inicio_y = (
        91
        - (len(lineas) - 1)
        * salto / 2
    )

    for i, linea in enumerate(
        lineas
    ):
        d.text(
            (
                240,
                int(
                    inicio_y
                    + i * salto
                )
            ),
            linea,
            font=f,
            anchor="mm",
            fill="white"
        )

    d.rounded_rectangle(
        (
            33, 136,
            447, 141
        ),
        radius=2,
        fill=(63, 195, 177, 255)
    )

    imagen.save(
        destino
    )

    return {
        "texto": oracion,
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
    # COMPROBAR EL CANAL
    # ======================================

    if os.environ.get(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:
        raise RuntimeError(
            "Este archivo solo se ejecuta "
            "para Alerta Binaria"
        )

    # ======================================
    # COMPROBAR ARCHIVOS
    # ======================================

    for archivo in (
        VIDEO,
        GUION,
        TEMA,
        AUDIO
    ):
        if not archivo.is_file():
            raise FileNotFoundError(
                f"Falta {archivo.relative_to(RAIZ)}"
            )

    # ======================================
    # LEER CONTENIDO
    # ======================================

    guion = " ".join(
        GUION.read_text(
            encoding="utf-8"
        ).split()
    )

    tema = " ".join(
        TEMA.read_text(
            encoding="utf-8"
        ).split()
    )

    if not guion or not tema:
        raise ValueError(
            "El guion o el tema están vacíos"
        )

    # ======================================
    # COMPROBAR DURACIONES
    # ======================================

    duracion = inspeccionar_video(
        VIDEO
    )

    duracion_wav, pausas = leer_audio(
        AUDIO
    )

    if abs(
        duracion - duracion_wav
    ) > 0.70:
        raise RuntimeError(
            "La duracion de audio y video "
            "no coincide"
        )

    # ======================================
    # CONSTRUIR SUBTÍTULOS
    # ======================================

    bloques = construir_subtitulos(
        guion,
        duracion,
        pausas
    )

    if not bloques:
        raise RuntimeError(
            "No se han generado subtítulos"
        )

    # ======================================
    # DURACIÓN DEL GANCHO
    # ======================================

    segundos_gancho = min(
        2.45,
        max(
            1.4,
            duracion * 0.11
        )
    )

    # ======================================
    # MONTAR VÍDEO
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="ab22_",
        dir=VIDEO.parent
    ) as temporal:

        carpeta = Path(
            temporal
        )

        gancho_png = (
            carpeta / "gancho.png"
        )

        subtitulos_ass = (
            carpeta / "subtitulos.ass"
        )

        resultado_mp4 = (
            carpeta / "short_ab22.mp4"
        )

        # Crear gancho.

        meta = crear_gancho(
            guion,
            tema,
            gancho_png
        )

        # Crear subtítulos.

        crear_ass(
            subtitulos_ass,
            bloques
        )

        # ==================================
        # FILTROS
        # ==================================

        filtro = (
            "[0:v]"

            "drawbox="
            "x=0:"
            "y=250:"
            "w=iw:"
            "h=222:"
            "color=0x091D31:"
            "t=fill,"

            "subtitles=subtitulos.ass"

            "[base];"

            "[1:v]"
            "format=rgba,"

            f"fade=t=out:"
            f"st={max(0.25, segundos_gancho - 0.35):.3f}:"
            "d=0.35:"
            "alpha=1"

            "[gancho];"

            "[base][gancho]"

            "overlay="
            "x=30:"
            "y=70:"

            f"enable='between(t,0,{segundos_gancho:.3f})':"

            "eof_action=pass:"
            "repeatlast=0"

            "[v]"
        )

        # ==================================
        # GENERAR VÍDEO FINAL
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
                filtro,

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

                str(resultado_mp4),
            ],

            cwd=carpeta,
            timeout=420
        )

        # ==================================
        # VALIDAR EL RESULTADO
        # ==================================

        nueva = inspeccionar_video(
            resultado_mp4
        )

        if (
            abs(
                nueva - duracion
            ) > 0.35

            or resultado_mp4.stat().st_size < 30_000
        ):
            raise RuntimeError(
                "El video final es incompleto "
                "o cambió de duración"
            )

        # ==================================
        # SUSTITUIR VÍDEO
        # ==================================

        os.replace(
            resultado_mp4,
            VIDEO
        )

    # ======================================
    # ESTADÍSTICAS
    # ======================================

    duraciones = [
        round(
            fin - ini,
            2
        )

        for ini, fin, _ in bloques
    ]

    # ======================================
    # INFORME DE PRESENTACIÓN
    # ======================================

    informe = {
        "canal": "alerta_binaria",

        "fase": "AB-22",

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

            "duracion_minima_bloque_s": min(
                duraciones
            ),

            "duracion_media_bloque_s": round(
                sum(duraciones)
                / len(duraciones),
                2
            ),

            "metodo": (
                "ponderacion_de_palabras_"
                "y_ajuste_en_pausas"
            ),

            "sincronizacion_exacta": False,

            "estilos": (
                "palabras_destacadas_"
                "en_amarillo_claro"
            ),
        },

        "zona_minijuego": (
            "y=480..960 "
            "(sin superposiciones)"
        ),

        "privacidad_modificada": False,
    }

    INFORME.parent.mkdir(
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
    # RESULTADO
    # ======================================

    print(
        f"AB-22: {len(bloques)} bloques, "
        f"mínimo {min(duraciones):.2f}s, "
        f"media {sum(duraciones)/len(duraciones):.2f}s, "
        f"{len(pausas)} pausas.",
        flush=True
    )


if __name__ == "__main__":
    main()
