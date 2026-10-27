"""Fase 17: fotografías por frase + clips reales + esquemas animados.

Integra las Fases 14-16 y añade fotos Wikimedia verificadas por concepto.

IMPORTANTE: tiempos estimados por longitud de frase; NO hay reconocimiento
preciso del audio ni alineación palabra por palabra.

MODO SHORT: después de generar_video_nebular.py y antes del control de calidad.
MODO LARGO: después de generar_presentacion_larga.py y antes de revisar_presentacion_larga_nebular.py.

- No modifica la narración ni utiliza sonido de los clips.
- Alterna clips reales, fotos con zoom suave y esquemas científicos.
- Solo inserta fotos cuya descripción/archivo coincida con un concepto reconocido.
- No sustituye las fotografías si no encuentra un recurso visual pertinente.
- Mantiene el minijuego/subtítulos de Shorts y la pantalla final de largos.
- Pexels opcional: PEXELS_API_KEY (gratuita). Wikimedia no requiere clave.
- Se guardan créditos, URLs, procedencia, marcas y un informe revisable.
"""

import argparse
import html
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import urllib.parse
import urllib.request

from datetime import datetime, timezone
from pathlib import Path

from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageOps,
    UnidentifiedImageError,
)


# ===============================================================
# CONFIGURACIÓN GENERAL
# ===============================================================

BASE = Path(__file__).resolve().parent

MAX_DESC = 4900
MAX_BYTES = 26_000_000
MAX_CANDIDATOS = 12

AGENTE = os.getenv(
    "COMMONS_USER_AGENT",
    "DatoNebular/17.0 (divulgacion cientifica; https://github.com/Xavipefo/youtube-automatico)",
)


# ===============================================================
# CATEGORÍAS CIENTÍFICAS
# ===============================================================

CATEGORIAS = (
    (
        "agujero negro",
        "black hole astronomy",
        ("black hole", "m87"),
    ),
    (
        "galaxia",
        "galaxy astronomy",
        ("galaxy", "andromeda"),
    ),
    (
        "via lactea",
        "milky way night sky",
        ("milky way",),
    ),
    (
        "nebulosa",
        "nebula astronomy",
        ("nebula",),
    ),
    (
        "exoplaneta",
        "exoplanet astronomy animation",
        ("exoplanet",),
    ),
    (
        "jupiter",
        "jupiter planet",
        ("jupiter",),
    ),
    (
        "saturno",
        "saturn planet",
        ("saturn",),
    ),
    (
        "marte",
        "mars planet",
        ("mars",),
    ),
    (
        "luna",
        "moon lunar surface",
        ("moon", "lunar"),
    ),
    (
        "sol",
        "sun solar surface",
        ("sun", "solar"),
    ),
    (
        "estrella",
        "stars night sky",
        ("stars", "star"),
    ),
    (
        "cohete",
        "rocket launch",
        ("rocket", "launch"),
    ),
    (
        "voyager",
        "voyager spacecraft",
        ("voyager",),
    ),
    (
        "telescopio",
        "telescope astronomy",
        ("telescope",),
    ),
    (
        "aurora",
        "aurora borealis timelapse",
        ("aurora",),
    ),
    (
        "cerebro",
        "brain neuroscience",
        ("brain",),
    ),
    (
        "neurona",
        "neuron microscopic",
        ("neuron",),
    ),
    (
        "corazon",
        "human heart beating",
        ("heart",),
    ),
    (
        "adn",
        "DNA molecule",
        ("dna",),
    ),
    (
        "bacteria",
        "bacteria microscope",
        ("bacteria",),
    ),
    (
        "celula",
        "cell microscopy",
        ("cell",),
    ),
    (
        "virus",
        "virus microscope",
        ("virus", "virion"),
    ),
    (
        "volcan",
        "volcano eruption",
        ("volcano",),
    ),
    (
        "terremoto",
        "earthquake seismograph",
        ("earthquake", "seismograph"),
    ),
    (
        "tornado",
        "tornado storm",
        ("tornado",),
    ),
    (
        "huracan",
        "hurricane satellite",
        ("hurricane",),
    ),
    (
        "oceano",
        "ocean underwater",
        ("ocean", "underwater"),
    ),
    (
        "abismo",
        "deep ocean creatures",
        ("ocean", "deep sea"),
    ),
    (
        "profundo",
        "deep sea underwater",
        ("deep sea", "underwater"),
    ),
    (
        "coral",
        "coral reef underwater",
        ("coral",),
    ),
    (
        "pulpo",
        "octopus underwater",
        ("octopus",),
    ),
    (
        "tiburon",
        "shark swimming underwater",
        ("shark",),
    ),
    (
        "abeja",
        "bee flower pollination",
        ("bee",),
    ),
    (
        "hormiga",
        "ants insect macro",
        ("ant", "ants"),
    ),
    (
        "glaciar",
        "glacier ice",
        ("glacier",),
    ),
    (
        "robot",
        "robot industrial arm",
        ("robot",),
    ),
    (
        "microprocesador",
        "computer microchip",
        ("microchip", "chip"),
    ),
    (
        "inteligencia artificial",
        "computer artificial intelligence",
        ("artificial intelligence",),
    ),
    (
        "superconductor",
        "superconductor levitation",
        ("superconduct", "levitation"),
    ),
    (
        "magnet",
        "magnetic levitation",
        ("magnet",),
    ),
)


# ===============================================================
# NORMALIZAR TEXTO
# ===============================================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold(),
    )

    texto = "".join(
        c
        for c in texto
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        texto,
    ).strip()


def limpiar_html(texto):

    return re.sub(
        r"\s+",
        " ",
        html.unescape(
            re.sub(
                r"<[^>]*>",
                " ",
                texto or "",
            )
        ),
    ).strip()


# ===============================================================
# CONSULTAS HTTP
# ===============================================================

def consultar_json(url, headers=None):

    cab = {
        "User-Agent": AGENTE,
        "Accept": "application/json",
    }

    if headers:
        cab.update(headers)

    solicitud = urllib.request.Request(
        url,
        headers=cab,
    )

    with urllib.request.urlopen(
        solicitud,
        timeout=18,
    ) as respuesta:

        return json.loads(
            respuesta.read(
                1_800_000
            ).decode("utf-8")
        )


# ===============================================================
# SEGURIDAD DE URL
# ===============================================================

def url_segura(url, origen):

    try:
        parsed = urllib.parse.urlsplit(url)

    except ValueError:
        return False

    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
    ):
        return False

    host = (
        parsed.hostname or ""
    ).lower()

    if origen == "commons":
        return host == "upload.wikimedia.org"

    if origen == "pexels":
        return host == "videos.pexels.com"

    return False


# ===============================================================
# LICENCIAS
# ===============================================================

def licencia_comercial(nombre):

    clave = normalizar(
        nombre
    ).replace(" ", "")

    if clave in (
        "cc0",
        "cc01.0",
        "publicdomain",
        "pd",
        "pdold",
        "pdus",
    ):
        return "libre"

    if clave.startswith("ccby") and not any(
        x in clave
        for x in ("sa", "nd", "nc")
    ):
        return "atribucion"

    return None


# ===============================================================
# RECONOCIMIENTO DE CONCEPTOS
# ===============================================================

def contiene_concepto(texto, concepto):

    palabras = normalizar(
        texto
    ).split()

    objetivo = normalizar(
        concepto
    ).split()

    if not objetivo:
        return False

    for i in range(
        len(palabras) - len(objetivo) + 1
    ):

        tramo = palabras[
            i:i + len(objetivo)
        ]

        if all(
            a == b
            or (
                len(a) >= 5
                and len(b) >= 5
                and a[:5] == b[:5]
            )
            for a, b in zip(
                tramo,
                objetivo,
            )
        ):
            return True

    return False


def consulta_especifica(texto):

    opciones = [
        c
        for c in CATEGORIAS
        if contiene_concepto(
            texto,
            c[0],
        )
    ]

    if not opciones:
        return None

    mejor = max(
        opciones,
        key=lambda c: len(c[0]),
    )

    return mejor[1], mejor[2]


# ===============================================================
# VÍDEOS DE WIKIMEDIA COMMONS
# ===============================================================

def fuentes_commons(consulta, terminos):

    parametros = {
        "action": "query",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": "filetype:video " + consulta,
        "gsrlimit": MAX_CANDIDATOS,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "format": "json",
        "formatversion": 2,
    }

    endpoint = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode(parametros)
    )

    try:
        respuesta = consultar_json(endpoint)

    except (
        OSError,
        ValueError,
        TimeoutError,
    ) as error:

        print(
            "Wikimedia no responde:",
            error,
            flush=True,
        )

        return []

    encontrados = []

    for pagina in respuesta.get(
        "query", {}
    ).get("pages", []):

        info = next(
            iter(
                pagina.get(
                    "imageinfo",
                    [],
                )
            ),
            None,
        )

        if not info or info.get("mime") not in (
            "video/webm",
            "video/ogg",
            "video/mpeg",
        ):
            continue

        titulo = pagina.get(
            "title",
            "",
        )

        clave = normalizar(titulo)

        if not any(
            normalizar(t) in clave
            for t in terminos
        ):
            continue

        if any(
            t in clave
            for t in (
                "logo",
                "interview",
                "politic",
                "speech",
                "advert",
            )
        ):
            continue

        if int(
            info.get(
                "size",
                MAX_BYTES + 1,
            )
        ) > MAX_BYTES:
            continue

        enlace = info.get(
            "url",
            "",
        )

        if not url_segura(
            enlace,
            "commons",
        ):
            continue

        meta = info.get(
            "extmetadata",
            {},
        )

        def campo(nombre):

            return limpiar_html(
                meta.get(
                    nombre,
                    {},
                ).get("value", "")
            )

        licencia = campo(
            "LicenseShortName"
        )

        tipo = licencia_comercial(
            licencia
        )

        autor = campo(
            "Artist"
        )

        pagina_fuente = info.get(
            "descriptionurl",
            "",
        )

        licencia_url = campo(
            "LicenseUrl"
        )

        if not tipo or (
            tipo == "atribucion"
            and (
                not autor
                or not licencia_url
                or not pagina_fuente
            )
        ):
            continue

        encontrados.append({
            "origen": "commons",
            "url_archivo": enlace,
            "fuente": pagina_fuente,
            "titulo": titulo,
            "autor": autor or "Wikimedia Commons",
            "licencia": licencia,
            "licencia_url": licencia_url,
            "requiere_atribucion": (
                tipo == "atribucion"
            ),
            "consulta": consulta,
        })

    return encontrados


# ===============================================================
# VÍDEOS DE PEXELS
# ===============================================================

def fuentes_pexels(consulta):

    clave = os.getenv(
        "PEXELS_API_KEY",
        "",
    ).strip()

    if not clave:
        return []

    url = (
        "https://api.pexels.com/v1/videos/search?"
        + urllib.parse.urlencode({
            "query": consulta,
            "per_page": 9,
        })
    )

    try:
        datos = consultar_json(
            url,
            {"Authorization": clave},
        )

    except (
        OSError,
        ValueError,
        TimeoutError,
    ) as error:

        print(
            "Pexels no responde:",
            error,
            flush=True,
        )

        return []

    salida = []

    for video in datos.get(
        "videos",
        [],
    ):

        if float(
            video.get("duration") or 0
        ) < 4.2:
            continue

        archivos = sorted(
            (
                v
                for v in video.get(
                    "video_files",
                    [],
                )
                if (
                    v.get("file_type") == "video/mp4"
                    and url_segura(
                        v.get("link", ""),
                        "pexels",
                    )
                    and 360 <= int(
                        v.get("height") or 0
                    ) <= 1080
                )
            ),
            key=lambda v: abs(
                int(
                    v.get("height") or 0
                ) - 720
            ),
        )

        if not archivos:
            continue

        autor = video.get(
            "user"
        ) or {}

        salida.append({
            "origen": "pexels",
            "url_archivo": archivos[0]["link"],
            "fuente": video.get("url", ""),
            "titulo": consulta,
            "autor": autor.get(
                "name",
                "Pexels",
            ),
            "licencia": "Pexels License",
            "licencia_url": (
                "https://www.pexels.com/license/"
            ),
            "requiere_atribucion": False,
            "consulta": consulta,
        })

    return salida


# ===============================================================
# DESCARGAR VÍDEOS
# ===============================================================

def descargar_video(asset, destino):

    url = asset[
        "url_archivo"
    ]

    origen = asset[
        "origen"
    ]

    if not url_segura(
        url,
        origen,
    ):
        raise ValueError(
            "Origen de descarga no permitido"
        )

    solicitud = urllib.request.Request(
        url,
        headers={
            "User-Agent": AGENTE,
        },
    )

    with urllib.request.urlopen(
        solicitud,
        timeout=25,
    ) as respuesta:

        if not url_segura(
            respuesta.geturl(),
            origen,
        ):
            raise ValueError(
                "Redirección a servidor no autorizado"
            )

        tamano = respuesta.headers.get(
            "Content-Length"
        )

        if (
            tamano
            and int(tamano) > MAX_BYTES
        ):
            raise ValueError(
                "Archivo demasiado grande"
            )

        total = 0

        with destino.open(
            "wb"
        ) as salida:

            while True:
                fragmento = respuesta.read(
                    256 * 1024
                )

                if not fragmento:
                    break

                total += len(fragmento)

                if total > MAX_BYTES:
                    raise ValueError(
                        "Se supera el límite de descarga"
                    )

                salida.write(fragmento)

    if total < 45_000:
        raise ValueError(
            "Clip descargado demasiado pequeño"
        )


# ===============================================================
# EJECUTAR FFMPEG
# ===============================================================

def ejecutar(
    comando,
    max_espera=240,
):

    resultado = subprocess.run(
        comando,
        text=True,
        capture_output=True,
        timeout=max_espera,
        check=False,
    )

    if resultado.returncode:
        raise RuntimeError(
            resultado.stderr[-1300:]
        )

    return resultado.stdout


# ===============================================================
# ANALIZAR VÍDEOS
# ===============================================================

def sondeo(ruta):

    return json.loads(
        ejecutar([
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            (
                "format=duration:"
                "stream=codec_type,width,height,r_frame_rate"
            ),
            "-of",
            "json",
            str(ruta),
        ], max_espera=35)
    )


def duracion_video(datos):

    return float(
        datos["format"]["duration"]
    )


def tiene_video(datos):

    return any(
        p.get("codec_type") == "video"
        for p in datos.get(
            "streams",
            [],
        )
    )


# ===============================================================
# OBTENER CLIPS DISPONIBLES
# ===============================================================

def obtener_candidatos(
    consulta,
    terminos,
):

    return (
        fuentes_pexels(consulta)
        + fuentes_commons(
            consulta,
            terminos,
        )
    )


# ===============================================================
# PREPARAR CLIP NORMALIZADO
# ===============================================================

def preparar_clip(
    asset,
    directorio,
    indice,
    segundos,
    width,
    height,
):

    extension = (
        ".mp4"
        if asset["origen"] == "pexels"
        else ".webm"
    )

    original = (
        directorio
        / f"descarga_{indice}{extension}"
    )

    normalizado = (
        directorio
        / f"clip_{indice}.mp4"
    )

    descargar_video(
        asset,
        original,
    )

    metadata = sondeo(
        original
    )

    if not tiene_video(
        metadata
    ):
        raise ValueError(
            "El recurso no contiene vídeo"
        )

    if duracion_video(
        metadata
    ) < segundos + 0.08:
        raise ValueError(
            "El vídeo es demasiado corto"
        )

    filtro = (
        f"fps=24,"
        f"scale={width}:{height}:"
        f"force_original_aspect_ratio=increase:"
        f"flags=lanczos,"
        f"crop={width}:{height},"
        f"setsar=1,"
        f"format=yuv420p"
    )

    ejecutar([
        "ffmpeg",
        "-nostdin",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(original),
        "-t",
        str(segundos + 0.15),
        "-vf",
        filtro,
        "-an",
        "-sn",
        "-dn",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "25",
        "-movflags",
        "+faststart",
        str(normalizado),
    ], max_espera=140)

    if (
        not normalizado.is_file()
        or normalizado.stat().st_size < 60_000
    ):
        raise ValueError(
            "El clip normalizado está vacío"
        )

    return normalizado


# ===============================================================
# FASE 16: ANÁLISIS DE FRASES
# ===============================================================

def frases_de_guion(texto):

    texto = re.sub(
        r"\s+",
        " ",
        str(texto),
    ).strip()

    if not texto:
        return []

    return [
        f.strip()
        for f in re.split(
            r"(?<=[.!?;:])\s+",
            texto,
        )
        if len(f.strip().split()) >= 2
    ] or [texto]


# ===============================================================
# ESTIMAR MARCAS DE TIEMPO
# ===============================================================

def frases_con_tiempos(
    texto,
    inicio,
    fin,
):

    frases = frases_de_guion(
        texto
    )

    if not frases or fin <= inicio:
        return []

    pesos = [
        max(
            1,
            len(f.split()),
        ) + (
            1.2
            if f[-1:] in ".!?;:"
            else 0
        )
        for f in frases
    ]

    total = sum(pesos)
    acumulado = 0.0
    salida = []

    for frase, peso in zip(
        frases,
        pesos,
    ):
        comienzo = (
            inicio
            + (fin - inicio)
            * acumulado
            / total
        )

        acumulado += peso

        termino = (
            inicio
            + (fin - inicio)
            * acumulado
            / total
        )

        salida.append({
            "frase": frase,
            "inicio_frase_estimado": comienzo,
            "fin_frase_estimado": termino,
        })

    return salida


# ===============================================================
# CREAR CANDIDATO VISUAL
# ===============================================================

def crear_candidato(
    frase,
    inicio,
    fin,
    duracion,
    ancho,
    alto,
    y,
    seccion,
    clase,
    criterio=None,
    esquema=None,
):

    segundos = min(
        duracion,
        max(
            0,
            fin - inicio - 0.18,
        ),
    )

    minimo = (
        2.0
        if clase == "clip"
        else 1.8
    )

    if segundos < minimo:
        return None

    comienzo = (
        inicio
        + min(
            0.35,
            (fin - inicio) * 0.12,
        )
    )

    comienzo = min(
        comienzo,
        fin - segundos - 0.08,
    )

    if comienzo < inicio - 0.01:
        return None

    dato = {
        "inicio": round(
            comienzo,
            3,
        ),
        "duracion": round(
            segundos,
            3,
        ),
        "width": ancho,
        "height": alto,
        "y": y,
        "seccion": seccion,
        "frase_narrada": frase[:350],
        "alineacion": (
            "estimada_por_extension_de_frases"
        ),
        "inicio_frase_estimado": round(
            inicio,
            3,
        ),
    }

    if clase == "clip":
        dato.update({
            "busqueda": criterio[0],
            "terminos": criterio[1],
        })

    else:
        dato["esquema"] = esquema

    return dato


# ===============================================================
# EVITAR SOLAPAMIENTOS
# ===============================================================

def sin_cruce(
    a,
    b,
    separacion=0.40,
):

    return (
        a["inicio"]
        + a["duracion"]
        + separacion
        <= b["inicio"]
        or b["inicio"]
        + b["duracion"]
        + separacion
        <= a["inicio"]
    )


# ===============================================================
# PLANIFICAR CLIPS PARA SHORTS
# ===============================================================

def planificar_semantico_short(
    duracion,
    guion,
    formato,
):

    if duracion < 8:
        return [], []

    clasico = formato.startswith(
        "clasico"
    )

    width = 540

    height = (
        240
        if clasico
        else 590
    )

    y = (
        70
        if clasico
        else 120
    )

    segmentos = frases_con_tiempos(
        guion,
        0.45,
        max(
            0.5,
            duracion - 0.45,
        ),
    )

    clips = []
    posibles_animaciones = []

    for item in segmentos:

        frase = item["frase"]

        inicio = item[
            "inicio_frase_estimado"
        ]

        fin = item[
            "fin_frase_estimado"
        ]

        criterio = consulta_especifica(
            frase
        )

        esquema = buscar_esquema(
            frase
        )

        if criterio and len(clips) < 2:

            candidato = crear_candidato(
                frase,
                inicio,
                fin,
                3.5,
                width,
                height,
                y,
                "short",
                "clip",
                criterio=criterio,
            )

            if candidato and all(
                sin_cruce(
                    candidato,
                    c,
                    0.8,
                )
                for c in clips
            ):
                clips.append(
                    candidato
                )

        if esquema:

            candidato = crear_candidato(
                frase,
                inicio,
                fin,
                3.2,
                width,
                height,
                y,
                "short",
                "animacion",
                esquema=esquema,
            )

            if candidato:
                posibles_animaciones.append(
                    candidato
                )

    independientes = [
        a
        for a in posibles_animaciones
        if all(
            sin_cruce(
                a,
                c,
                0.6,
            )
            for c in clips
        )
    ]

    animaciones = (
        independientes
        or posibles_animaciones
    )[:1]

    return clips, animaciones


# ===============================================================
# PLANIFICAR CLIPS PARA DOCUMENTALES
# ===============================================================

def planificar_semantico_largo(timeline):

    secciones = timeline.get(
        "secciones",
        [],
    )

    if len(secciones) != 9:
        raise ValueError(
            "El documental debe tener nueve secciones"
        )

    clips = []
    animaciones = []

    for capitulo in range(1, 8):

        seccion = secciones[
            capitulo
        ]

        texto = seccion.get(
            "texto",
            "",
        )

        if (
            not isinstance(texto, str)
            or not texto.strip()
        ):
            continue

        inicio = float(
            seccion["inicio_segundos"]
        )

        fin = float(
            seccion.get(
                "fin_voz_segundos",
                seccion["fin_seccion_segundos"],
            )
        )

        if fin - inicio < 10:
            continue

        fragmentos = frases_con_tiempos(
            texto,
            inicio,
            fin,
        )

        clip_elegido = None
        candidatas_animacion = []

        for item in fragmentos:

            frase = item["frase"]

            inicio_f = item[
                "inicio_frase_estimado"
            ]

            fin_f = item[
                "fin_frase_estimado"
            ]

            criterio = consulta_especifica(
                frase
            )

            esquema = buscar_esquema(
                frase
            )

            if criterio and clip_elegido is None:

                clip_elegido = crear_candidato(
                    frase,
                    inicio_f,
                    fin_f,
                    4.5,
                    1280,
                    720,
                    0,
                    capitulo,
                    "clip",
                    criterio=criterio,
                )

            if esquema:

                candidato = crear_candidato(
                    frase,
                    inicio_f,
                    fin_f,
                    4.6,
                    1280,
                    720,
                    0,
                    capitulo,
                    "animacion",
                    esquema=esquema,
                )

                if candidato:
                    candidatas_animacion.append(
                        candidato
                    )

        if clip_elegido:
            clips.append(
                clip_elegido
            )

        independientes = [
            a
            for a in candidatas_animacion
            if (
                not clip_elegido
                or sin_cruce(
                    a,
                    clip_elegido,
                    0.6,
                )
            )
        ]

        if (
            independientes
            or candidatas_animacion
        ):
            animaciones.append(
                (
                    independientes
                    or candidatas_animacion
                )[0]
            )

    return clips, animaciones


# ===============================================================
# CRÉDITOS DE CLIPS EXTERNOS
# ===============================================================

def lineas_creditos(items):

    resultado = []
    vistos = set()

    for clip in items:

        if clip["fuente"] in vistos:
            continue

        vistos.add(
            clip["fuente"]
        )

        autor = clip[
            "autor"
        ][:85]

        nombre = clip[
            "titulo"
        ][:90]

        if clip["origen"] == "pexels":

            linea = (
                f"Pexels — {autor}: "
                f"{clip['fuente']}"
            )

        else:

            linea = (
                f"Wikimedia Commons — {nombre}; "
                f"{autor}; "
                f"{clip['licencia']} "
                f"({clip['licencia_url']}): "
                f"{clip['fuente']}"
            )

        resultado.append(
            linea
        )

    return resultado


# ===============================================================
# RUTAS SEGÚN EL FORMATO
# ===============================================================

def salida_videos(tipo):

    if tipo == "short":

        carpeta = BASE / "videos"

        return (
            carpeta / "short.mp4",
            BASE / "guiones" / "descripcion.txt",
            carpeta / "creditos.txt",
            carpeta / "informe_clips_nebular.json",
        )

    carpeta = (
        BASE
        / "videos_largos"
        / "trabajo"
    )

    return (
        carpeta / "documental.mp4",
        carpeta / "descripcion.txt",
        carpeta / "creditos_imagenes.txt",
        carpeta / "informe_clips_nebular.json",
    )


# ===============================================================
# MEZCLAR RECURSOS CON EL VÍDEO ORIGINAL
# ===============================================================

def mezclar(
    original,
    clips,
    destino,
    width,
    height,
):

    comando = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(original),
    ]

    for clip in clips:
        comando += [
            "-i",
            str(clip["archivo_local"]),
        ]

    cadenas = []
    anterior = "[0:v]"

    for indice, item in enumerate(
        clips,
        start=1,
    ):

        inicio = item["inicio"]

        fin = round(
            inicio + item["duracion"],
            3,
        )

        cadenas.append(
            f"[{indice}:v]"
            f"setpts=PTS-STARTPTS+{inicio}/TB"
            f"[c{indice}]"
        )

        siguiente = f"[o{indice}]"

        cadenas.append(
            f"{anterior}[c{indice}]"
            f"overlay=x=0:y={item['y']}:"
            f"enable='between(t,{inicio},{fin})':"
            f"eof_action=pass:repeatlast=0"
            f"{siguiente}"
        )

        anterior = siguiente

    if not cadenas:
        return

    filtro = ";".join(
        cadenas
    )

    ejecutar(
        comando + [
            "-filter_complex",
            filtro,
            "-map",
            anterior,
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
            "-movflags",
            "+faststart",
            str(destino),
        ],
        max_espera=1600,
    )

    viejo = sondeo(
        original
    )

    nuevo = sondeo(
        destino
    )

    if not (
        tiene_video(nuevo)
        and any(
            s.get("codec_type") == "audio"
            for s in nuevo["streams"]
        )
    ):
        raise ValueError(
            "El resultado no tiene vídeo y audio"
        )

    if abs(
        duracion_video(nuevo)
        - duracion_video(viejo)
    ) > 1.0:
        raise ValueError(
            "Ha cambiado la duración del vídeo"
        )

    pista_v = next(
        s
        for s in nuevo["streams"]
        if s.get("codec_type") == "video"
    )

    if (
        pista_v.get("width"),
        pista_v.get("height"),
    ) != (width, height):
        raise ValueError(
            "El resultado no conserva la resolución"
        )

    if destino.stat().st_size < 40_000:
        raise ValueError(
            "El MP4 resultante está vacío"
        )


# ===============================================================
# FASE 15: DEFINICIONES DE ANIMACIONES CIENTÍFICAS
# ===============================================================

ESQUEMAS = (
    (
        "adn",
        (
            "adn",
            "doble helice",
            "material genetico",
        ),
        "ADN",
        "Doble hélice: esquema",
    ),
    (
        "neurona",
        (
            "neurona",
            "neuronas",
            "sinapsis",
            "impulso nervioso",
        ),
        "NEURONAS",
        "Transmisión de señales: esquema",
    ),
    (
        "sismica",
        (
            "terremoto",
            "terremotos",
            "sismo",
            "sismos",
            "ondas sismicas",
            "seismo",
        ),
        "SISMOS",
        "Ondas sísmicas: esquema",
    ),
    (
        "orbita",
        (
            "orbita",
            "orbitas",
            "planeta",
            "planetas",
            "exoplaneta",
            "exoplanetas",
            "sistema solar",
            "saturno",
        ),
        "ÓRBITAS",
        "Trayectorias: no a escala",
    ),
    (
        "magnetico",
        (
            "campo magnetico",
            "magnetismo",
            "iman",
            "electroiman",
        ),
        "MAGNETISMO",
        "Líneas de campo: esquema",
    ),
    (
        "onda",
        (
            "ondas",
            "onda sonora",
            "sonido",
            "frecuencia",
            "vibracion",
        ),
        "ONDAS",
        "Propagación de ondas: esquema",
    ),
    (
        "microbio",
        (
            "bacteria",
            "microorganismo",
            "celulas",
        ),
        "MICROSCOPÍA",
        "Organismos: ilustración",
    ),
    (
        "estrella",
        (
            "estrella",
            "estrellas",
            "galaxia",
            "galaxias",
            "via lactea",
            "universo",
            "agujero negro",
            "agujeros negros",
        ),
        "ESPACIO",
        "Representación conceptual",
    ),
)


# ===============================================================
# IDENTIFICAR ANIMACIÓN
# ===============================================================

def buscar_esquema(texto):

    limpio = (
        " "
        + normalizar(texto)
        + " "
    )

    opciones = []

    for item in ESQUEMAS:

        coincidencias = [
            clave
            for clave in item[1]
            if (
                " "
                + normalizar(clave)
                + " "
            ) in limpio
        ]

        if coincidencias:
            opciones.append((
                max(
                    map(
                        len,
                        coincidencias,
                    )
                ),
                item,
            ))

    return (
        max(
            opciones,
            key=lambda p: p[0],
        )[1]
        if opciones
        else None
    )


# ===============================================================
# TIPOGRAFÍA
# ===============================================================

def fuente_diagrama(tamano):

    for ruta in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ):

        if Path(ruta).is_file():
            return ImageFont.truetype(
                ruta,
                tamano,
            )

    return ImageFont.load_default()


def texto_centrado(
    d,
    xy,
    texto,
    tipografia,
    color,
):

    d.text(
        xy,
        texto,
        font=tipografia,
        fill=color,
        anchor="mm",
    )


# ===============================================================
# GENERADOR DE DIAGRAMAS
# ===============================================================

def dibujar_diagrama(
    tipo,
    progreso,
    ancho,
    alto,
):

    fondo = Image.new(
        "RGB",
        (ancho, alto),
        (7, 20, 35),
    )

    d = ImageDraw.Draw(
        fondo
    )

    k = min(
        ancho / 720,
        alto / 405,
    )

    def escala(n):
        return max(
            1,
            round(n * k),
        )

    color = (
        99,
        222,
        244,
    )

    secundario = (
        254,
        190,
        111,
    )

    blanco = (
        238,
        250,
        255,
    )

    w, h = ancho, alto

    cx = round(
        w * 0.5
    )

    cy = round(
        h * 0.53
    )

    t = progreso * 2 * math.pi

    for x in range(
        0,
        w,
        max(
            15,
            round(w / 18),
        ),
    ):

        d.line(
            (x, 0, x, h),
            fill=(14, 33, 49),
            width=1,
        )

    for y in range(
        0,
        h,
        max(
            15,
            round(h / 11),
        ),
    ):

        d.line(
            (0, y, w, y),
            fill=(14, 33, 49),
            width=1,
        )

    ancho_fig = w * 0.33
    linea = escala(4)

    # ======================================
    # ADN
    # ======================================

    if tipo == "adn":

        prev1 = None
        prev2 = None

        for i in range(54):

            y = round(
                h * 0.29
                + (h * 0.44) * i / 53
            )

            seno = math.sin(
                i * 0.24 + t
            )

            x1 = cx + round(
                ancho_fig * 0.52 * seno
            )

            x2 = cx - round(
                ancho_fig * 0.52 * seno
            )

            if i % 5 == 0:

                d.line(
                    (x1, y, x2, y),
                    fill=(88, 180, 200),
                    width=linea,
                )

            if prev1 is not None:

                d.line(
                    (
                        prev1,
                        (x1, y),
                    ),
                    fill=color,
                    width=linea,
                )

                d.line(
                    (
                        prev2,
                        (x2, y),
                    ),
                    fill=secundario,
                    width=linea,
                )

            prev1 = (x1, y)
            prev2 = (x2, y)

    # ======================================
    # NEURONAS
    # ======================================

    elif tipo == "neurona":

        puntos = [
            (0.19, 0.54),
            (0.38, 0.40),
            (0.60, 0.61),
            (0.82, 0.43),
        ]

        pts = [
            (
                round(w * x),
                round(h * y),
            )
            for x, y in puntos
        ]

        d.line(
            pts,
            fill=color,
            width=escala(8),
            joint="curve",
        )

        for x, y in pts:

            r = escala(18)

            d.ellipse(
                (
                    x-r,
                    y-r,
                    x+r,
                    y+r,
                ),
                fill=(29, 100, 126),
                outline=blanco,
                width=linea,
            )

        tramo = min(
            2,
            int(
                progreso * 3.999
            ),
        )

        q = min(
            1,
            progreso * 3 - tramo,
        )

        x = round(
            pts[tramo][0] * (1-q)
            + pts[tramo+1][0] * q
        )

        y = round(
            pts[tramo][1] * (1-q)
            + pts[tramo+1][1] * q
        )

        r = escala(12)

        d.ellipse(
            (
                x-r,
                y-r,
                x+r,
                y+r,
            ),
            fill=secundario,
        )

    # ======================================
    # ONDAS SÍSMICAS
    # ======================================

    elif tipo == "sismica":

        fx, fy = cx, cy

        for i in range(4):

            p = (
                progreso * 1.5
                + i / 4
            ) % 1.0

            r = (
                escala(25)
                + round(
                    p
                    * min(w, h)
                    * 0.37
                )
            )

            d.ellipse(
                (
                    fx-r,
                    fy-r,
                    fx+r,
                    fy+r,
                ),
                outline=color,
                width=linea,
            )

        r = escala(14)

        d.ellipse(
            (
                fx-r,
                fy-r,
                fx+r,
                fy+r,
            ),
            fill=secundario,
        )

    # ======================================
    # ÓRBITAS
    # ======================================

    elif tipo in (
        "orbita",
        "estrella",
    ):

        r0 = escala(26)

        d.ellipse(
            (
                cx-r0,
                cy-r0,
                cx+r0,
                cy+r0,
            ),
            fill=secundario,
        )

        for i, radio in enumerate(
            (0.17, 0.30)
        ):

            rx = round(
                w * radio
            )

            ry = round(
                h * radio * 0.70
            )

            d.ellipse(
                (
                    cx-rx,
                    cy-ry,
                    cx+rx,
                    cy+ry,
                ),
                outline=color,
                width=linea,
            )

            ang = (
                t * (1.0 - 0.25*i)
                + i * 1.4
            )

            x = cx + round(
                rx * math.cos(ang)
            )

            y = cy + round(
                ry * math.sin(ang)
            )

            rr = escala(
                10 + 4*i
            )

            d.ellipse(
                (
                    x-rr,
                    y-rr,
                    x+rr,
                    y+rr,
                ),
                fill=blanco,
            )

    # ======================================
    # MAGNETISMO
    # ======================================

    elif tipo == "magnetico":

        barw = round(
            w * 0.23
        )

        barh = round(
            h * 0.095
        )

        d.rounded_rectangle(
            (
                cx-barw,
                cy-barh,
                cx,
                cy+barh,
            ),
            radius=escala(12),
            fill=(179, 67, 68),
        )

        d.rounded_rectangle(
            (
                cx,
                cy-barh,
                cx+barw,
                cy+barh,
            ),
            radius=escala(12),
            fill=(64, 106, 183),
        )

        for i in range(1, 5):

            rr = round(
                h * (
                    0.12
                    + i * 0.07
                )
            )

            d.arc(
                (
                    cx-rr*2,
                    cy-rr,
                    cx+rr*2,
                    cy+rr,
                ),
                190,
                350,
                fill=color,
                width=linea,
            )

            d.arc(
                (
                    cx-rr*2,
                    cy-rr,
                    cx+rr*2,
                    cy+rr,
                ),
                10,
                170,
                fill=color,
                width=linea,
            )

    # ======================================
    # ONDAS
    # ======================================

    elif tipo == "onda":

        for desplazamiento in (
            0,
            1,
        ):

            puntos = []

            for i in range(130):

                x = round(
                    w * (
                        0.12
                        + 0.76 * i / 129
                    )
                )

                y = cy + round(
                    h * 0.12
                    * math.sin(
                        i * 0.16
                        - t
                        + desplazamiento * 1.2
                    )
                )

                if desplazamiento:

                    y += round(
                        h * 0.14
                    )

                puntos.append(
                    (x, y)
                )

            d.line(
                puntos,
                fill=(
                    color
                    if desplazamiento == 0
                    else secundario
                ),
                width=linea,
                joint="curve",
            )

    # ======================================
    # MICROORGANISMOS
    # ======================================

    elif tipo == "microbio":

        for i, ox in enumerate(
            (-0.23, 0, 0.23)
        ):

            x = cx + round(
                w * ox
            )

            y = cy + round(
                h * 0.025
                * math.sin(t + i)
            )

            rx = escala(
                39 + 4 * math.sin(t + i)
            )

            ry = escala(
                22 + 4 * math.cos(t + i)
            )

            d.ellipse(
                (
                    x-rx,
                    y-ry,
                    x+rx,
                    y+ry,
                ),
                fill=(33, 101, 115),
                outline=color,
                width=linea,
            )

            rr = escala(8)

            d.ellipse(
                (
                    x-rr,
                    y-rr,
                    x+rr,
                    y+rr,
                ),
                fill=secundario,
            )

    return fondo


# ===============================================================
# CONVERTIR DIAGRAMAS EN VÍDEO
# ===============================================================

def preparar_animacion(
    ventana,
    esquema,
    carpeta,
    indice,
):

    ancho = ventana["width"]
    alto = ventana["height"]
    segundos = ventana["duracion"]

    fps_dibujo = 12

    frames = math.ceil(
        segundos * fps_dibujo
    )

    ancho_r = min(
        ancho,
        720,
    )

    alto_r = max(
        120,
        round(
            alto * ancho_r / ancho
        ),
    )

    salida = (
        carpeta
        / f"esquema_{indice:03d}.mp4"
    )

    comando = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{ancho_r}x{alto_r}",
        "-r",
        str(fps_dibujo),
        "-i",
        "-",
        "-an",
        "-vf",
        (
            f"scale={ancho}:{alto}:"
            "flags=lanczos,"
            "format=yuv420p"
        ),
        "-r",
        "24",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "24",
        "-movflags",
        "+faststart",
        str(salida),
    ]

    proceso = subprocess.Popen(
        comando,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:

        for n in range(frames):

            imagen = dibujar_diagrama(
                esquema[0],
                n / max(
                    1,
                    frames-1,
                ),
                ancho_r,
                alto_r,
            )

            d = ImageDraw.Draw(
                imagen
            )

            maxletra = max(
                13,
                round(
                    alto_r * 0.053
                ),
            )

            pequeno = max(
                11,
                round(
                    alto_r * 0.039
                ),
            )

            texto_centrado(
                d,
                (
                    ancho_r // 2,
                    maxletra + 9,
                ),
                esquema[2],
                fuente_diagrama(maxletra),
                (239, 250, 255),
            )

            texto_centrado(
                d,
                (
                    ancho_r // 2,
                    alto_r - pequeno * 1.4,
                ),
                esquema[3],
                fuente_diagrama(pequeno),
                (164, 230, 239),
            )

            proceso.stdin.write(
                imagen.tobytes()
            )

        proceso.stdin.close()

        error = proceso.stderr.read().decode(
            "utf-8",
            errors="replace",
        )

        if proceso.wait(
            timeout=75
        ):
            raise RuntimeError(
                "Animación FFmpeg: "
                + error[-500:]
            )

    except Exception:

        if proceso.poll() is None:
            proceso.kill()

        proceso.wait()
        raise

    finally:

        if (
            proceso.stdin
            and not proceso.stdin.closed
        ):
            proceso.stdin.close()

        if proceso.stderr:
            proceso.stderr.close()

    if (
        not salida.is_file()
        or salida.stat().st_size < 15_000
    ):
        raise RuntimeError(
            "Animación incompleta"
        )

    return salida


# ===============================================================
# EXCLUIR ANIMACIONES SOLAPADAS
# ===============================================================

def no_solapados(
    plan_clips,
    plan_anima,
):

    validos = []

    for a in plan_anima:

        if all(
            sin_cruce(
                a,
                c,
                0.25,
            )
            for c in plan_clips
        ):
            validos.append(a)

    return validos


# ===============================================================
# FASE 17: CONFIGURACIÓN DE FOTOGRAFÍAS
# ===============================================================

MAX_FOTOS_SHORT = 2
MAX_FOTOS_LARGO = 12
MAX_FOTOS_CAPITULO = 2
MAX_FOTO_BYTES = 8_000_000

PROHIBIDO_FOTOS = (
    "logo",
    "flag",
    "coat of arms",
    "poster",
    "book cover",
    "football",
    "soccer",
    "advert",
    "comic",
    "meme",
    "screenshot",
    "portrait of",
    "selfie",
    "certificate",
    "diagram of",
)


# ===============================================================
# PLANIFICAR FOTOGRAFÍAS PARA SHORTS
# ===============================================================

def planificar_fotos_short(
    duracion,
    guion,
    formato,
):

    clasico = formato.startswith(
        "clasico"
    )

    alto = (
        240
        if clasico
        else 590
    )

    y = (
        70
        if clasico
        else 120
    )

    candidatos = []

    segmentos = frases_con_tiempos(
        guion,
        0.45,
        max(
            0.5,
            duracion - 0.45,
        ),
    )

    for item in segmentos:

        frase = item["frase"]

        criterio = consulta_especifica(
            frase
        )

        if not criterio:
            continue

        candidato = crear_candidato(
            frase,
            item["inicio_frase_estimado"],
            item["fin_frase_estimado"],
            3.2,
            540,
            alto,
            y,
            "short",
            "clip",
            criterio=criterio,
        )

        if candidato and all(
            sin_cruce(
                candidato,
                otro,
                0.45,
            )
            for otro in candidatos
        ):
            candidatos.append(
                candidato
            )

        if len(candidatos) >= 5:
            break

    return candidatos


# ===============================================================
# PLANIFICAR FOTOGRAFÍAS PARA DOCUMENTALES
# ===============================================================

def planificar_fotos_largo(timeline):

    secciones = timeline.get(
        "secciones",
        [],
    )

    if len(secciones) != 9:
        return []

    candidatos = []

    for capitulo in range(1, 8):

        seccion = secciones[
            capitulo
        ]

        texto = seccion.get(
            "texto",
            "",
        )

        if (
            not isinstance(texto, str)
            or not texto.strip()
        ):
            continue

        inicio = float(
            seccion["inicio_segundos"]
        )

        fin = float(
            seccion.get(
                "fin_voz_segundos",
                seccion["fin_seccion_segundos"],
            )
        )

        seleccionados_capitulo = []

        for item in frases_con_tiempos(
            texto,
            inicio,
            fin,
        ):

            criterio = consulta_especifica(
                item["frase"]
            )

            if not criterio:
                continue

            candidato = crear_candidato(
                item["frase"],
                item["inicio_frase_estimado"],
                item["fin_frase_estimado"],
                4.5,
                1280,
                720,
                0,
                capitulo,
                "clip",
                criterio=criterio,
            )

            if candidato and all(
                sin_cruce(
                    candidato,
                    otro,
                    5.0,
                )
                for otro in seleccionados_capitulo
            ):
                seleccionados_capitulo.append(
                    candidato
                )

            if len(
                seleccionados_capitulo
            ) >= 6:
                break

        candidatos.extend(
            seleccionados_capitulo
        )

    return candidatos


# ===============================================================
# BUSCAR FOTOGRAFÍAS EN WIKIMEDIA
# ===============================================================

def fotos_commons(
    consulta,
    terminos,
):

    parametros = {
        "action": "query",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": (
            "filetype:bitmap " + consulta
        ),
        "gsrlimit": 24,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1280,
        "format": "json",
        "formatversion": 2,
    }

    enlace = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode(
            parametros
        )
    )

    try:
        datos = consultar_json(
            enlace
        )

    except (
        OSError,
        ValueError,
        TimeoutError,
    ) as error:

        print(
            "Wikimedia fotos no disponible:",
            str(error)[:140],
            flush=True,
        )

        return []

    candidatos = []

    for pagina in datos.get(
        "query", {}
    ).get("pages", []):

        info = next(
            iter(
                pagina.get(
                    "imageinfo",
                    [],
                )
            ),
            None,
        )

        if not info or info.get(
            "mime"
        ) not in (
            "image/jpeg",
            "image/png",
        ):
            continue

        nombre = pagina.get(
            "title",
            "",
        )

        titulo_normal = normalizar(
            nombre
        )

        if any(
            p in titulo_normal
            for p in PROHIBIDO_FOTOS
        ):
            continue

        if not any(
            contiene_concepto(
                nombre,
                termino,
            )
            for termino in terminos
        ):
            continue

        meta = info.get(
            "extmetadata",
            {},
        )

        def campo(campo_nombre):

            return limpiar_html(
                meta.get(
                    campo_nombre,
                    {},
                ).get(
                    "value",
                    "",
                )
            )

        licencia = campo(
            "LicenseShortName"
        )

        clase_licencia = (
            licencia_comercial(
                licencia
            )
        )

        autor = campo(
            "Artist"
        )

        licencia_url = campo(
            "LicenseUrl"
        )

        pagina_fuente = info.get(
            "descriptionurl",
            "",
        )

        if (
            not clase_licencia
            or not pagina_fuente.startswith(
                "https://commons.wikimedia.org/wiki/File:"
            )
        ):
            continue

        if (
            clase_licencia == "atribucion"
            and (
                not autor
                or not licencia_url
            )
        ):
            continue

        url = (
            info.get("thumburl")
            or info.get("url")
            or ""
        )

        if not url_segura(
            url,
            "commons",
        ):
            continue

        candidatos.append({
            "origen": "commons_foto",
            "url_archivo": url,
            "fuente": pagina_fuente,
            "titulo": nombre,
            "autor": autor or "Wikimedia Commons",
            "licencia": licencia,
            "licencia_url": licencia_url,
            "requiere_atribucion": (
                clase_licencia == "atribucion"
            ),
            "consulta": consulta,
        })

    return candidatos[:7]


# ===============================================================
# DESCARGAR Y VALIDAR FOTOGRAFÍAS
# ===============================================================

def descargar_foto(
    asset,
    destino,
    width,
    height,
):

    enlace = asset[
        "url_archivo"
    ]

    if not url_segura(
        enlace,
        "commons",
    ):
        raise ValueError(
            "URL no permitida para fotografía"
        )

    peticion = urllib.request.Request(
        enlace,
        headers={
            "User-Agent": AGENTE,
        },
    )

    with urllib.request.urlopen(
        peticion,
        timeout=22,
    ) as respuesta:

        if not url_segura(
            respuesta.geturl(),
            "commons",
        ):
            raise ValueError(
                "Redirección fotográfica no permitida"
            )

        contenido = respuesta.read(
            MAX_FOTO_BYTES + 1
        )

    if len(contenido) > MAX_FOTO_BYTES:
        raise ValueError(
            "Fotografía demasiado grande"
        )

    import io

    with Image.open(
        io.BytesIO(contenido)
    ) as original:

        if original.format not in (
            "JPEG",
            "PNG",
        ):
            raise ValueError(
                "Formato de foto no admitido"
            )

        original = (
            ImageOps.exif_transpose(
                original
            )
        )

        if (
            original.width
            * original.height
            > 35_000_000
        ):
            raise ValueError(
                "Fotografía con demasiados píxeles"
            )

        original.load()

        min_ancho = (
            500
            if width < 1000
            else 720
        )

        min_alto = (
            250
            if height < 600
            else 405
        )

        if (
            original.width < min_ancho
            or original.height < min_alto
        ):
            raise ValueError(
                "Fotografía de resolución insuficiente"
            )

        foto = ImageOps.fit(
            original.convert("RGB"),
            (width, height),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )

        foto.save(
            destino,
            "JPEG",
            quality=89,
            optimize=True,
        )

    return destino


# ===============================================================
# AÑADIR MOVIMIENTO SUAVE A FOTOGRAFÍAS
# ===============================================================

def preparar_foto_animada(
    asset,
    ventana,
    carpeta,
    indice,
):

    ancho = ventana["width"]
    alto = ventana["height"]

    segundos = ventana[
        "duracion"
    ]

    imagen = (
        carpeta
        / f"foto_f17_{indice:03d}.jpg"
    )

    salida = (
        carpeta
        / f"foto_f17_{indice:03d}.mp4"
    )

    descargar_foto(
        asset,
        imagen,
        ancho,
        alto,
    )

    filtro = (
        f"zoompan=z='min(zoom+0.0008,1.08)':"
        f"x='iw/2-iw/zoom/2':"
        f"y='ih/2-ih/zoom/2':"
        f"d=1:"
        f"s={ancho}x{alto}:"
        f"fps=24,"
        f"format=yuv420p"
    )

    ejecutar([
        "ffmpeg",
        "-nostdin",
        "-y",
        "-loglevel",
        "error",
        "-loop",
        "1",
        "-framerate",
        "24",
        "-i",
        str(imagen),
        "-t",
        str(segundos + 0.12),
        "-vf",
        filtro,
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "25",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(salida),
    ], max_espera=160)

    if (
        not salida.exists()
        or salida.stat().st_size < 3_000
    ):
        raise ValueError(
            "No se ha creado el clip de fotografía"
        )

    return salida


# ===============================================================
# CRÉDITOS DE TODOS LOS RECURSOS
# ===============================================================

def creditos_recursos(reales):

    salida = []

    for recurso in reales:

        entrada = lineas_creditos(
            [recurso]
        )

        if entrada:

            linea = entrada[0]

            if recurso.get(
                "origen"
            ) == "commons_foto":

                linea += (
                    " (fotografía recortada y animada)"
                )

            salida.append(linea)

    return salida


# ===============================================================
# INFORME PÚBLICO DEL RECURSO
# ===============================================================

def informe_publico_recurso(recurso):

    return {
        clave: valor
        for clave, valor in recurso.items()
        if clave not in (
            "url_archivo",
            "archivo_local",
        )
    }


# ===============================================================
# PROGRAMA PRINCIPAL
# ===============================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--tipo",
        choices=(
            "short",
            "largo",
        ),
        required=True,
    )

    args = parser.parse_args()

    # ======================================
    # COMPROBAR CANAL
    # ======================================

    if os.getenv(
        "CANAL",
        "dato_nebular",
    ) != "dato_nebular":

        raise RuntimeError(
            "Solo Dato Nebular; "
            "Alerta Binaria no se modifica"
        )

    if (
        not shutil.which("ffmpeg")
        or not shutil.which("ffprobe")
    ):
        raise RuntimeError(
            "Se requieren FFmpeg y FFprobe"
        )

    # ======================================
    # ARCHIVOS BASE
    # ======================================

    (
        video,
        descripcion,
        creditos,
        informe,
    ) = salida_videos(
        args.tipo
    )

    if (
        not video.is_file()
        or not descripcion.is_file()
    ):
        raise FileNotFoundError(
            "Faltan el MP4 o su descripción"
        )

    meta_video = sondeo(
        video
    )

    duracion = duracion_video(
        meta_video
    )

    # ======================================
    # SHORTS
    # ======================================

    if args.tipo == "short":

        tema = (
            BASE
            / "guiones/tema_actual.txt"
        ).read_text(
            encoding="utf-8"
        ).strip()

        guion = (
            BASE
            / "guiones/guion.txt"
        ).read_text(
            encoding="utf-8"
        ).strip()

        formato = str(
            json.loads(
                (
                    BASE
                    / "videos/formato_nebular.json"
                ).read_text(
                    encoding="utf-8"
                )
            ).get(
                "formato",
                "cientifico",
            )
        )

        plan_clips, plan_animaciones = (
            planificar_semantico_short(
                duracion,
                guion,
                formato,
            )
        )

        plan_fotos = (
            planificar_fotos_short(
                duracion,
                guion,
                formato,
            )
        )

        ancho = 540
        alto = 960

    # ======================================
    # DOCUMENTALES
    # ======================================

    else:

        trabajo = (
            BASE
            / "videos_largos/trabajo"
        )

        tema_obj = json.loads(
            (
                trabajo
                / "tema.json"
            ).read_text(
                encoding="utf-8"
            )
        )

        tema = str(
            tema_obj.get(
                "tema",
                "",
            )
        )

        timeline = json.loads(
            (
                trabajo
                / "audio/timeline.json"
            ).read_text(
                encoding="utf-8"
            )
        )

        plan_clips, plan_animaciones = (
            planificar_semantico_largo(
                timeline
            )
        )

        plan_fotos = (
            planificar_fotos_largo(
                timeline
            )
        )

        ancho = 1280
        alto = 720

    # ======================================
    # CREAR INFORME
    # ======================================

    registro = {
        "canal": "dato_nebular",

        "formato": args.tipo,

        "tema": tema,

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "modo": (
            "fase17_fotos_clips_animaciones_por_frase"
        ),

        "fotos_planificadas": len(
            plan_fotos
        ),

        "fotos_incorporadas": 0,

        "fotografias": [],

        "precision_sincronizacion": (
            "estimada_por_palabras_no_forzada"
        ),

        "fuente_texto": (
            "guion.txt en Shorts, "
            "timeline definitivo en largos"
        ),

        "clips_planificados": len(
            plan_clips
        ),

        "esquemas_planificados": len(
            plan_animaciones
        ),

        "clips_incorporados": 0,

        "animaciones_incorporadas": 0,

        "clips": [],

        "animaciones": [],

        "avisos": [],

        "narracion_original_conservada": True,

        "esquemas_no_son_simulaciones_exactas": True,

        "revision_humana_recomendada": True,

        "tiempos_audio_precisos": False,
    }

    informe.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    usados = set()

    seleccionados = []
    animaciones = []
    fotografias = []

    texto_original = (
        descripcion.read_text(
            encoding="utf-8"
        ).strip()
    )

    if not texto_original:
        raise ValueError(
            "La descripción está vacía"
        )

    # ======================================
    # PREPARAR RECURSOS
    # ======================================

    try:

        with tempfile.TemporaryDirectory(
            prefix="visuales_nebular_",
            dir=video.parent,
        ) as tmp:

            temporal = Path(tmp)

            # ==================================
            # FASE 14: CLIPS REALES
            # ==================================

            for i, ventana in enumerate(
                plan_clips
            ):

                opciones = obtener_candidatos(
                    ventana["busqueda"],
                    ventana["terminos"],
                )

                elegido = None

                for opcion in opciones:

                    if (
                        opcion["fuente"] in usados
                        or not opcion["fuente"].startswith(
                            "https://"
                        )
                    ):
                        continue

                    try:

                        local = preparar_clip(
                            opcion,
                            temporal,
                            i,
                            ventana["duracion"],
                            ventana["width"],
                            ventana["height"],
                        )

                        futuro = (
                            seleccionados
                            + [{
                                **ventana,
                                **opcion,
                                "archivo_local": local,
                            }]
                        )

                        nuevos_creditos = "\n".join(
                            lineas_creditos(
                                futuro
                            )
                        )

                        texto_completo = (
                            texto_original
                            + "\n\nClips utilizados:\n"
                            + nuevos_creditos
                        )

                        if len(
                            texto_completo.encode(
                                "utf-8"
                            )
                        ) > MAX_DESC:
                            raise ValueError(
                                "La atribución no cabe "
                                "en la descripción"
                            )

                        elegido = {
                            **ventana,
                            **opcion,
                            "archivo_local": local,
                        }

                        break

                    except (
                        OSError,
                        ValueError,
                        RuntimeError,
                        subprocess.TimeoutExpired,
                    ) as error:

                        print(
                            "Clip descartado:",
                            str(error)[:180],
                            flush=True,
                        )

                if elegido:

                    seleccionados.append(
                        elegido
                    )

                    usados.add(
                        elegido["fuente"]
                    )

                else:

                    registro["avisos"].append(
                        f"Sin clip seguro para "
                        f"{ventana['seccion']}: "
                        f"{ventana['busqueda']}"
                    )

            # ==================================
            # FASE 15: ANIMACIONES
            # ==================================

            plan_animaciones = no_solapados(
                seleccionados,
                plan_animaciones,
            )

            registro[
                "esquemas_planificados"
            ] = len(
                plan_animaciones
            )

            for i, ventana in enumerate(
                plan_animaciones
            ):

                try:

                    esquema = ventana[
                        "esquema"
                    ]

                    archivo_local = (
                        preparar_animacion(
                            ventana,
                            esquema,
                            temporal,
                            i,
                        )
                    )

                    animaciones.append({
                        **ventana,
                        "archivo_local": archivo_local,
                        "origen": "generado_localmente",
                        "titulo": esquema[2],
                    })

                except (
                    OSError,
                    ValueError,
                    RuntimeError,
                    subprocess.TimeoutExpired,
                ) as error:

                    registro["avisos"].append(
                        f"Animación {i} omitida: "
                        f"{str(error)[:160]}"
                    )

            # ==================================
            # FASE 17: FOTOGRAFÍAS
            # ==================================

            ocupados = (
                seleccionados
                + animaciones
            )

            cache_fotos = {}
            consultas_que_fallaron = set()
            por_capitulo = {}

            for indice, ventana in enumerate(
                plan_fotos
            ):

                limite_total = (
                    MAX_FOTOS_SHORT
                    if args.tipo == "short"
                    else MAX_FOTOS_LARGO
                )

                if len(fotografias) >= limite_total:
                    break

                cap = ventana[
                    "seccion"
                ]

                limite_capitulo = (
                    MAX_FOTOS_SHORT
                    if args.tipo == "short"
                    else MAX_FOTOS_CAPITULO
                )

                if por_capitulo.get(
                    cap,
                    0,
                ) >= limite_capitulo:
                    continue

                if not all(
                    sin_cruce(
                        ventana,
                        otro,
                        0.65,
                    )
                    for otro in ocupados
                ):
                    continue

                consulta = ventana[
                    "busqueda"
                ]

                if consulta not in cache_fotos:

                    cache_fotos[consulta] = (
                        fotos_commons(
                            consulta,
                            ventana["terminos"],
                        )
                    )

                if (
                    not cache_fotos[consulta]
                    and consulta not in consultas_que_fallaron
                ):

                    registro["avisos"].append(
                        "Sin fotografías seguras: "
                        + consulta
                    )

                    consultas_que_fallaron.add(
                        consulta
                    )

                for foto in cache_fotos[
                    consulta
                ]:

                    if foto["fuente"] in usados:
                        continue

                    try:

                        futuros = (
                            seleccionados
                            + fotografias
                            + [foto]
                        )

                        referencias = "\n".join(
                            creditos_recursos(
                                futuros
                            )
                        )

                        destino_previsto = (
                            texto_original
                            + "\n\nRecursos audiovisuales:\n"
                            + referencias
                        )

                        if len(
                            destino_previsto.encode(
                                "utf-8"
                            )
                        ) > MAX_DESC:

                            raise ValueError(
                                "No caben los créditos "
                                "en la descripción"
                            )

                        local = (
                            preparar_foto_animada(
                                foto,
                                ventana,
                                temporal,
                                indice,
                            )
                        )

                        elegida = {
                            **ventana,
                            **foto,
                            "archivo_local": local,
                        }

                        fotografias.append(
                            elegida
                        )

                        por_capitulo[cap] = (
                            por_capitulo.get(
                                cap,
                                0,
                            )
                            + 1
                        )

                        usados.add(
                            foto["fuente"]
                        )

                        ocupados.append(
                            elegida
                        )

                        break

                    except (
                        OSError,
                        ValueError,
                        RuntimeError,
                        UnidentifiedImageError,
                        subprocess.TimeoutExpired,
                    ) as error:

                        print(
                            "Fotografía descartada:",
                            str(error)[:150],
                            flush=True,
                        )

            # ==================================
            # COMBINAR TODOS LOS RECURSOS
            # ==================================

            composicion = sorted(
                seleccionados
                + animaciones
                + fotografias,
                key=lambda elemento: elemento["inicio"],
            )

            if composicion:

                temporal_mp4 = (
                    temporal
                    / "resultado.mp4"
                )

                mezclar(
                    video,
                    composicion,
                    temporal_mp4,
                    ancho,
                    alto,
                )

                # ==================================
                # CRÉDITOS EXTERNOS
                # ==================================

                recursos_externos = (
                    seleccionados
                    + fotografias
                )

                if recursos_externos:

                    creditos_extra = "\n".join(
                        creditos_recursos(
                            recursos_externos
                        )
                    )

                    desc_nueva = (
                        texto_original
                        + "\n\nRecursos audiovisuales:\n"
                        + creditos_extra
                        + "\n"
                    )

                    if len(
                        desc_nueva.encode(
                            "utf-8"
                        )
                    ) > MAX_DESC:

                        raise ValueError(
                            "La descripción supera "
                            "el límite"
                        )

                    creditos_actuales = (
                        creditos.read_text(
                            encoding="utf-8"
                        )
                        if creditos.is_file()
                        else ""
                    )

                    cred_nuevos = (
                        creditos_actuales.rstrip()
                        + "\n\nRECURSOS FASE 17\n"
                        + creditos_extra
                        + "\n"
                    )

                    desc_tmp = (
                        descripcion.with_name(
                            descripcion.name
                            + ".f17tmp"
                        )
                    )

                    cred_tmp = (
                        creditos.with_name(
                            creditos.name
                            + ".f17tmp"
                        )
                    )

                    desc_tmp.write_text(
                        desc_nueva,
                        encoding="utf-8",
                    )

                    cred_tmp.write_text(
                        cred_nuevos,
                        encoding="utf-8",
                    )

                else:

                    desc_tmp = None
                    cred_tmp = None

                # ==================================
                # SUSTITUIR MP4
                # ==================================

                os.replace(
                    temporal_mp4,
                    video,
                )

                if desc_tmp is not None:

                    os.replace(
                        desc_tmp,
                        descripcion,
                    )

                    os.replace(
                        cred_tmp,
                        creditos,
                    )

                # ==================================
                # REGISTRAR CLIPS
                # ==================================

                registro[
                    "clips_incorporados"
                ] = len(
                    seleccionados
                )

                registro[
                    "animaciones_incorporadas"
                ] = len(
                    animaciones
                )

                registro[
                    "fotos_incorporadas"
                ] = len(
                    fotografias
                )

                registro["clips"] = [
                    informe_publico_recurso(
                        c
                    )
                    for c in seleccionados
                ]

                registro["fotografias"] = [
                    informe_publico_recurso(
                        f
                    )
                    for f in fotografias
                ]

                registro["animaciones"] = [
                    {
                        "inicio": a["inicio"],
                        "duracion": a["duracion"],
                        "seccion": a["seccion"],
                        "esquema": a["esquema"][0],
                        "etiqueta": a["esquema"][3],
                        "frase_narrada": a.get(
                            "frase_narrada",
                            "",
                        ),
                        "alineacion": a.get(
                            "alineacion",
                            "",
                        ),
                    }
                    for a in animaciones
                ]

    except (
        OSError,
        ValueError,
        RuntimeError,
        subprocess.TimeoutExpired,
    ) as error:

        registro["avisos"].append(
            "Se mantuvo el montaje base: "
            + str(error)[:350]
        )

        print(
            "Render Fase 17 no aplicado:",
            error,
            flush=True,
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    informe.write_text(
        json.dumps(
            registro,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print(
        f"Fase 17: "
        f"{registro['clips_incorporados']} clips, "
        f"{registro['animaciones_incorporadas']} animaciones, "
        f"{registro['fotos_incorporadas']} fotografías; "
        f"{informe}",
        flush=True,
    )


if __name__ == "__main__":
    main()
