"""
DATO NEBULAR — FASE 24

Mantiene la extensión visual de la Fase 22 y añade una apertura
basada en la primera frase del guion, DESPUÉS de insertar clips y fotos.

REQUISITOS:
    insertar_clips_nebular_base.py

WORKFLOWS EXISTENTES:
    python insertar_clips_nebular.py --tipo short
    python insertar_clips_nebular.py --tipo largo

Los Shorts conservan sus subtítulos y su minijuego.

Los documentales mantienen su montaje original y su subida privada.

No cambia la privacidad de ningún canal.
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


RAIZ = Path(__file__).resolve().parent

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


# =====================================================
# IMPORTAR GENERADOR ORIGINAL
# =====================================================

try:
    import insertar_clips_nebular_base as base

except ImportError as exc:

    raise RuntimeError(
        "Falta insertar_clips_nebular_base.py. "
        "En la Fase 22 se renombró el generador "
        "original para conservar las funciones anteriores."
    ) from exc


# =====================================================
# FASE 22 — RECONOCIMIENTO CIENTÍFICO
# =====================================================

CATEGORIAS_NUEVAS = (

    (
        "radiacion de hawking",
        "black hole physics",
        ("black hole", "hawking")
    ),

    (
        "metodo cientifico",
        "scientific method laboratory",
        ("laboratory", "experiment")
    ),

    (
        "hipotesis",
        "scientific laboratory experiment",
        ("experiment", "laboratory")
    ),

    (
        "experimento",
        "science laboratory experiment",
        ("experiment", "laboratory")
    ),

    (
        "laboratorio",
        "scientific laboratory research",
        ("laboratory", "research")
    ),

    (
        "investigacion",
        "scientific research laboratory",
        ("research", "laboratory")
    ),

    (
        "observacion",
        "scientific observation microscope",
        ("microscope", "laboratory")
    ),

    (
        "observaciones",
        "scientific observation microscope",
        ("microscope", "laboratory")
    ),

    (
        "microscopio",
        "microscope science laboratory",
        ("microscope",)
    ),

    (
        "variable controlada",
        "controlled scientific experiment",
        ("experiment", "laboratory")
    ),

    (
        "medicion",
        "scientific measurement laboratory",
        ("measurement", "laboratory")
    ),

    (
        "evidencia cientifica",
        "scientific research laboratory",
        ("research", "laboratory")
    ),

    (
        "reaccion quimica",
        "chemical reaction experiment",
        ("chemical reaction", "chemistry")
    ),

    (
        "quimica",
        "chemistry laboratory experiment",
        ("chemistry", "laboratory")
    ),

    (
        "molecula",
        "molecule scientific model",
        ("molecule", "molecular")
    ),

    (
        "aceleracion",
        "physics acceleration experiment",
        ("acceleration", "accelerometer")
    ),

    (
        "fisica",
        "physics laboratory experiment",
        ("physics", "laboratory")
    ),

    (
        "electricidad",
        "electric circuit experiment",
        ("electric circuit", "electricity")
    ),

    (
        "circuito",
        "electronic circuit board",
        ("circuit", "electronics")
    ),

    (
        "radiacion",
        "geiger counter radiation detector",
        ("geiger", "radiation")
    ),

    (
        "fotones",
        "laser physics experiment",
        ("laser", "photon")
    ),

    (
        "laser",
        "laser laboratory experiment",
        ("laser",)
    ),

    (
        "cuantica",
        "quantum physics laboratory",
        ("quantum", "physics")
    ),

    (
        "semiconductor",
        "semiconductor microchip",
        ("semiconductor", "microchip")
    ),

    (
        "antibiotico",
        "petri dish microbiology",
        ("petri", "microbiology")
    ),

    (
        "fosil",
        "fossil paleontology",
        ("fossil",)
    ),

    (
        "pinguino",
        "penguin antarctica",
        ("penguin",)
    ),

    (
        "antartida",
        "antarctic research station",
        ("antarctic",)
    ),

    (
        "matematicas",
        "mathematics blackboard",
        ("mathematics", "blackboard")
    ),

    (
        "fractales",
        "mathematical fractal",
        ("fractal",)
    ),

    (
        "algoritmo",
        "computer programming code",
        ("programming", "computer")
    ),

)


# =====================================================
# DETECTAR PALABRAS CORRECTAMENTE
# =====================================================

def palabra_o_plural(a, b):

    if a == b:
        return True

    if min(len(a), len(b)) < 5:
        return False

    return (
        (
            a.endswith("s")
            and a[:-1] == b
        )
        or (
            b.endswith("s")
            and b[:-1] == a
        )
        or (
            a.endswith("es")
            and a[:-2] == b
        )
        or (
            b.endswith("es")
            and b[:-2] == a
        )
    )


def contiene_concepto_seguro(texto, concepto):

    palabras = base.normalizar(
        texto
    ).split()

    objetivo = base.normalizar(
        concepto
    ).split()

    if not objetivo:
        return False

    return any(

        all(
            palabra_o_plural(a, b)

            for a, b in zip(
                palabras[i:i + len(objetivo)],
                objetivo
            )
        )

        for i in range(
            len(palabras) - len(objetivo) + 1
        )
    )


# =====================================================
# ESQUEMA DEL MÉTODO CIENTÍFICO
# =====================================================

ESQUEMA_METODO = (

    "metodo",

    (
        "metodo cientifico",
        "hipotesis",
        "experimento",
        "variable controlada"
    ),

    "MÉTODO CIENTÍFICO",

    "Esquema conceptual, no a escala"

)


# =====================================================
# CONSERVAR DIAGRAMAS ANTERIORES
# =====================================================

_dibujar_original = base.dibujar_diagrama


def dibujar_diagrama_extendido(
    tipo,
    progreso,
    ancho,
    alto
):

    if tipo != "metodo":

        return _dibujar_original(
            tipo,
            progreso,
            ancho,
            alto
        )

    fondo = Image.new(
        "RGB",
        (ancho, alto),
        (7, 20, 35)
    )

    d = ImageDraw.Draw(
        fondo
    )

    pasos = (
        "OBSERVAR",
        "HIPÓTESIS",
        "PROBAR",
        "REVISAR"
    )

    activo = min(
        3,
        int(
            max(
                0,
                min(0.999, progreso)
            ) * 4
        )
    )

    caja = max(
        24,
        int(alto * 0.105)
    )

    espacio = max(
        30,
        int(alto * 0.153)
    )

    inicio = int(
        alto * 0.20
    )

    f = base.fuente_diagrama(
        max(
            11,
            int(caja * 0.38)
        )
    )

    for i, paso in enumerate(pasos):

        y = inicio + i * espacio

        color = (
            (254, 190, 111)
            if i == activo
            else (99, 222, 244)
        )

        d.rounded_rectangle(
            (
                int(ancho * 0.12),
                y,
                int(ancho * 0.88),
                y + caja
            ),

            radius=max(
                5,
                caja // 5
            ),

            fill=(18, 47, 68),

            outline=color,

            width=2
        )

        d.text(
            (
                ancho // 2,
                y + caja // 2
            ),

            paso,

            font=f,

            fill=(238, 250, 255),

            anchor="mm"
        )

        if i < 3:

            d.line(
                (
                    ancho // 2,
                    y + caja,

                    ancho // 2,
                    y + espacio
                ),

                fill=color,

                width=2
            )

    return fondo


# =====================================================
# ACTIVAR FASE 22
# =====================================================

def activar_fase22():

    base.CATEGORIAS = (
        tuple(base.CATEGORIAS)
        + CATEGORIAS_NUEVAS
    )

    base.contiene_concepto = (
        contiene_concepto_seguro
    )

    base.ESQUEMAS = (
        (ESQUEMA_METODO,)
        + tuple(base.ESQUEMAS)
    )

    base.dibujar_diagrama = (
        dibujar_diagrama_extendido
    )


# =====================================================
# FASE 24 — TIPOGRAFÍA
# =====================================================

def fuente(tamano):

    for ruta in (

        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",

        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",

        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",

    ):

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# =====================================================
# EXTRAER PRIMERA FRASE
# =====================================================

def primera_frase(guion):

    texto = re.sub(
        r"\s+",
        " ",
        guion
    ).strip()

    frases = re.split(
        r"(?<=[.!?])\s+",
        texto
    )

    frase = (
        frases[0].strip()
        if frases
        else texto
    )

    palabras = frase.split()

    if len(palabras) > 15:

        frase = (
            " ".join(palabras[:15])
            .rstrip(".,;:")
            + "…"
        )

    return frase[:115]


# =====================================================
# IDENTIFICAR CATEGORÍA VISUAL
# =====================================================

def categoria_visual(texto):

    t = (
        " "
        + base.normalizar(texto)
        + " "
    )

    def tiene(*terminos):

        return any(
            " " + k + " " in t
            for k in terminos
        )

    if tiene(
        "hipotesis",
        "experimento",
        "metodo cientifico",
        "laboratorio",
        "investigacion"
    ):
        return "metodo"

    if tiene(
        "agujero negro",
        "galaxia",
        "estrella",
        "planeta",
        "sol",
        "luna",
        "marte",
        "satelite"
    ):
        return "espacio"

    if tiene(
        "adn",
        "genetica",
        "neurona",
        "celula",
        "cerebro",
        "bacteria",
        "virus"
    ):
        return "biologia"

    if tiene(
        "volcan",
        "oceano",
        "tornado",
        "glaciar",
        "terremoto",
        "coral"
    ):
        return "naturaleza"

    if tiene(
        "robot",
        "microprocesador",
        "inteligencia artificial",
        "chip",
        "algoritmo"
    ):
        return "tecnologia"

    if tiene(
        "gravedad",
        "onda",
        "energia",
        "luz",
        "electricidad",
        "radiacion",
        "fisica"
    ):
        return "fisica"

    return "investigacion"


# =====================================================
# ADAPTAR TEXTO AL ESPACIO
# =====================================================

def partir_lineas(
    d,
    texto,
    f,
    ancho_max,
    limite=3
):

    resultado = []
    actual = ""

    for palabra in texto.split():

        intento = (
            actual + " " + palabra
        ).strip()

        if (
            actual
            and d.textbbox(
                (0, 0),
                intento,
                font=f
            )[2] > ancho_max
        ):

            resultado.append(actual)

            actual = palabra

        else:

            actual = intento

    if actual:
        resultado.append(actual)

    if len(resultado) > limite:

        resultado = resultado[:limite]

        ultima = resultado[-1]

        while (
            ultima
            and d.textbbox(
                (0, 0),
                ultima + "…",
                font=f
            )[2] > ancho_max
        ):

            ultima = (
                ultima.rsplit(" ", 1)[0]
                if " " in ultima
                else ultima[:-1]
            )

        resultado[-1] = (
            ultima.rstrip(" ,.")
            + "…"
        )

    return resultado


# =====================================================
# DIBUJAR ELEMENTOS CIENTÍFICOS
# =====================================================

def icono_cientifico(
    d,
    categoria,
    cx,
    cy,
    tamanio,
    color
):

    a = int(tamanio)

    x = int(cx)
    y = int(cy)

    # ======================================
    # MÉTODO CIENTÍFICO
    # ======================================

    if categoria in (
        "metodo",
        "investigacion"
    ):

        for i in range(3):

            px = (
                x - a + i * a
            )

            d.rounded_rectangle(
                (
                    px - 24,
                    y - 22,
                    px + 24,
                    y + 22
                ),

                radius=8,

                outline=color,

                width=4
            )

            if i < 2:

                d.line(
                    (
                        px + 27,
                        y,

                        px + a - 28,
                        y
                    ),

                    fill=color,

                    width=3
                )

        d.text(
            (x, y + 44),

            "OBSERVAR · PROBAR · REVISAR",

            font=fuente(13),

            fill=(209, 239, 248, 255),

            anchor="mm"
        )

    # ======================================
    # ESPACIO
    # ======================================

    elif categoria == "espacio":

        d.ellipse(
            (
                x - 96,
                y - 34,
                x + 96,
                y + 34
            ),

            outline=color,

            width=3
        )

        d.ellipse(
            (
                x - 22,
                y - 22,
                x + 22,
                y + 22
            ),

            fill=(251, 192, 102, 255)
        )

        d.ellipse(
            (
                x + 64,
                y - 30,
                x + 86,
                y - 8
            ),

            fill=color
        )

    # ======================================
    # BIOLOGÍA — ADN
    # ======================================

    elif categoria == "biologia":

        antes1 = None
        antes2 = None

        for i in range(37):

            yy = (
                y - 65 + i * 4
            )

            xx = int(
                43 * math.sin(i * 0.32)
            )

            p1 = (x + xx, yy)
            p2 = (x - xx, yy)

            if i % 5 == 0:

                d.line(
                    (p1, p2),

                    fill=(250, 189, 112, 255),

                    width=3
                )

            if antes1:

                d.line(
                    (antes1, p1),

                    fill=color,

                    width=3
                )

                d.line(
                    (antes2, p2),

                    fill=(255, 194, 126, 255),

                    width=3
                )

            antes1 = p1
            antes2 = p2

    # ======================================
    # NATURALEZA
    # ======================================

    elif categoria == "naturaleza":

        d.polygon(
            (
                (x - 110, y + 45),
                (x - 20, y - 65),
                (x + 40, y + 45)
            ),

            outline=color,

            fill=(18, 62, 76, 255)
        )

        d.polygon(
            (
                (x - 15, y + 45),
                (x + 60, y - 44),
                (x + 115, y + 45)
            ),

            outline=color,

            fill=(24, 78, 91, 255)
        )

        d.line(
            (
                x - 115,
                y + 50,

                x + 115,
                y + 50
            ),

            fill=color,

            width=4
        )

    # ======================================
    # TECNOLOGÍA
    # ======================================

    elif categoria == "tecnologia":

        d.rounded_rectangle(
            (
                x - 51,
                y - 51,
                x + 51,
                y + 51
            ),

            radius=12,

            fill=(20, 70, 91, 255),

            outline=color,

            width=4
        )

        for i in (
            -35,
            -12,
            12,
            35
        ):

            d.line(
                (
                    x - 72,
                    y + i,
                    x - 51,
                    y + i
                ),

                fill=color,

                width=3
            )

            d.line(
                (
                    x + 51,
                    y + i,
                    x + 72,
                    y + i
                ),

                fill=color,

                width=3
            )

    # ======================================
    # FÍSICA — ONDAS
    # ======================================

    else:

        puntos = []

        for i in range(90):

            px = (
                x - 114
                + i * 2.55
            )

            py = (
                y
                + 38 * math.sin(i * 0.17)
            )

            puntos.append(
                (
                    int(px),
                    int(py)
                )
            )

        d.line(
            puntos,

            fill=color,

            width=4
        )


# =====================================================
# CREAR PANEL INICIAL
# =====================================================

def crear_panel(
    guion,
    tema,
    es_clasico,
    destino
):

    frase = primera_frase(
        guion
    )

    categoria = categoria_visual(
        frase + " " + tema
    )

    ancho = 480

    alto = (
        230
        if es_clasico
        else 375
    )

    panel = Image.new(
        "RGBA",
        (ancho, alto),
        (0, 0, 0, 0)
    )

    d = ImageDraw.Draw(
        panel
    )

    # ======================================
    # FONDO Y BORDE
    # ======================================

    d.rounded_rectangle(
        (
            2,
            2,
            ancho - 3,
            alto - 3
        ),

        radius=24,

        fill=(5, 24, 42, 247),

        outline=(97, 223, 244, 255),

        width=3
    )

    # ======================================
    # IDENTIDAD DEL CANAL
    # ======================================

    d.rounded_rectangle(
        (23, 21, 160, 48),

        radius=11,

        fill=(18, 78, 98, 255)
    )

    d.text(
        (91, 34),

        "DATO NEBULAR",

        font=fuente(12),

        anchor="mm",

        fill=(227, 252, 255, 255)
    )

    # ======================================
    # TEXTO DE LA PRIMERA FRASE
    # ======================================

    for tam in (
        30,
        28,
        26,
        24,
        22,
        20
    ):

        f = fuente(tam)

        filas = partir_lineas(
            d,
            frase,
            f,
            424,
            limite=3
        )

        if len(filas) <= (
            2
            if es_clasico
            else 3
        ):
            break

    y_base = (
        80
        if es_clasico
        else 90
    )

    for i, linea in enumerate(filas):

        d.text(
            (
                ancho // 2,
                y_base + i * (tam + 9)
            ),

            linea,

            font=f,

            fill=(246, 254, 255, 255),

            anchor="mm",

            stroke_width=1,

            stroke_fill=(2, 15, 26, 255)
        )

    # ======================================
    # ILUSTRACIÓN CIENTÍFICA
    # ======================================

    icono_y = (
        190
        if es_clasico
        else 278
    )

    icono_cientifico(
        d,

        categoria,

        ancho // 2,

        icono_y,

        95,

        (97, 223, 244, 255)
    )

    panel.save(
        destino
    )

    return {
        "texto": frase,

        "categoria": categoria,

        "duracion_programada_s": 2.4,

        "formato": (
            "clasico"
            if es_clasico
            else "cientifico"
        )
    }


# =====================================================
# COMPROBAR MP4
# =====================================================

def informacion_mp4(ruta):

    respuesta = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",

            "-show_entries",
            "format=duration:stream=codec_type,width,height",

            "-of",
            "json",

            str(ruta)
        ],

        capture_output=True,

        text=True,

        check=True,

        timeout=35
    )

    datos = json.loads(
        respuesta.stdout
    )

    pistas = datos.get(
        "streams",
        []
    )

    video = next(
        (
            p
            for p in pistas
            if p.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            p
            for p in pistas
            if p.get("codec_type") == "audio"
        ),
        None
    )

    if not video or not audio:

        raise RuntimeError(
            "El MP4 debe conservar vídeo y audio."
        )

    if (
        video.get("width"),
        video.get("height")
    ) != (540, 960):

        raise RuntimeError(
            "Resolución del Short inesperada."
        )

    return float(
        datos["format"]["duration"]
    )


# =====================================================
# INSERTAR GANCHO EN EL VÍDEO FINAL
# =====================================================

def aplicar_gancho():

    video = (
        RAIZ / "videos" / "short.mp4"
    )

    guion = (
        RAIZ / "guiones" / "guion.txt"
    )

    titulo = (
        RAIZ / "guiones" / "tema_actual.txt"
    )

    formato = (
        RAIZ / "videos" / "formato_nebular.json"
    )

    informe = (
        RAIZ / "videos" / "informe_clips_nebular.json"
    )

    # ======================================
    # VERIFICAR ARCHIVOS
    # ======================================

    if not all(
        r.is_file()
        for r in (
            video,
            guion,
            titulo,
            formato
        )
    ):

        raise FileNotFoundError(
            "Fase 24: faltan Short, guion, tema o formato."
        )

    duracion_original = informacion_mp4(
        video
    )

    datos_formato = json.loads(
        formato.read_text(
            encoding="utf-8"
        )
    )

    es_clasico = str(
        datos_formato.get(
            "formato",
            "cientifico"
        )
    ).startswith("clasico")

    texto = guion.read_text(
        encoding="utf-8"
    ).strip()

    tema = titulo.read_text(
        encoding="utf-8"
    ).strip()

    if not texto:

        raise ValueError(
            "La narración escrita está vacía."
        )

    # ======================================
    # PREPARAR ARCHIVOS TEMPORALES
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="intro_f24_",
        dir=video.parent
    ) as temp:

        trabajo = Path(temp)

        png = (
            trabajo / "panel.png"
        )

        salida = (
            trabajo / "short_editado.mp4"
        )

        meta = crear_panel(
            texto,
            tema,
            es_clasico,
            png
        )

        # ======================================
        # POSICIONAR SEGÚN FORMATO
        # ======================================

        y = (
            73
            if es_clasico
            else 185
        )

        segundos = min(
            2.4,
            max(
                1.3,
                duracion_original * 0.16
            )
        )

        inicio_fundido = max(
            0.6,
            segundos - 0.36
        )

        # ======================================
        # ANIMACIÓN DE SALIDA
        # ======================================

        filtro = (
            f"[1:v]format=rgba,"
            f"fade=t=out:"
            f"st={inicio_fundido:.3f}:"
            f"d=0.36:alpha=1[panel];"

            f"[0:v][panel]"
            f"overlay=x=30:y={y}:"
            f"enable='between(t,0,{segundos:.3f})':"
            f"eof_action=pass[v]"
        )

        # ======================================
        # MONTAR SIN CAMBIAR LA VOZ
        # ======================================

        comando = [

            "ffmpeg",

            "-nostdin",

            "-y",

            "-loglevel",
            "error",

            "-i",
            str(video),

            "-loop",
            "1",

            "-framerate",
            "24",

            "-i",
            str(png),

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
            f"{duracion_original:.3f}",

            "-movflags",
            "+faststart",

            str(salida)

        ]

        resultado = subprocess.run(
            comando,

            capture_output=True,

            text=True,

            timeout=420
        )

        if resultado.returncode != 0:

            raise RuntimeError(
                "FFmpeg no pudo añadir el gancho: "
                + resultado.stderr[-500:]
            )

        # ======================================
        # VERIFICAR EL RESULTADO
        # ======================================

        nueva_duracion = informacion_mp4(
            salida
        )

        if abs(
            nueva_duracion
            - duracion_original
        ) > 0.3:

            raise RuntimeError(
                "La duración cambió al insertar el gancho."
            )

        if salida.stat().st_size < 25000:

            raise RuntimeError(
                "El Short modificado es demasiado pequeño."
            )

        # ======================================
        # SUSTITUIR VÍDEO
        # ======================================

        os.replace(
            salida,
            video
        )

        meta["duracion_real_s"] = round(
            segundos,
            3
        )

    # ======================================
    # ACTUALIZAR INFORME VISUAL
    # ======================================

    datos = {}

    if informe.is_file():

        try:

            datos = json.loads(
                informe.read_text(
                    encoding="utf-8"
                )
            )

        except ValueError:

            datos = {}

    if not isinstance(datos, dict):

        datos = {}

    datos["gancho_fase24"] = meta

    informe.write_text(
        json.dumps(
            datos,
            ensure_ascii=False,
            indent=2
        ) + "\n",

        encoding="utf-8"
    )

    print(
        "Fase 24: apertura visual añadida, "
        "sin cambiar el audio.",

        flush=True
    )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--tipo",

        choices=(
            "short",
            "largo"
        ),

        required=True
    )

    args = parser.parse_args()

    # ======================================
    # PROTEGER OTROS CANALES
    # ======================================

    if os.environ.get(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "Solo se puede usar con Dato Nebular."
        )

    # ======================================
    # CONSERVAR LAS FASES ANTERIORES
    # ======================================

    activar_fase22()

    base.main()

    # ======================================
    # APLICAR NUEVO GANCHO EN SHORTS
    # ======================================

    if args.tipo == "short":

        try:

            aplicar_gancho()

        except (
            OSError,
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as exc:

            print(
                "Aviso Fase 24: se conserva el vídeo previo:",
                exc,

                flush=True
            )

            informe = (
                RAIZ
                / "videos"
                / "informe_clips_nebular.json"
            )

            try:

                datos = (
                    json.loads(
                        informe.read_text(
                            encoding="utf-8"
                        )
                    )

                    if informe.exists()
                    else {}
                )

                if not isinstance(datos, dict):

                    datos = {}

                datos["gancho_fase24"] = {
                    "aplicado": False,

                    "error": str(exc)[:350]
                }

                informe.write_text(
                    json.dumps(
                        datos,
                        ensure_ascii=False,
                        indent=2
                    ) + "\n",

                    encoding="utf-8"
                )

            except OSError:
                pass


if __name__ == "__main__":
    main()
