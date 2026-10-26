"""
Dato Nebular - montaje de documentales largos (16:9, 1280x720).

Entradas:
  videos_largos/trabajo/plan_visual.json
  videos_largos/trabajo/audio/narracion.wav
  videos_largos/trabajo/audio/timeline.json
  videos_largos/trabajo/imagenes/*.jpg

Salidas:
  videos_largos/trabajo/documental.mp4
  videos_largos/trabajo/montaje.json
  videos_largos/trabajo/control_calidad.json (actualizado)

Sin internet, sin musica externa, sin minijuegos y sin publicaciones.
Necesita FFmpeg + FFprobe (sudo apt-get install ffmpeg).
"""

import json
import math
import os
import shutil
import subprocess
import tempfile
import wave
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent
TRABAJO = RAIZ / "videos_largos" / "trabajo"
PLAN = TRABAJO / "plan_visual.json"
TIMELINE = TRABAJO / "audio" / "timeline.json"
VOZ = TRABAJO / "audio" / "narracion.wav"
IMAGENES = TRABAJO / "imagenes"
CONTROL = TRABAJO / "control_calidad.json"
SALIDA = TRABAJO / "documental.mp4"
REPORTE = TRABAJO / "montaje.json"

ANCHO, ALTO = 1280, 720
FPS = 24
MIN_DURACION, MAX_DURACION = 600, 900

# Equilibrio entre calidad y minutos de GitHub.
PRESET_X264 = "veryfast"
CRF = 23

FUNDIDO = 0.22
FUNDIDO_FINAL = 0.65


# ==========================================
# LEER JSON
# ==========================================

def cargar_json(ruta):

    if not ruta.is_file():
        raise FileNotFoundError(
            f"No existe: {ruta}"
        )

    return json.loads(
        ruta.read_text(encoding="utf-8")
    )


# ==========================================
# EJECUTAR FFmpeg / FFprobe
# ==========================================

def ejecutar(comando, descripcion, carpeta=None):

    resultado = subprocess.run(
        comando,
        cwd=carpeta or RAIZ,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )

    if resultado.returncode:

        raise RuntimeError(
            f"{descripcion} fallo "
            f"(codigo {resultado.returncode}):\n"
            + resultado.stderr[-2600:]
        )

    return resultado.stdout


# ==========================================
# DURACION REAL DEL AUDIO
# ==========================================

def segundos_audio(ruta):

    with wave.open(
        str(ruta),
        "rb"
    ) as entrada:

        if (
            entrada.getnframes() <= 0
            or entrada.getframerate() <= 0
        ):

            raise ValueError(
                "La narracion esta vacia"
            )

        return (
            entrada.getnframes()
            / entrada.getframerate()
        )


# ==========================================
# VALIDAR ENTRADAS
# ==========================================

def validar_entradas():

    for herramienta in (
        "ffmpeg",
        "ffprobe"
    ):

        if shutil.which(herramienta) is None:

            raise RuntimeError(
                f"No se encuentra {herramienta}. "
                "Instala ffmpeg."
            )

    if not VOZ.is_file():

        raise FileNotFoundError(
            "Primero genera "
            "audio/narracion.wav"
        )

    plan = cargar_json(PLAN)
    timeline = cargar_json(TIMELINE)

    escenas = plan.get(
        "escenas",
        []
    )

    if (
        not isinstance(escenas, list)
        or not escenas
    ):

        raise ValueError(
            "plan_visual.json "
            "no contiene escenas"
        )

    if (
        plan.get("formato") != "16:9"
        or plan.get("resolucion")
        != [ANCHO, ALTO]
    ):

        raise ValueError(
            "El plan visual debe ser "
            "16:9 y 1280x720"
        )

    duracion = segundos_audio(VOZ)

    if not (
        MIN_DURACION
        <= duracion
        <= MAX_DURACION
    ):

        raise ValueError(
            "Audio fuera de 10-15 minutos: "
            f"{duracion:.2f} s"
        )

    # ======================================
    # COMPROBAR DURACIONES
    # ======================================

    for nombre, valor in (
        (
            "plan visual",
            plan.get(
                "duracion_total_segundos"
            )
        ),
        (
            "timeline",
            timeline.get(
                "duracion_total_segundos"
            )
        ),
    ):

        if (
            valor is None
            or abs(
                float(valor) - duracion
            ) > 0.12
        ):

            raise ValueError(
                f"La duracion de {nombre} "
                "no coincide con el WAV"
            )

    # ======================================
    # VALIDAR ESCENAS
    # ======================================

    raiz_imagenes = IMAGENES.resolve(
        strict=True
    )

    fin_previo = 0.0
    final_encontrada = False
    normalizadas = []

    for n, escena in enumerate(
        escenas
    ):

        inicio = float(
            escena["inicio"]
        )

        fin = float(
            escena["fin"]
        )

        if not all(
            map(
                math.isfinite,
                (inicio, fin)
            )
        ):

            raise ValueError(
                f"Tiempo no valido en escena {n}"
            )

        if (
            fin <= inicio
            or abs(
                inicio - fin_previo
            ) > 0.15
        ):

            raise ValueError(
                "Hueco o solapamiento "
                f"visual en escena {n}"
            )

        if fin > duracion + 0.15:

            raise ValueError(
                f"Escena {n} supera "
                "la duracion del audio"
            )

        nombre = escena.get(
            "archivo"
        )

        if not isinstance(
            nombre,
            str
        ):

            raise ValueError(
                f"Escena {n}: "
                "archivo no valido"
            )

        imagen = (
            TRABAJO / nombre
        ).resolve(
            strict=True
        )

        if not imagen.is_relative_to(
            raiz_imagenes
        ):

            raise ValueError(
                f"Escena {n}: imagen "
                "fuera de la carpeta permitida"
            )

        if imagen.suffix.lower() not in (
            ".jpg",
            ".jpeg",
            ".png",
            ".webp"
        ):

            raise ValueError(
                f"Escena {n}: "
                "formato no permitido"
            )

        with Image.open(
            imagen
        ) as foto:

            if (
                foto.width != ANCHO
                or foto.height != ALTO
            ):

                raise ValueError(
                    f"Escena {n}: "
                    "imagen que no es 1280x720"
                )

        tipo = escena.get(
            "tipo"
        )

        if tipo not in (
            "contenido",
            "pantalla_final"
        ):

            raise ValueError(
                f"Escena {n}: "
                "tipo desconocido"
            )

        if final_encontrada:

            raise ValueError(
                "Hay escenas despues "
                "de la pantalla final"
            )

        if tipo == "pantalla_final":

            if n != len(escenas) - 1:

                raise ValueError(
                    "La pantalla final debe "
                    "ser la ultima escena"
                )

            if not (
                15.0 <= fin - inicio <= 20.1
            ):

                raise ValueError(
                    "La pantalla final debe "
                    "durar 15-20 segundos"
                )

            final_encontrada = True

        normalizadas.append({
            **escena,
            "inicio": inicio,
            "fin": fin,
            "_ruta": imagen,
        })

        fin_previo = fin

    if not final_encontrada:

        raise ValueError(
            "Falta la escena "
            "de pantalla final"
        )

    if abs(
        fin_previo - duracion
    ) > 0.15:

        raise ValueError(
            "El video no cubre "
            "toda la narracion"
        )

    return normalizadas, duracion


# ==========================================
# UNIR ESCENAS DEMASIADO CORTAS
# ==========================================

def fusionar_microescenas(escenas):

    """
    Evita segmentos de cero fotogramas
    al redondear escenas muy cortas.
    """

    resultado = []

    for escena in escenas:

        fotogramas = (
            round(
                escena["fin"] * FPS
            )
            - round(
                escena["inicio"] * FPS
            )
        )

        if fotogramas <= 0:

            if (
                resultado
                and resultado[-1]["seccion"]
                == escena["seccion"]
                and resultado[-1]["tipo"]
                == escena["tipo"]
            ):

                resultado[-1]["fin"] = (
                    escena["fin"]
                )

                continue

            raise ValueError(
                "Una escena independiente "
                "dura menos de un fotograma"
            )

        resultado.append(
            escena.copy()
        )

    return resultado


# ==========================================
# TIPOGRAFIA
# ==========================================

def tipografia(tamano):

    opciones = (

        "/usr/share/fonts/truetype/"
        "dejavu/DejaVuSans-Bold.ttf",

        "/usr/share/fonts/truetype/"
        "liberation2/LiberationSans-Bold.ttf",

    )

    for opcion in opciones:

        if Path(opcion).exists():

            return ImageFont.truetype(
                opcion,
                tamano
            )

    return ImageFont.load_default()


# ==========================================
# CREAR PANTALLA FINAL
# ==========================================

def crear_final_limpio(
    origen,
    destino
):

    """
    Texto a la izquierda.
    Espacio libre a la derecha para
    elementos de YouTube Studio.
    """

    with Image.open(
        origen
    ) as foto:

        fondo = foto.convert(
            "RGB"
        ).resize(
            (ANCHO, ALTO)
        )

    capa = Image.new(
        "RGBA",
        (ANCHO, ALTO),
        (5, 12, 28, 207)
    )

    dibujo = ImageDraw.Draw(
        capa
    )

    dibujo.rounded_rectangle(
        (52, 140, 565, 555),
        radius=26,
        fill=(5, 14, 32, 218)
    )

    dibujo.rectangle(
        (76, 199, 84, 477),
        fill=(51, 204, 241, 255)
    )

    dibujo.text(
        (110, 209),
        "DATO NEBULAR",
        font=tipografia(43),
        fill="white"
    )

    dibujo.text(
        (110, 298),
        "LA CIENCIA CONTINUA",
        font=tipografia(24),
        fill=(104, 221, 251)
    )

    dibujo.text(
        (110, 367),
        "SUSCRIBETE Y",
        font=tipografia(30),
        fill="white"
    )

    dibujo.text(
        (110, 410),
        "SIGUE EXPLORANDO",
        font=tipografia(30),
        fill="white"
    )

    # No se dibujan botones falsos.
    # La zona derecha queda disponible
    # para los elementos interactivos.

    fondo = Image.alpha_composite(
        fondo.convert("RGBA"),
        capa
    ).convert(
        "RGB"
    )

    fondo.save(
        destino,
        quality=91,
        optimize=True
    )


# ==========================================
# MOVIMIENTOS DE CAMARA
# ==========================================

def filtro_movimiento(
    tipo,
    frames,
    especial=False
):

    ultimo = max(
        1,
        frames - 1
    )

    progreso = (
        f"(on/{ultimo})"
    )

    # ======================================
    # IMAGEN SIN MOVIMIENTO
    # ======================================

    if (
        especial
        or tipo == "fijo"
    ):

        return (
            f"fps={FPS},"
            f"scale={ANCHO}:{ALTO}:"
            "flags=bicubic,"
            "format=yuv420p"
        )

    # ======================================
    # ZOOM DE ENTRADA
    # ======================================

    if tipo == "zoom_entrada":

        z = (
            f"1.025+0.065*{progreso}"
        )

        x = (
            "(iw-iw/zoom)/2"
        )

    # ======================================
    # ZOOM DE SALIDA
    # ======================================

    elif tipo == "zoom_salida":

        z = (
            f"1.09-0.065*{progreso}"
        )

        x = (
            "(iw-iw/zoom)/2"
        )

    # ======================================
    # MOVIMIENTO HACIA LA DERECHA
    # ======================================

    elif tipo == "paneo_derecha":

        z = "1.11"

        x = (
            f"(iw-iw/zoom)*{progreso}"
        )

    # ======================================
    # MOVIMIENTO HACIA LA IZQUIERDA
    # ======================================

    elif tipo == "paneo_izquierda":

        z = "1.11"

        x = (
            "(iw-iw/zoom)*"
            f"(1-{progreso})"
        )

    else:

        raise ValueError(
            "Movimiento desconocido: "
            f"{tipo}"
        )

    y = (
        "(ih-ih/zoom)/2"
    )

    # ======================================
    # FILTRO FFmpeg
    # ======================================

    return (
        "scale=1600:900:flags=bicubic,"
        f"zoompan=z='{z}':"
        f"x='{x}':"
        f"y='{y}':"
        f"d=1:s={ANCHO}x{ALTO}:"
        f"fps={FPS},"
        "format=yuv420p"
    )


# ==========================================
# GENERAR UNA ESCENA
# ==========================================

def crear_segmento(
    escena,
    indice,
    anterior,
    siguiente,
    frames,
    carpeta,
    final_limpio
):

    es_final = (
        escena["tipo"]
        == "pantalla_final"
    )

    origen = (
        final_limpio
        if es_final
        else escena["_ruta"]
    )

    duracion = (
        frames / FPS
    )

    filtros = [
        filtro_movimiento(
            escena.get(
                "movimiento",
                "fijo"
            ),
            frames,
            es_final
        )
    ]

    # ======================================
    # DETECTAR CAMBIO DE CAPITULO
    # ======================================

    empieza_capitulo = (
        indice == 0
        or anterior["seccion"]
        != escena["seccion"]
        or es_final
    )

    termina_capitulo = (
        siguiente is None
        or siguiente["seccion"]
        != escena["seccion"]
        or siguiente["tipo"]
        == "pantalla_final"
    )

    # ======================================
    # FUNDIDO DE ENTRADA
    # ======================================

    if empieza_capitulo:

        filtros.append(
            "fade=t=in:st=0:"
            f"d={min(FUNDIDO, duracion / 3):.3f}"
        )

    # ======================================
    # FUNDIDO DE SALIDA
    # ======================================

    if termina_capitulo:

        tiempo = min(
            (
                FUNDIDO_FINAL
                if siguiente is None
                else FUNDIDO
            ),
            duracion / 3
        )

        filtros.append(
            "fade=t=out:"
            f"st={max(0, duracion - tiempo):.3f}:"
            f"d={tiempo:.3f}"
        )

    salida = (
        carpeta
        / f"segmento_{indice:04d}.mp4"
    )

    # ======================================
    # RENDERIZAR ESCENA
    # ======================================

    ejecutar(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",

            "-loop",
            "1",

            "-framerate",
            str(FPS),

            "-i",
            str(origen),

            "-vf",
            ",".join(filtros),

            "-frames:v",
            str(frames),

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            PRESET_X264,

            "-crf",
            str(CRF),

            "-pix_fmt",
            "yuv420p",

            "-r",
            str(FPS),

            "-g",
            str(FPS * 2),

            "-movflags",
            "+faststart",

            str(salida),
        ],
        f"Escena {indice + 1}",
        carpeta
    )

    return salida


# ==========================================
# VERIFICAR VIDEO FINAL
# ==========================================

def comprobar_video(
    ruta,
    duracion_audio
):

    datos = json.loads(
        ejecutar(
            [
                "ffprobe",
                "-v",
                "error",

                "-show_entries",
                (
                    "format=duration:"
                    "stream=index,codec_type,"
                    "codec_name,width,height"
                ),

                "-of",
                "json",

                str(ruta),
            ],
            "Verificacion ffprobe"
        )
    )

    streams = datos.get(
        "streams",
        []
    )

    videos = [
        s for s in streams
        if s.get("codec_type") == "video"
    ]

    audios = [
        s for s in streams
        if s.get("codec_type") == "audio"
    ]

    if (
        len(videos) != 1
        or len(audios) != 1
    ):

        raise RuntimeError(
            "El documental debe tener "
            "una pista de video y una de audio"
        )

    video = videos[0]

    if (
        video.get("codec_name") != "h264"
        or (
            video.get("width"),
            video.get("height")
        ) != (ANCHO, ALTO)
    ):

        raise RuntimeError(
            "El video final no es "
            "H.264 a 1280x720"
        )

    if audios[0].get(
        "codec_name"
    ) != "aac":

        raise RuntimeError(
            "La narracion final "
            "no utiliza AAC"
        )

    segundos = float(
        datos["format"]["duration"]
    )

    # ======================================
    # COMPROBAR SINCRONIZACION
    # ======================================

    if abs(
        segundos - duracion_audio
    ) > 0.5:

        raise RuntimeError(
            "Desfase de audio y video: "
            f"{segundos:.3f}s "
            f"vs {duracion_audio:.3f}s"
        )

    return segundos


# ==========================================
# GUARDAR JSON
# ==========================================

def guardar_json(
    ruta,
    datos
):

    temporal = ruta.with_suffix(
        ruta.suffix + ".tmp"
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
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    # ======================================
    # CARGAR NARRACION Y ESCENAS
    # ======================================

    escenas, duracion = (
        validar_entradas()
    )

    escenas = fusionar_microescenas(
        escenas
    )

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    print(
        "Dato Nebular: "
        f"{len(escenas)} escenas; "
        f"narracion {duracion / 60:.2f} min.",
        flush=True
    )

    # ======================================
    # CARPETA TEMPORAL
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="montaje_largo_",
        dir=TRABAJO
    ) as temporal:

        carpeta = Path(
            temporal
        )

        # ==================================
        # PREPARAR PANTALLA FINAL
        # ==================================

        final_limpio = (
            carpeta
            / "pantalla_final_limpia.jpg"
        )

        crear_final_limpio(
            escenas[-1]["_ruta"],
            final_limpio
        )

        segmentos = []

        fotogramas_previos = 0

        # ==================================
        # MONTAR TODAS LAS ESCENAS
        # ==================================

        for indice, escena in enumerate(
            escenas
        ):

            hasta = round(
                escena["fin"] * FPS
            )

            frames = (
                hasta - fotogramas_previos
            )

            if frames <= 0:

                raise ValueError(
                    f"La escena {indice + 1} "
                    "dura menos de un fotograma"
                )

            anterior = (
                escenas[indice - 1]
                if indice
                else None
            )

            siguiente = (
                escenas[indice + 1]
                if indice + 1 < len(escenas)
                else None
            )

            segmento = crear_segmento(
                escena,
                indice,
                anterior,
                siguiente,
                frames,
                carpeta,
                final_limpio
            )

            segmentos.append(
                segmento
            )

            fotogramas_previos = hasta

            if (
                indice % 10 == 0
                or indice == len(escenas) - 1
            ):

                print(
                    f"Montadas {indice + 1}/"
                    f"{len(escenas)} escenas",
                    flush=True
                )

        # ==================================
        # CREAR LISTA DE CONCATENACION
        # ==================================

        lista = (
            carpeta
            / "concatenacion.txt"
        )

        lista.write_text(
            "".join(
                f"file '{ruta.name}'\n"
                for ruta in segmentos
            ),
            encoding="utf-8"
        )

        video_mudo = (
            carpeta
            / "video_mudo.mp4"
        )

        # ==================================
        # UNIR ESCENAS SIN RECODIFICAR
        # ==================================

        ejecutar(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-nostdin",
                "-y",

                "-f",
                "concat",

                "-safe",
                "0",

                "-i",
                str(lista),

                "-map",
                "0:v:0",

                "-c:v",
                "copy",

                "-an",

                str(video_mudo),
            ],
            "Union de escenas",
            carpeta
        )

        # ==================================
        # AÑADIR NARRACION
        # ==================================

        video_temporal = (
            carpeta
            / "documental.mp4"
        )

        ejecutar(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-nostdin",
                "-y",

                "-i",
                str(video_mudo),

                "-i",
                str(VOZ),

                "-map",
                "0:v:0",

                "-map",
                "1:a:0",

                "-c:v",
                "copy",

                "-c:a",
                "aac",

                "-ar",
                "48000",

                "-ac",
                "2",

                "-b:a",
                "160k",

                "-movflags",
                "+faststart",

                str(video_temporal),
            ],
            "Union de video y narracion",
            carpeta
        )

        # ==================================
        # VERIFICAR ARCHIVO
        # ==================================

        duracion_mp4 = comprobar_video(
            video_temporal,
            duracion
        )

        # ==================================
        # GUARDAR DOCUMENTAL
        # ==================================

        os.replace(
            video_temporal,
            SALIDA
        )

    # ======================================
    # INFORME DEL MONTAJE
    # ======================================

    reporte = {

        "canal": "dato_nebular",

        "tipo": "documental_largo",

        "archivo": str(
            SALIDA.relative_to(RAIZ)
        ),

        "resolucion": [
            ANCHO,
            ALTO
        ],

        "fps": FPS,

        "duracion_narracion_segundos": round(
            duracion,
            3
        ),

        "duracion_video_segundos": round(
            duracion_mp4,
            3
        ),

        "numero_escenas": len(
            escenas
        ),

        "escena_final_inicio_segundos": (
            escenas[-1]["inicio"]
        ),

        "tarjeta_final_interactiva": False,

        "pendiente": [

            "Verificar visuales "
            "y exactitud cientifica",

            "Revisar creditos de imagenes "
            "y licencias",

            "Crear titulo, miniatura "
            "y descripcion",

            "Anadir pantallas finales "
            "interactivas desde YouTube Studio",

            "Subir de forma privada "
            "y revisar antes de publicar",

        ],

        "creado_utc": (
            datetime.now(
                timezone.utc
            ).isoformat()
        ),

    }

    guardar_json(
        REPORTE,
        reporte
    )

    # ======================================
    # ACTUALIZAR CONTROL DE CALIDAD
    # ======================================

    control = (
        cargar_json(CONTROL)
        if CONTROL.is_file()
        else {}
    )

    if not isinstance(
        control,
        dict
    ):

        control = {}

    control.update({

        "montaje_generado": True,

        "archivo_video": reporte[
            "archivo"
        ],

        "duracion_video_segundos": reporte[
            "duracion_video_segundos"
        ],

        "revision_manual_obligatoria": True,

        "estado": (
            "video_montado_pendiente_"
            "presentacion_y_revision"
        ),

    })

    guardar_json(
        CONTROL,
        control
    )

    # ======================================
    # RESULTADO FINAL
    # ======================================

    print(
        "VIDEO MONTADO:",
        SALIDA.relative_to(RAIZ),
        flush=True
    )

    print(
        f"Duracion: "
        f"{duracion_mp4 / 60:.2f} minutos | "
        f"{len(escenas)} escenas",
        flush=True
    )

    print(
        "NO se ha subido a "
        "YouTube ni a Instagram.",
        flush=True
    )


if __name__ == "__main__":
    main()
