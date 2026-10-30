"""
DATO NEBULAR — CORRECCIÓN DE COMPATIBILIDAD

Corrige el informe utilizado por la auditoría visual
de la Fase 18.

Conserva las extensiones de las Fases 22 y 24.

Si falta insertar_clips_nebular_base.py:
- Conserva el vídeo original.
- Registra que no se han insertado recursos adicionales.
- Intenta aplicar el gancho visual.
- Genera un informe válido para la auditoría.

No modifica la privacidad ni publica contenido.
"""

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
import unicodedata

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


RAIZ = Path(__file__).resolve().parent


# =====================================================
# IMPORTAR GENERADOR BASE
# =====================================================

try:
    import insertar_clips_nebular_base as base

except ModuleNotFoundError as exc:

    if exc.name != "insertar_clips_nebular_base":
        raise

    base = None


# =====================================================
# FASE 22 — CATEGORÍAS CIENTÍFICAS
# =====================================================

NUEVAS_CATEGORIAS = (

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
        "science laboratory experiment",
        ("experiment", "laboratory")
    ),

    (
        "experimento",
        "laboratory science experiment",
        ("experiment", "laboratory")
    ),

    (
        "laboratorio",
        "scientific laboratory research",
        ("laboratory", "research")
    ),

    (
        "investigacion",
        "science laboratory research",
        ("laboratory", "research")
    ),

    (
        "observacion",
        "microscope scientific observation",
        ("microscope", "observation")
    ),

    (
        "microscopio",
        "scientific microscope laboratory",
        ("microscope",)
    ),

    (
        "variable controlada",
        "controlled experiment laboratory",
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
        "chemistry reaction experiment",
        ("chemical reaction", "chemistry")
    ),

    (
        "quimica",
        "chemistry laboratory",
        ("chemistry", "laboratory")
    ),

    (
        "molecula",
        "molecular model",
        ("molecule", "molecular")
    ),

    (
        "fisica",
        "physics laboratory experiment",
        ("physics", "laboratory")
    ),

    (
        "aceleracion",
        "physics acceleration experiment",
        ("acceleration", "accelerometer")
    ),

    (
        "electricidad",
        "electrical circuit demonstration",
        ("electricity", "circuit")
    ),

    (
        "circuito",
        "electronic circuit",
        ("circuit", "electronics")
    ),

    (
        "radiacion",
        "radiation detector geiger counter",
        ("radiation", "geiger")
    ),

    (
        "fotones",
        "laser physics experiment",
        ("laser", "photon")
    ),

    (
        "laser",
        "laser experiment",
        ("laser",)
    ),

    (
        "cuantica",
        "quantum physics laboratory",
        ("quantum", "physics")
    ),

    (
        "semiconductor",
        "semiconductor chip",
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
        "antarctic science station",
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
        "computer programming",
        ("programming", "computer")
    ),

)


ESQUEMA_METODO = (

    "metodo",

    (
        "metodo cientifico",
        "hipotesis",
        "experimento",
        "variable controlada"
    ),

    "MÉTODO CIENTÍFICO",

    "Etapas de un experimento: esquema"

)


# =====================================================
# NORMALIZAR TEXTO
# =====================================================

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
        r"[^a-z0-9]+",
        " ",
        texto
    ).strip()


# =====================================================
# RECONOCER CONCEPTOS SIN CONFUSIONES
# =====================================================

def contiene_concepto(texto, concepto):

    palabras = normalizar(texto).split()

    objetivo = normalizar(concepto).split()

    if (
        not objetivo
        or len(objetivo) > len(palabras)
    ):
        return False

    for i in range(
        len(palabras) - len(objetivo) + 1
    ):

        trozo = palabras[
            i:i + len(objetivo)
        ]

        coincidencias = all(

            a == b

            or (
                len(a) >= 5
                and len(b) >= 5
                and (
                    a == b + "s"
                    or b == a + "s"
                    or a == b + "es"
                    or b == a + "es"
                )
            )

            for a, b in zip(
                trozo,
                objetivo
            )
        )

        if coincidencias:
            return True

    return False


# =====================================================
# ACTIVAR EXTENSIÓN VISUAL
# =====================================================

def activar_extension():

    if base is None:
        return

    base.CATEGORIAS = (
        tuple(base.CATEGORIAS)
        + NUEVAS_CATEGORIAS
    )

    base.contiene_concepto = (
        contiene_concepto
    )

    base.ESQUEMAS = (
        (ESQUEMA_METODO,)
        + tuple(base.ESQUEMAS)
    )

    dibujar_original = (
        base.dibujar_diagrama
    )

    def dibujar(
        tipo,
        progreso,
        ancho,
        alto
    ):

        if tipo != "metodo":

            return dibujar_original(
                tipo,
                progreso,
                ancho,
                alto
            )

        imagen = Image.new(
            "RGB",
            (ancho, alto),
            (7, 20, 35)
        )

        dibujo = ImageDraw.Draw(
            imagen
        )

        letra = base.fuente_diagrama(
            max(
                12,
                round(alto * 0.045)
            )
        )

        pasos = (
            "OBSERVAR",
            "HIPÓTESIS",
            "PROBAR",
            "REVISAR"
        )

        activo = min(
            3,
            int(progreso * 4)
        )

        for i, etiqueta in enumerate(
            pasos
        ):

            y = round(
                alto * (
                    0.21 + i * 0.15
                )
            )

            caja = max(
                20,
                round(alto * 0.115)
            )

            color = (
                (254, 190, 111)
                if i == activo
                else (99, 222, 244)
            )

            dibujo.rounded_rectangle(
                (
                    round(ancho * 0.13),
                    y,
                    round(ancho * 0.87),
                    y + caja
                ),

                radius=10,

                fill=(18, 47, 68),

                outline=color,

                width=2
            )

            dibujo.text(
                (
                    ancho // 2,
                    y + caja // 2
                ),

                etiqueta,

                font=letra,

                anchor="mm",

                fill=(238, 250, 255)
            )

        return imagen

    base.dibujar_diagrama = dibujar


# =====================================================
# FASE 18 — INFORME COMPATIBLE
# =====================================================

def ruta_informe(tipo):

    if tipo == "short":

        carpeta = (
            RAIZ / "videos"
        )

    else:

        carpeta = (
            RAIZ
            / "videos_largos"
            / "trabajo"
        )

    return (
        carpeta
        / "informe_clips_nebular.json"
    )


def actualizar_informe(
    tipo,
    aviso=None,
    cambios=None
):

    ruta = ruta_informe(
        tipo
    )

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    datos = {}

    if ruta.is_file():

        try:

            datos = json.loads(
                ruta.read_text(
                    encoding="utf-8"
                )
            )

        except (
            ValueError,
            OSError
        ):

            datos = {}

    if not isinstance(
        datos,
        dict
    ):

        datos = {}

    # ======================================
    # VERIFICAR CANAL REAL
    # ======================================

    canal_actual = datos.get(
        "canal"
    )

    if canal_actual not in (
        None,
        "dato_nebular"
    ):

        raise RuntimeError(
            "El informe pertenece realmente "
            "a otro canal: "
            + str(canal_actual)
        )

    # ======================================
    # VERIFICAR FORMATO
    # ======================================

    formato_actual = datos.get(
        "formato"
    )

    if formato_actual not in (
        None,
        tipo
    ):

        raise RuntimeError(
            "El informe corresponde "
            "a otro formato: "
            + str(formato_actual)
        )

    # ======================================
    # CAMPOS OBLIGATORIOS
    # ======================================

    datos["canal"] = (
        "dato_nebular"
    )

    datos["formato"] = tipo

    datos.setdefault(
        "clips",
        []
    )

    datos.setdefault(
        "fotografias",
        []
    )

    datos.setdefault(
        "animaciones",
        []
    )

    datos.setdefault(
        "clips_incorporados",
        len(datos["clips"])
    )

    datos.setdefault(
        "fotos_incorporadas",
        len(datos["fotografias"])
    )

    datos.setdefault(
        "animaciones_incorporadas",
        len(datos["animaciones"])
    )

    datos[
        "modulo_base_disponible"
    ] = base is not None

    datos.setdefault(
        "avisos",
        []
    )

    if aviso:

        datos["avisos"].append(
            aviso
        )

    if cambios:

        datos.update(
            cambios
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    ruta.write_text(
        json.dumps(
            datos,
            ensure_ascii=False,
            indent=2
        ) + "\n",

        encoding="utf-8"
    )

    return datos


# =====================================================
# FASE 24 — TIPOGRAFÍA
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
# OBTENER PRIMERA FRASE
# =====================================================

def primera_frase(texto):

    texto = re.sub(
        r"\s+",
        " ",
        texto
    ).strip()

    frases = re.split(
        r"(?<=[.!?])\s+",
        texto,
        maxsplit=1
    )

    palabras = frases[0].split()[:15]

    return " ".join(
        palabras
    )[:110].strip()


# =====================================================
# CATEGORÍA VISUAL
# =====================================================

def categoria_visual(texto):

    grupos = (

        (
            "metodo",
            (
                "hipotesis",
                "experimento",
                "metodo cientifico",
                "laboratorio"
            )
        ),

        (
            "espacio",
            (
                "agujero negro",
                "galaxia",
                "estrella",
                "planeta",
                "luna",
                "marte"
            )
        ),

        (
            "biologia",
            (
                "adn",
                "cerebro",
                "neurona",
                "celula",
                "bacteria",
                "virus"
            )
        ),

        (
            "naturaleza",
            (
                "volcan",
                "oceano",
                "tornado",
                "terremoto",
                "glaciar"
            )
        ),

        (
            "tecnologia",
            (
                "robot",
                "microprocesador",
                "algoritmo",
                "inteligencia artificial"
            )
        ),

    )

    for grupo, palabras in grupos:

        if any(
            contiene_concepto(
                texto,
                palabra
            )
            for palabra in palabras
        ):

            return grupo

    return "fisica"


# =====================================================
# DIVIDIR TEXTO EN LÍNEAS
# =====================================================

def lineas_texto(
    dibujo,
    texto,
    letra,
    ancho,
    max_filas=3
):

    filas = []

    actual = ""

    for palabra in texto.split():

        intento = (
            actual + " " + palabra
        ).strip()

        if (
            actual
            and dibujo.textbbox(
                (0, 0),
                intento,
                font=letra
            )[2] > ancho
        ):

            filas.append(actual)
            actual = palabra

        else:

            actual = intento

    if actual:

        filas.append(
            actual
        )

    if len(filas) > max_filas:

        filas = filas[:max_filas]

        ultima = filas[-1]

        while (
            ultima
            and dibujo.textbbox(
                (0, 0),
                ultima + "…",
                font=letra
            )[2] > ancho
        ):

            if " " in ultima:

                ultima = ultima.rsplit(
                    " ",
                    1
                )[0]

            else:

                ultima = ultima[:-1]

        filas[-1] = (
            ultima.rstrip()
            + "…"
        )

    return filas


# =====================================================
# CREAR PANEL DEL GANCHO
# =====================================================

def crear_panel(
    frase,
    categoria,
    clasico,
    destino
):

    ancho = 480

    alto = (
        230
        if clasico
        else 375
    )

    imagen = Image.new(
        "RGBA",
        (ancho, alto),
        (0, 0, 0, 0)
    )

    dibujo = ImageDraw.Draw(
        imagen
    )

    # ======================================
    # FONDO
    # ======================================

    dibujo.rounded_rectangle(
        (
            2,
            2,
            ancho - 3,
            alto - 3
        ),

        radius=22,

        fill=(5, 24, 42, 247),

        outline=(97, 223, 244, 255),

        width=3
    )

    dibujo.rounded_rectangle(
        (20, 15, 163, 42),

        radius=9,

        fill=(18, 78, 98, 255)
    )

    dibujo.text(
        (92, 28),

        "DATO NEBULAR",

        font=fuente(13),

        anchor="mm",

        fill="white"
    )

    # ======================================
    # FRASE PRINCIPAL
    # ======================================

    tamano = (
        25
        if clasico
        else 29
    )

    letra = fuente(
        tamano
    )

    filas = lineas_texto(
        dibujo,
        frase,
        letra,
        426,
        2 if clasico else 3
    )

    for i, fila in enumerate(
        filas
    ):

        dibujo.text(
            (
                ancho // 2,
                83 + i * (tamano + 7)
            ),

            fila,

            font=letra,

            fill="white",

            anchor="mm"
        )

    centro_y = (
        190
        if clasico
        else 270
    )

    color = (
        97,
        223,
        244,
        255
    )

    # ======================================
    # MÉTODO CIENTÍFICO
    # ======================================

    if categoria == "metodo":

        pasos = (
            "OBSERVAR",
            "PROBAR",
            "REVISAR"
        )

        for i, paso in enumerate(
            pasos
        ):

            cx = (
                107 + i * 132
            )

            dibujo.rounded_rectangle(
                (
                    cx - 58,
                    centro_y - 23,
                    cx + 58,
                    centro_y + 23
                ),

                radius=9,

                outline=color,

                fill=(18, 53, 73, 255),

                width=2
            )

            dibujo.text(
                (
                    cx,
                    centro_y
                ),

                paso,

                font=fuente(13),

                anchor="mm",

                fill="white"
            )

    # ======================================
    # ESPACIO
    # ======================================

    elif categoria == "espacio":

        dibujo.ellipse(
            (
                155,
                centro_y - 42,
                325,
                centro_y + 42
            ),

            outline=color,

            width=3
        )

        dibujo.ellipse(
            (
                219,
                centro_y - 22,
                261,
                centro_y + 20
            ),

            fill=(251, 192, 102, 255)
        )

    # ======================================
    # BIOLOGÍA
    # ======================================

    elif categoria == "biologia":

        puntos = []

        for i in range(42):

            y = (
                centro_y - 46
                + i * 2.2
            )

            x = (
                240
                + math.sin(i * 0.37) * 50
            )

            puntos.append(
                (
                    int(x),
                    int(y)
                )
            )

        dibujo.line(
            puntos,

            fill=color,

            width=4
        )

    # ======================================
    # TECNOLOGÍA
    # ======================================

    elif categoria == "tecnologia":

        dibujo.rounded_rectangle(
            (
                192,
                centro_y - 47,
                288,
                centro_y + 47
            ),

            radius=12,

            outline=color,

            width=4
        )

    # ======================================
    # OTRAS CATEGORÍAS
    # ======================================

    else:

        puntos = []

        for i in range(90):

            x = (
                126 + i * 2.6
            )

            y = (
                centro_y
                + 25 * math.sin(i * 0.18)
            )

            puntos.append(
                (
                    int(x),
                    int(y)
                )
            )

        dibujo.line(
            puntos,

            fill=color,

            width=4
        )

    imagen.save(
        destino
    )


# =====================================================
# COMPROBAR MP4
# =====================================================

def info_mp4(ruta):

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

        timeout=30,

        check=True
    )

    datos = json.loads(
        respuesta.stdout
    )

    pistas = datos.get(
        "streams",
        []
    )

    audio = any(
        p.get("codec_type") == "audio"
        for p in pistas
    )

    video = any(
        p.get("codec_type") == "video"
        and p.get("width") == 540
        and p.get("height") == 960
        for p in pistas
    )

    if not audio:

        raise RuntimeError(
            "El Short no contiene audio"
        )

    if not video:

        raise RuntimeError(
            "El Short no tiene vídeo 540x960"
        )

    return float(
        datos["format"]["duration"]
    )


# =====================================================
# APLICAR GANCHO VISUAL
# =====================================================

def aplicar_gancho():

    video = (
        RAIZ
        / "videos"
        / "short.mp4"
    )

    guion = (
        RAIZ
        / "guiones"
        / "guion.txt"
    )

    tema = (
        RAIZ
        / "guiones"
        / "tema_actual.txt"
    )

    formato = (
        RAIZ
        / "videos"
        / "formato_nebular.json"
    )

    for ruta in (
        video,
        guion,
        tema,
        formato
    ):

        if not ruta.is_file():

            raise FileNotFoundError(
                str(ruta)
            )

    duracion = info_mp4(
        video
    )

    texto = guion.read_text(
        encoding="utf-8"
    ).strip()

    titulo = tema.read_text(
        encoding="utf-8"
    ).strip()

    metadata_formato = json.loads(
        formato.read_text(
            encoding="utf-8"
        )
    )

    clasico = str(
        metadata_formato.get(
            "formato",
            "cientifico"
        )
    ).startswith(
        "clasico"
    )

    frase = primera_frase(
        texto
    )

    categoria = categoria_visual(
        frase + " " + titulo
    )

    segundos = min(
        2.4,
        max(
            1.3,
            duracion * 0.16
        )
    )

    # ======================================
    # ARCHIVOS TEMPORALES
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="gancho_nebular_",
        dir=video.parent
    ) as temporal:

        trabajo = Path(
            temporal
        )

        png = (
            trabajo / "panel.png"
        )

        salida = (
            trabajo / "short_final.mp4"
        )

        crear_panel(
            frase,
            categoria,
            clasico,
            png
        )

        y = (
            73
            if clasico
            else 185
        )

        inicio_fundido = max(
            0.5,
            segundos - 0.36
        )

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
        # FFMPEG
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
            f"{duracion:.3f}",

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

        if resultado.returncode:

            raise RuntimeError(
                "Fallo al insertar el gancho: "
                + resultado.stderr[-500:]
            )

        # ======================================
        # COMPROBAR RESULTADO
        # ======================================

        nueva_duracion = info_mp4(
            salida
        )

        if abs(
            nueva_duracion - duracion
        ) > 0.3:

            raise RuntimeError(
                "El gancho ha cambiado la duración"
            )

        os.replace(
            salida,
            video
        )

    return {
        "aplicado": True,

        "texto": frase,

        "categoria": categoria,

        "duracion_real_s": round(
            segundos,
            3
        ),

        "formato": (
            "clasico"
            if clasico
            else "cientifico"
        )
    }


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--tipo",

        required=True,

        choices=(
            "short",
            "largo"
        )
    )

    args = parser.parse_args()

    tipo = args.tipo

    # ======================================
    # PROTEGER EL CANAL
    # ======================================

    if os.getenv(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "Este script solo puede utilizarse "
            "en Dato Nebular"
        )

    # ======================================
    # EJECUTAR GENERADOR BASE
    # ======================================

    if base is None:

        aviso = (
            "No existe "
            "insertar_clips_nebular_base.py. "
            "Clips, fotografías y animaciones "
            "adicionales OMITIDOS; "
            "se conserva el vídeo base."
        )

        actualizar_informe(
            tipo,

            aviso,

            {
                "estado_insercion": "sin_base"
            }
        )

        print(
            "AVISO:",
            aviso,
            flush=True
        )

    else:

        activar_extension()

        base.main()

        actualizar_informe(
            tipo,

            cambios={
                "estado_insercion": (
                    "modulo_base_ejecutado"
                )
            }
        )

    # ======================================
    # GANCHO VISUAL PARA SHORTS
    # ======================================

    if tipo == "short":

        try:

            metadata = aplicar_gancho()

            actualizar_informe(
                tipo,

                cambios={
                    "gancho_fase24": metadata
                }
            )

            print(
                "Gancho visual aplicado",
                flush=True
            )

        except (
            OSError,
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            actualizar_informe(
                tipo,

                aviso=(
                    "No se pudo aplicar "
                    "el gancho: "
                    + str(error)[:250]
                ),

                cambios={
                    "gancho_fase24": {
                        "aplicado": False,

                        "error": str(error)[:250]
                    }
                }
            )

            print(
                "AVISO: gancho no aplicado:",
                error,
                flush=True
            )

    # ======================================
    # CONFIRMAR INFORME
    # ======================================

    print(
        "Informe de recursos:",
        ruta_informe(tipo),
        flush=True
    )


if __name__ == "__main__":
    main()
