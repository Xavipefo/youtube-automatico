"""Dato Nebular: motor base de clips, fotografías y diagramas.

Compatible con insertar_clips_nebular.py (Fases 22 y 24).

No publica vídeos ni modifica el audio.
Requiere Pillow, FFmpeg y FFprobe.
"""

import argparse
import html
import io
import json
import math
import os
import re
import subprocess
import tempfile
import unicodedata
import urllib.parse
import urllib.request
from commons_restricciones_dn42 import abrir as abrir_commons, AGENTE as AGENTE_COMMONS

from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from seleccion_visual_nebular import (
    CacheConsultas, consulta_contextual, ordenar_candidatos, terminos,
)
from ilustraciones_isotopos_dn44 import dibujar_isotopos


RAIZ = Path(__file__).resolve().parent

AGENTE = os.getenv(
    "COMMONS_USER_AGENT",
    AGENTE_COMMONS
)

MAX_DESC = 4800
MAX_DESCARGA = 24_000_000


# ==========================================================
# CATEGORÍAS CIENTÍFICAS
# ==========================================================

CATEGORIAS = (
    (
        "isotopos",
        "helium isotope nucleus",
        ("isotope", "helium", "nucleus")
    ),
    (
        "isotopo",
        "helium isotope nucleus",
        ("isotope", "helium", "nucleus")
    ),
    (
        "camello",
        "camel animal desert",
        ("camel", "dromedary", "bactrian")
    ),
    (
        "camellos",
        "camel animal desert",
        ("camel", "dromedary", "bactrian")
    ),
    (
        "dromedario",
        "dromedary camel",
        ("dromedary", "camel")
    ),
    (
        "radiacion termica",
        "infrared thermography",
        ("infrared", "thermal", "thermography")
    ),
    (
        "infrarroja",
        "infrared thermography",
        ("infrared", "thermal", "thermography")
    ),
    (
        "camara infrarroja",
        "infrared camera thermography",
        ("infrared", "thermal", "camera")
    ),
    (
        "agujero negro",
        "black hole astronomy",
        ("black hole", "m87")
    ),
    (
        "galaxia",
        "galaxy astronomy",
        ("galaxy", "andromeda")
    ),
    (
        "via lactea",
        "milky way astronomy",
        ("milky way",)
    ),
    (
        "nebulosa",
        "nebula astronomy",
        ("nebula",)
    ),
    (
        "exoplaneta",
        "exoplanet astronomy",
        ("exoplanet",)
    ),
    (
        "jupiter",
        "jupiter planet",
        ("jupiter",)
    ),
    (
        "saturno",
        "saturn planet",
        ("saturn",)
    ),
    (
        "marte",
        "mars planet",
        ("mars",)
    ),
    (
        "luna",
        "moon lunar",
        ("moon", "lunar")
    ),
    (
        "sol",
        "solar sun astronomy",
        ("solar", "sun")
    ),
    (
        "estrella",
        "stars astronomy",
        ("star", "stars")
    ),
    (
        "telescopio",
        "astronomical telescope",
        ("telescope",)
    ),
    (
        "adn",
        "DNA double helix",
        ("dna",)
    ),
    (
        "cerebro",
        "human brain neuroscience",
        ("brain",)
    ),
    (
        "neurona",
        "neuron microscopy",
        ("neuron",)
    ),
    (
        "celula",
        "cell microscopy",
        ("cell",)
    ),
    (
        "bacteria",
        "bacteria microscope",
        ("bacteria",)
    ),
    (
        "virus",
        "virus microscope",
        ("virus",)
    ),
    (
        "corazon",
        "human heart anatomy",
        ("heart",)
    ),
    (
        "volcan",
        "volcano eruption",
        ("volcano",)
    ),
    (
        "terremoto",
        "earthquake seismic",
        ("earthquake", "seismic")
    ),
    (
        "oceano",
        "ocean underwater",
        ("ocean", "underwater")
    ),
    (
        "coral",
        "coral reef",
        ("coral",)
    ),
    (
        "pulpo",
        "octopus underwater",
        ("octopus",)
    ),
    (
        "tiburon",
        "shark underwater",
        ("shark",)
    ),
    (
        "aurora",
        "aurora borealis",
        ("aurora",)
    ),
    (
        "robot",
        "industrial robot",
        ("robot",)
    ),
    (
        "microprocesador",
        "computer microchip",
        ("microchip", "microprocessor")
    ),
    (
        "superconductor",
        "superconductor levitation",
        ("superconductor", "levitation")
    ),
    (
        "magnet",
        "magnetic field",
        ("magnet", "magnetic")
    ),
)


# ==========================================================
# ESQUEMAS ANIMADOS
# ==========================================================

ESQUEMAS = (
    (
        "isotopos",
        ("isotopos", "isotopo", "helio-3", "helio-4"),
        "ISÓTOPOS",
        "Núcleo atómico · esquema"
    ),
    (
        "termica",
        ("radiacion termica", "infrarrojo", "infrarroja",
         "camara termica", "camara infrarroja"),
        "RADIACIÓN TÉRMICA",
        "Esquema electromagnético"
    ),
    (
        "adn",
        ("adn", "doble helice", "genetica"),
        "ADN",
        "Doble hélice · esquema"
    ),
    (
        "neurona",
        ("neurona", "sinapsis"),
        "NEURONAS",
        "Señales · esquema"
    ),
    (
        "sismica",
        ("terremoto", "sismo", "seismo"),
        "SISMOS",
        "Ondas · esquema"
    ),
    (
        "orbita",
        ("orbita", "planeta", "saturno", "exoplaneta"),
        "ÓRBITAS",
        "No a escala"
    ),
    (
        "magnetico",
        ("magnetismo", "campo magnetico", "iman"),
        "MAGNETISMO",
        "Campo · esquema"
    ),
    (
        "onda",
        ("ondas", "sonido", "frecuencia"),
        "ONDAS",
        "Representación conceptual"
    ),
    (
        "microbio",
        ("bacteria", "microorganismo", "celula"),
        "MICROSCOPÍA",
        "Ilustración"
    ),
    (
        "estrella",
        ("estrella", "galaxia", "agujero negro"),
        "ESPACIO",
        "Ilustración conceptual"
    ),
)


# ==========================================================
# RECONOCIMIENTO DE CONCEPTOS
# ==========================================================

def normalizar(s):

    s = unicodedata.normalize(
        "NFD",
        str(s).casefold()
    )

    s = "".join(
        c for c in s
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        s
    ).strip()


def contiene_concepto(texto, concepto):

    palabras = normalizar(texto).split()
    objetivo = normalizar(concepto).split()

    return bool(objetivo) and any(
        palabras[i:i + len(objetivo)] == objetivo

        for i in range(
            len(palabras) - len(objetivo) + 1
        )
    )


def concepto(texto):

    encontrados = [
        c for c in CATEGORIAS
        if contiene_concepto(texto, c[0])
    ]

    return (
        max(encontrados, key=lambda c: len(c[0]))
        if encontrados
        else None
    )


def esquema(texto):

    encontrados = [
        (len(termino), item)

        for item in ESQUEMAS
        for termino in item[1]

        if contiene_concepto(texto, termino)
    ]

    return (
        max(encontrados, key=lambda x: x[0])[1]
        if encontrados
        else None
    )


# ==========================================================
# TIPOGRAFÍA
# ==========================================================

def fuente_diagrama(tamano):

    rutas = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
    )

    for ruta in rutas:

        if Path(ruta).is_file():
            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# ==========================================================
# DIBUJAR ANIMACIONES CIENTÍFICAS
# ==========================================================

def dibujar_diagrama(tipo, progreso, ancho, alto):

    if tipo == "isotopos":
        # Representación original de núcleos (2p+1n frente a 2p+2n).
        # Cada fotograma muestra un diagrama científico preciso.
        return dibujar_isotopos(int(max(0, min(.999, progreso)) * 3), ancho, alto)

    imagen = Image.new(
        "RGB",
        (ancho, alto),
        (7, 20, 35)
    )

    dibujo = ImageDraw.Draw(imagen)

    x = ancho // 2
    y = alto // 2

    color = (99, 222, 244)
    dorado = (254, 190, 111)

    escala = min(
        ancho / 720,
        alto / 405
    )

    def radio(valor):
        return max(
            1,
            round(valor * escala)
        )

    fase = progreso * math.tau

    # ======================================
    # ADN
    # ======================================

    if tipo == "adn":

        lados = [
            [],
            []
        ]

        for i in range(54):

            yy = int(
                alto * (
                    0.22 + 0.55 * i / 53
                )
            )

            dx = int(
                ancho * 0.15
                * math.sin(i * 0.23 + fase)
            )

            lados[0].append(
                (x + dx, yy)
            )

            lados[1].append(
                (x - dx, yy)
            )

            if i % 5 == 0:

                dibujo.line(
                    (
                        x - dx,
                        yy,
                        x + dx,
                        yy
                    ),
                    fill=dorado,
                    width=radio(3)
                )

        for puntos in lados:

            dibujo.line(
                puntos,
                fill=color,
                width=radio(4),
                joint="curve"
            )

    # ======================================
    # ÓRBITAS
    # ======================================

    elif tipo in (
        "orbita",
        "estrella"
    ):

        dibujo.ellipse(
            (
                x - radio(24),
                y - radio(24),
                x + radio(24),
                y + radio(24)
            ),
            fill=dorado
        )

        for i, radio_orbita in enumerate(
            (0.22, 0.36)
        ):

            rx = int(
                ancho * radio_orbita
            )

            ry = int(
                alto * radio_orbita * 0.55
            )

            dibujo.ellipse(
                (
                    x - rx,
                    y - ry,
                    x + rx,
                    y + ry
                ),
                outline=color,
                width=radio(3)
            )

            angulo = (
                fase * (1 - i * 0.28)
                + i
            )

            px = x + int(
                rx * math.cos(angulo)
            )

            py = y + int(
                ry * math.sin(angulo)
            )

            dibujo.ellipse(
                (
                    px - radio(10),
                    py - radio(10),
                    px + radio(10),
                    py + radio(10)
                ),
                fill=dorado
            )

    # ======================================
    # SISMOS Y MAGNETISMO
    # ======================================

    elif tipo in (
        "sismica",
        "magnetico"
    ):

        for i in range(4):

            r = int(
                min(ancho, alto)
                * (
                    (progreso + i * 0.22) % 1
                )
                * 0.36
            )

            dibujo.ellipse(
                (
                    x - r,
                    y - r,
                    x + r,
                    y + r
                ),
                outline=color,
                width=radio(3)
            )

        dibujo.ellipse(
            (
                x - radio(12),
                y - radio(12),
                x + radio(12),
                y + radio(12)
            ),
            fill=dorado
        )

    # ======================================
    # MICROORGANISMOS Y NEURONAS
    # ======================================

    elif tipo in (
        "microbio",
        "neurona"
    ):

        puntos = [
            (
                int(ancho * t),
                int(
                    alto * (
                        0.5
                        + 0.12 * math.sin(fase + j)
                    )
                )
            )

            for j, t in enumerate(
                (0.2, 0.4, 0.6, 0.8)
            )
        ]

        dibujo.line(
            puntos,
            fill=color,
            width=radio(6)
        )

        for px, py in puntos:

            r = radio(22)

            dibujo.ellipse(
                (
                    px - r,
                    py - r,
                    px + r,
                    py + r
                ),
                fill=(29, 100, 126),
                outline=dorado,
                width=radio(3)
            )

    # ======================================
    # ONDAS
    # ======================================

    else:

        for j in (0, 1):

            puntos = [
                (
                    int(
                        ancho * (
                            0.1 + 0.8 * i / 100
                        )
                    ),
                    int(
                        y
                        + alto * (j * 0.13 - 0.05)
                        + alto * 0.12
                        * math.sin(
                            i * 0.15 - fase + j
                        )
                    )
                )

                for i in range(101)
            ]

            dibujo.line(
                puntos,
                fill=(
                    color
                    if j == 0
                    else dorado
                ),
                width=radio(4)
            )

    return imagen


# ==========================================================
# EJECUTAR COMANDOS
# ==========================================================

def ejecutar(comando, timeout=150):

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        timeout=timeout
    )

    if resultado.returncode:

        raise RuntimeError(
            resultado.stderr[-650:]
        )

    return resultado.stdout


def sondar(ruta):

    return json.loads(
        ejecutar(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                (
                    "format=duration:"
                    "stream=codec_type,width,height"
                ),
                "-of",
                "json",
                str(ruta)
            ],
            35
        )
    )


# ==========================================================
# CONSULTAS A SERVICIOS EXTERNOS
# ==========================================================

def metadatos_http(url, headers=None):

    cabeceras = {
        "User-Agent": AGENTE,
        "Accept": "application/json"
    }

    cabeceras.update(
        headers or {}
    )

    peticion = urllib.request.Request(
        url,
        headers=cabeceras
    )

    with abrir_commons(
        peticion,
        timeout=14
    ) as respuesta:

        return json.loads(
            respuesta.read(2_000_000)
        )


# ==========================================================
# VALIDAR LICENCIAS
# ==========================================================

def permiso_licencia(nombre):

    clave = normalizar(
        nombre
    ).replace(" ", "")

    if (
        clave.startswith("cc0")
        or clave in {
            "publicdomain",
            "pd",
            "pdold",
            "pdus"
        }
    ):
        return "libre"

    if (
        clave.startswith("ccby")
        and not any(
            x in clave
            for x in (
                "nc",
                "nd",
                "sa"
            )
        )
    ):
        return "atribucion"

    return None


# ==========================================================
# BUSCAR EN WIKIMEDIA COMMONS
# ==========================================================

def buscar_commons(
    consulta,
    pistas,
    formato
):

    tipo = (
        "video"
        if formato == "video"
        else "bitmap"
    )

    parametros = {
        "action": "query",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": f"filetype:{tipo} {consulta}",
        "gsrlimit": 18,
        "prop": "imageinfo",
        "iiprop": "url|mime|size|extmetadata",
        "format": "json",
        "formatversion": 2
    }

    if tipo == "bitmap":
        parametros["iiurlwidth"] = 1100

    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode(parametros)
    )

    try:

        datos = metadatos_http(
            url
        )

    except (
        OSError,
        ValueError
    ) as error:

        print(
            "Commons no disponible:",
            str(error)[:120],
            flush=True
        )

        return []

    salida = []

    for pagina in datos.get(
        "query", {}
    ).get("pages", []):

        info = next(
            iter(
                pagina.get(
                    "imageinfo",
                    []
                )
            ),
            None
        )

        if not info:
            continue

        mime = info.get(
            "mime",
            ""
        )

        if tipo == "video":

            permitidos = (
                "video/webm",
                "video/ogg",
                "video/mp4"
            )

        else:

            permitidos = (
                "image/jpeg",
                "image/png"
            )

        if mime not in permitidos:
            continue

        titulo = pagina.get(
            "title",
            ""
        )

        nombre = normalizar(
            titulo
        )

        if any(
            palabra in nombre
            for palabra in (
                "logo",
                "flag",
                "poster",
                "advert",
                "screenshot",
                "football"
            )
        ):
            continue

        if not any(
            normalizar(pista) in nombre
            for pista in pistas
        ):
            continue

        metadata = info.get(
            "extmetadata",
            {}
        )

        def extraer(campo):

            texto = metadata.get(
                campo,
                {}
            ).get("value", "")

            return re.sub(
                r"\s+",
                " ",
                html.unescape(
                    re.sub(
                        r"<[^>]+>",
                        " ",
                        texto
                    )
                )
            ).strip()

        licencia = extraer(
            "LicenseShortName"
        )

        clase = permiso_licencia(
            licencia
        )

        autor = (
            extraer("Artist")
            or "Wikimedia Commons"
        )

        licencia_url = extraer(
            "LicenseUrl"
        )

        fuente = info.get(
            "descriptionurl",
            ""
        )

        if tipo == "bitmap":

            archivo_url = (
                info.get("thumburl")
                or info.get("url")
                or ""
            )

        else:

            archivo_url = info.get(
                "url",
                ""
            )

        if not clase:
            continue

        if not fuente.startswith(
            "https://commons.wikimedia.org/"
        ):
            continue

        if not archivo_url.startswith(
            "https://upload.wikimedia.org/"
        ):
            continue

        if (
            clase == "atribucion"
            and (
                not extraer("Artist")
                or not licencia_url.startswith(
                    "https://"
                )
            )
        ):
            continue

        if tipo == "video":

            tamano = int(
                info.get("size")
                or MAX_DESCARGA + 1
            )

            if tamano > MAX_DESCARGA:
                continue

        salida.append({
            "origen": (
                "commons"
                if tipo == "video"
                else "commons_foto"
            ),
            "titulo": titulo,
            "autor": autor,
            "licencia": licencia,
            "licencia_url": licencia_url,
            "fuente": fuente,
            "url_archivo": archivo_url,
            "requiere_atribucion": (
                clase == "atribucion"
            ),
            "consulta": consulta
        })

    return salida[:8]


# ==========================================================
# BUSCAR CLIPS EN PEXELS
# ==========================================================

def buscar_pexels(consulta):

    clave = os.getenv(
        "PEXELS_API_KEY",
        ""
    ).strip()

    if not clave:
        return []

    url = (
        "https://api.pexels.com/v1/videos/search?"
        + urllib.parse.urlencode({
            "query": consulta,
            "per_page": 6
        })
    )

    try:

        datos = metadatos_http(
            url,
            {
                "Authorization": clave
            }
        )

    except (
        OSError,
        ValueError
    ) as error:

        print(
            "Pexels no disponible:",
            str(error)[:120],
            flush=True
        )

        return []

    salida = []

    for video in datos.get(
        "videos",
        []
    ):

        if float(
            video.get("duration") or 0
        ) < 4:
            continue

        formatos = [
            archivo

            for archivo in video.get(
                "video_files",
                []
            )

            if (
                archivo.get("file_type") == "video/mp4"

                and str(
                    archivo.get("link", "")
                ).startswith(
                    "https://videos.pexels.com/"
                )

                and 360 <= int(
                    archivo.get("height") or 0
                ) <= 1080
            )
        ]

        if not formatos:
            continue

        mejor = min(
            formatos,
            key=lambda archivo: abs(
                int(
                    archivo.get("height", 0)
                ) - 720
            )
        )

        salida.append({
            "origen": "pexels",
            "titulo": consulta,
            "autor": (
                video.get("user") or {}
            ).get(
                "name",
                "Pexels"
            ),
            "licencia": "Pexels License",
            "licencia_url": (
                "https://www.pexels.com/license/"
            ),
            "fuente": video.get(
                "url",
                ""
            ),
            "url_archivo": mejor["link"],
            "requiere_atribucion": False,
            "consulta": consulta
        })

    return salida


# ==========================================================
# DESCARGAR RECURSOS DE FORMA CONTROLADA
# ==========================================================

def descargar_seguro(asset, ruta):

    url = asset[
        "url_archivo"
    ]

    host = urllib.parse.urlsplit(
        url
    ).hostname

    if asset["origen"].startswith(
        "commons"
    ):

        permitidos = {
            "upload.wikimedia.org"
        }

    else:

        permitidos = {
            "videos.pexels.com"
        }

    if (
        urllib.parse.urlsplit(url).scheme != "https"
        or host not in permitidos
    ):

        raise ValueError(
            "Dominio de descarga no permitido"
        )

    peticion = urllib.request.Request(
        url,
        headers={
            "User-Agent": AGENTE
        }
    )

    with abrir_commons(
        peticion,
        timeout=30
    ) as respuesta:

        destino = urllib.parse.urlsplit(
            respuesta.geturl()
        )

        if (
            destino.scheme != "https"
            or destino.hostname not in permitidos
        ):

            raise ValueError(
                "Redirección de descarga no permitida"
            )

        total = 0

        with ruta.open("wb") as archivo:

            while True:

                bloque = respuesta.read(
                    262144
                )

                if not bloque:
                    break

                total += len(
                    bloque
                )

                if total > MAX_DESCARGA:

                    raise ValueError(
                        "Recurso demasiado grande"
                    )

                archivo.write(
                    bloque
                )

    if total < 5000:

        raise ValueError(
            "Recurso descargado vacío"
        )


# ==========================================================
# PREPARAR CLIPS
# ==========================================================

def preparar_clip(
    asset,
    ventana,
    carpeta,
    numero
):

    extension = (
        ".webm"
        if asset["origen"] == "commons"
        else ".mp4"
    )

    bruto = (
        carpeta
        / f"descarga_{numero}{extension}"
    )

    salida = (
        carpeta
        / f"recurso_{numero}.mp4"
    )

    descargar_seguro(
        asset,
        bruto
    )

    info = sondar(
        bruto
    )

    duracion = float(
        info.get(
            "format",
            {}
        ).get(
            "duration"
        ) or 0
    )

    if duracion < ventana["duracion"] + 0.05:

        raise ValueError(
            "Clip demasiado corto"
        )

    ancho = ventana["width"]
    alto = ventana["height"]

    filtro = (
        "fps=24,"
        f"scale={ancho}:{alto}:"
        "force_original_aspect_ratio=increase,"
        f"crop={ancho}:{alto},"
        "setsar=1,"
        "format=yuv420p"
    )

    ejecutar(
        [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(bruto),
            "-t",
            str(
                ventana["duracion"] + 0.15
            ),
            "-vf",
            filtro,
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "25",
            str(salida)
        ],
        160
    )

    return salida


# ==========================================================
# PREPARAR FOTOGRAFÍAS ANIMADAS
# ==========================================================

def preparar_foto(
    asset,
    ventana,
    carpeta,
    numero
):

    bruto = (
        carpeta
        / f"foto_{numero}.bin"
    )

    jpg = (
        carpeta
        / f"foto_{numero}.jpg"
    )

    salida = (
        carpeta
        / f"recurso_{numero}.mp4"
    )

    descargar_seguro(
        asset,
        bruto
    )

    ancho = ventana["width"]
    alto = ventana["height"]

    with Image.open(
        io.BytesIO(
            bruto.read_bytes()
        )
    ) as imagen:

        if imagen.format not in (
            "JPEG",
            "PNG"
        ):

            raise ValueError(
                "Formato de imagen no válido"
            )

        imagen = ImageOps.exif_transpose(
            imagen
        )

        if (
            imagen.width * imagen.height > 28_000_000
            or min(imagen.size) < 300
        ):

            raise ValueError(
                "Resolución de fotografía no válida"
            )

        foto = ImageOps.fit(
            imagen.convert("RGB"),
            (ancho, alto),
            Image.Resampling.LANCZOS
        )

        foto.save(
            jpg,
            quality=88
        )

    filtro = (
        "zoompan="
        "z='min(zoom+0.0007,1.06)':"
        "x='iw/2-iw/zoom/2':"
        "y='ih/2-ih/zoom/2':"
        "d=1:"
        f"s={ancho}x{alto}:"
        "fps=24,"
        "format=yuv420p"
    )

    ejecutar(
        [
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
            str(jpg),
            "-t",
            str(
                ventana["duracion"] + 0.14
            ),
            "-vf",
            filtro,
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "25",
            str(salida)
        ],
        160
    )

    return salida


# ==========================================================
# CREAR MP4 DE UNA ANIMACIÓN CIENTÍFICA
# ==========================================================

def preparar_animacion(
    ventana,
    definicion,
    carpeta,
    numero
):

    ancho = ventana["width"]
    alto = ventana["height"]
    duracion = ventana["duracion"]

    ancho_animacion = min(
        720,
        ancho
    )

    alto_animacion = round(
        alto * ancho_animacion / ancho
    )

    salida = (
        carpeta
        / f"recurso_{numero}.mp4"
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
        f"{ancho_animacion}x{alto_animacion}",
        "-r",
        "12",
        "-i",
        "-",
        "-an",
        "-vf",
        (
            f"scale={ancho}:{alto},"
            "format=yuv420p"
        ),
        "-r",
        "24",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "25",
        str(salida)
    ]

    proceso = subprocess.Popen(
        comando,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    try:

        total_frames = math.ceil(
            duracion * 12
        )

        for n in range(total_frames):

            imagen = dibujar_diagrama(
                definicion[0],
                n / max(
                    1,
                    total_frames - 1
                ),
                ancho_animacion,
                alto_animacion
            )

            dibujo = ImageDraw.Draw(
                imagen
            )

            dibujo.text(
                (
                    ancho_animacion // 2,
                    17
                ),
                definicion[2],
                font=fuente_diagrama(
                    max(
                        12,
                        alto_animacion // 18
                    )
                ),
                fill=(238, 250, 255),
                anchor="mt"
            )

            dibujo.text(
                (
                    ancho_animacion // 2,
                    alto_animacion - 12
                ),
                definicion[3],
                font=fuente_diagrama(
                    max(
                        10,
                        alto_animacion // 27
                    )
                ),
                fill=(164, 230, 239),
                anchor="mb"
            )

            proceso.stdin.write(
                imagen.tobytes()
            )

        proceso.stdin.close()

        error = proceso.stderr.read().decode(
            "utf-8",
            "replace"
        )

        if proceso.wait(timeout=75):

            raise RuntimeError(
                "FFmpeg animación: "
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
        or salida.stat().st_size < 2500
    ):

        raise ValueError(
            "Animación vacía"
        )

    return salida


# ==========================================================
# CALCULAR TIEMPOS DE LAS FRASES
# ==========================================================

def frases_intervalos(
    texto,
    inicio,
    fin
):

    frases = [
        frase.strip()

        for frase in re.split(
            r"(?<=[.!?;:])\s+",
            re.sub(
                r"\s+",
                " ",
                texto
            )
        )

        if frase.strip()
    ]

    pesos = [
        max(
            1,
            len(frase.split())
        )

        for frase in frases
    ]

    total = sum(
        pesos
    )

    if not total or fin <= inicio:
        return []

    usado = 0
    salida = []

    for frase, peso in zip(
        frases,
        pesos
    ):

        comienzo = (
            inicio
            + (fin - inicio)
            * usado / total
        )

        usado += peso

        final = (
            inicio
            + (fin - inicio)
            * usado / total
        )

        salida.append(
            (
                comienzo,
                final,
                frase
            )
        )

    return salida


# ==========================================================
# EVITAR RECURSOS SOLAPADOS
# ==========================================================

def no_cruza(
    primero,
    segundo,
    margen=0.35
):

    return (
        primero["inicio"]
        + primero["duracion"]
        + margen
        <= segundo["inicio"]

        or

        segundo["inicio"]
        + segundo["duracion"]
        + margen
        <= primero["inicio"]
    )


# ==========================================================
# PLANIFICAR RECURSOS VISUALES
# ==========================================================

def planificar(
    tipo,
    duracion,
    texto,
    formato="cientifico",
    timeline=None
):

    if tipo == "short":

        if formato.startswith("clasico"):

            region = (
                540,
                240,
                70
            )

        else:

            region = (
                540,
                590,
                120
            )

        secciones = [
            (
                "short",
                0.4,
                max(
                    0.5,
                    duracion - 0.4
                ),
                texto
            )
        ]

        limites = {
            "clip": 3,
            "animacion": 1,
            "fotografia": 3
        }

    else:

        region = (
            1280,
            720,
            0
        )

        secciones_timeline = (
            timeline or {}
        ).get(
            "secciones",
            []
        )

        if len(secciones_timeline) != 9:

            raise ValueError(
                "El documental necesita nueve "
                "secciones en timeline.json"
            )

        secciones = [
            (
                i,

                float(
                    secciones_timeline[i][
                        "inicio_segundos"
                    ]
                ),

                float(
                    secciones_timeline[i].get(
                        "fin_voz_segundos",
                        secciones_timeline[i][
                            "fin_seccion_segundos"
                        ]
                    )
                ),

                secciones_timeline[i].get(
                    "texto",
                    ""
                )
            )

            for i in range(1, 8)
        ]

        limites = {
            "clip": 7,
            "animacion": 7,
            "fotografia": 12
        }

    pendientes = []

    contadores = {
        clave: 0
        for clave in limites
    }

    por_capitulo = {}

    for (
        seccion,
        desde,
        hasta,
        guion
    ) in secciones:

        fragmentos = frases_intervalos(
            guion,
            desde,
            hasta
        )

        for numero_frase, (
            inicio,
            final,
            frase
        ) in enumerate(fragmentos):

            categoria = concepto(
                frase
            )

            definicion = esquema(
                frase
            )

            if not categoria and not definicion:
                continue

            posibles = [
                (
                    "clip",
                    categoria,
                    (
                        2.9
                        if tipo == "short"
                        else 4.5
                    )
                ),

                (
                    "fotografia",
                    categoria,
                    (
                        2.9
                        if tipo == "short"
                        else 4.5
                    )
                ),

                (
                    "animacion",
                    definicion,
                    (
                        2.8
                        if tipo == "short"
                        else 4.4
                    )
                )
            ]

            # Alternar prioridades por frase.

            turno = numero_frase % 3

            posibles = (
                posibles[turno:]
                + posibles[:turno]
            )

            for (
                clase,
                dato,
                duracion_maxima
            ) in posibles:

                if not dato:
                    continue

                if contadores[clase] >= limites[clase]:
                    continue

                if tipo == "largo":

                    limite_capitulo = (
                        2
                        if clase == "fotografia"
                        else 1
                    )

                    if por_capitulo.get(
                        (seccion, clase),
                        0
                    ) >= limite_capitulo:

                        continue

                longitud = min(
                    duracion_maxima,
                    final - inicio - 0.2
                )

                minimo = (
                    2.1
                    if clase == "clip"
                    else 1.7
                )

                if longitud < minimo:
                    continue

                ventana = {
                    "clase": clase,

                    "inicio": round(
                        inicio + 0.12,
                        3
                    ),

                    "duracion": round(
                        longitud,
                        3
                    ),

                    "width": region[0],

                    "height": region[1],

                    "y": region[2],

                    "seccion": seccion,

                    "frase_narrada": frase[:260],

                    "alineacion": (
                        "estimada_por_palabras"
                    ),

                    "consulta": (
                        categoria[1]
                        if categoria
                        else ""
                    ),

                    "pistas": (
                        categoria[2]
                        if categoria
                        else ()
                    ),

                    "esquema": (
                        definicion
                        if definicion
                        else None
                    )
                }

                if not all(
                    no_cruza(
                        ventana,
                        otro,
                        0.4
                    )
                    for otro in pendientes
                ):
                    continue

                pendientes.append(
                    ventana
                )

                contadores[clase] += 1

                clave_capitulo = (
                    seccion,
                    clase
                )

                por_capitulo[
                    clave_capitulo
                ] = (
                    por_capitulo.get(
                        clave_capitulo,
                        0
                    )
                    + 1
                )

    return sorted(
        pendientes,
        key=lambda item: item["inicio"]
    )


# ==========================================================
# GENERAR CRÉDITOS
# ==========================================================

def credito(recurso):

    if recurso["origen"] == "pexels":

        return (
            f"Pexels — {recurso['autor']}: "
            f"{recurso['fuente']}"
        )

    def limpiar(texto):

        return (
            str(texto)
            .replace(" — ", " - ")
            .replace("\n", " ")
            .strip()
        )

    campos = (
        "titulo",
        "autor",
        "licencia",
        "licencia_url",
        "fuente"
    )

    return (
        "Wikimedia Commons: "
        + " — ".join(
            limpiar(recurso[campo])
            for campo in campos
        )
    )


# ==========================================================
# COMBINAR LOS RECURSOS CON EL MP4
# ==========================================================

def mezclar(
    video,
    lista,
    salida,
    ancho,
    alto
):

    comando = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(video)
    ]

    for recurso in lista:

        comando += [
            "-i",
            str(
                recurso["archivo_local"]
            )
        ]

    filtros = []

    anterior = "[0:v]"

    for i, recurso in enumerate(
        lista,
        1
    ):

        inicio = recurso[
            "inicio"
        ]

        final = round(
            inicio + recurso["duracion"],
            3
        )

        filtros.append(
            f"[{i}:v]"
            f"setpts=PTS-STARTPTS+{inicio}/TB"
            f"[p{i}]"
        )

        filtros.append(
            f"{anterior}[p{i}]"
            f"overlay=x=0:y={recurso['y']}:"
            f"enable='between(t,{inicio},{final})':"
            "eof_action=pass:"
            "repeatlast=0"
            f"[o{i}]"
        )

        anterior = f"[o{i}]"

    ejecutar(
        comando + [
            "-filter_complex",
            ";".join(filtros),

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

            str(salida)
        ],
        1600
    )

    original = sondar(
        video
    )

    nuevo = sondar(
        salida
    )

    pistas = nuevo.get(
        "streams",
        []
    )

    if not any(
        pista.get("codec_type") == "audio"
        for pista in pistas
    ):

        raise RuntimeError(
            "El MP4 perdió la pista de audio"
        )

    if not any(
        (
            pista.get("codec_type") == "video"

            and pista.get("width") == ancho

            and pista.get("height") == alto
        )
        for pista in pistas
    ):

        raise RuntimeError(
            "Resolución incorrecta del MP4"
        )

    diferencia = abs(
        float(
            nuevo["format"]["duration"]
        )
        - float(
            original["format"]["duration"]
        )
    )

    if diferencia > 0.5:

        raise RuntimeError(
            "La duración del MP4 ha cambiado"
        )


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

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
    # SEGURIDAD DEL CANAL
    # ======================================

    if os.getenv(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "Este módulo solo está destinado "
            "a Dato Nebular"
        )

    # ======================================
    # ARCHIVOS PARA SHORTS
    # ======================================

    if args.tipo == "short":

        carpeta = (
            RAIZ / "videos"
        )

        video = (
            carpeta / "short.mp4"
        )

        descripcion = (
            RAIZ
            / "guiones"
            / "descripcion.txt"
        )

        creditos = (
            carpeta / "creditos.txt"
        )

        guion = (
            RAIZ
            / "guiones"
            / "guion.txt"
        ).read_text(
            encoding="utf-8"
        )

        formato = json.loads(
            (
                carpeta
                / "formato_nebular.json"
            ).read_text(
                encoding="utf-8"
            )
        ).get(
            "formato",
            "cientifico"
        )

        timeline = None

    # ======================================
    # ARCHIVOS PARA DOCUMENTALES
    # ======================================

    else:

        carpeta = (
            RAIZ
            / "videos_largos"
            / "trabajo"
        )

        video = (
            carpeta / "documental.mp4"
        )

        descripcion = (
            carpeta / "descripcion.txt"
        )

        creditos = (
            carpeta / "creditos_imagenes.txt"
        )

        timeline = json.loads(
            (
                carpeta
                / "audio"
                / "timeline.json"
            ).read_text(
                encoding="utf-8"
            )
        )

        guion = ""

        formato = "largo"

    # ======================================
    # VALIDACIONES INICIALES
    # ======================================

    if (
        not video.is_file()
        or not descripcion.is_file()
    ):

        raise FileNotFoundError(
            "Faltan el vídeo o la descripción"
        )

    info = sondar(
        video
    )

    duracion = float(
        info["format"]["duration"]
    )

    if args.tipo == "short":

        ancho = 540
        alto = 960

    else:

        ancho = 1280
        alto = 720

    if not any(
        pista.get("codec_type") == "audio"
        for pista in info.get("streams", [])
    ):

        raise ValueError(
            "El vídeo de entrada no tiene audio"
        )

    descripcion_original = (
        descripcion.read_text(
            encoding="utf-8"
        ).strip()
    )

    if not descripcion_original:

        raise ValueError(
            "Descripción vacía"
        )

    # ======================================
    # PLANIFICAR RECURSOS
    # ======================================

    plan = planificar(
        args.tipo,
        duracion,
        guion,
        str(formato),
        timeline
    )

    informe = {
        "canal": "dato_nebular",

        "formato": args.tipo,

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "modo": "motor_base_visual",

        "clips_planificados": sum(
            item["clase"] == "clip"
            for item in plan
        ),

        "fotos_planificadas": sum(
            item["clase"] == "fotografia"
            for item in plan
        ),

        "esquemas_planificados": sum(
            item["clase"] == "animacion"
            for item in plan
        ),

        "clips_incorporados": 0,

        "fotos_incorporadas": 0,

        "animaciones_incorporadas": 0,

        "clips": [],

        "fotografias": [],

        "animaciones": [],

        "avisos": [],

        "precision_sincronizacion": (
            "estimada_por_palabras"
        ),

        "tiempos_audio_precisos": False
    }

    usados = set()
    insertados = []
    banco_visual = CacheConsultas()

    # ======================================
    # PREPARAR TODOS LOS RECURSOS
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="visual_nebular_",
        dir=carpeta
    ) as temporal_nombre:

        temporal = Path(
            temporal_nombre
        )

        for numero, ventana in enumerate(
            plan
        ):

            clase = ventana[
                "clase"
            ]

            # ==================================
            # BUSCAR RECURSOS EXTERNOS
            # ==================================

            if clase == "animacion":
                candidatos = [None]
            else:
                if clase == "clip":
                    candidatos = banco_visual.obtener(
                        ("pexels", ventana["consulta"]),
                        buscar_pexels, ventana["consulta"]
                    )
                else:
                    candidatos = []

                tipo_commons = (
                    "video" if clase == "clip" else "bitmap"
                )
                clave_commons = (
                    "commons", ventana["consulta"],
                    tuple(ventana["pistas"]), tipo_commons
                )
                candidatos += banco_visual.obtener(
                    clave_commons, buscar_commons,
                    ventana["consulta"], ventana["pistas"],
                    tipo_commons
                )
                candidatos = ordenar_candidatos(
                    candidatos,
                    ventana["frase_narrada"],
                    ventana["consulta"],
                    usados
                )

                # Una consulta específica sólo cuando la imagen base
                # no demuestra ni por título el concepto de la escena.
                # Se cachea por consulta dentro de esta misma ejecución.
                if clase == "fotografia":
                    extra = consulta_contextual(
                        ventana["frase_narrada"], ventana["consulta"]
                    )
                    if extra:
                        consulta_extra, pistas_extra = extra
                        palabras_extra = terminos(consulta_extra)
                        cubierto = any(
                            terminos(c.get("titulo", "")) & palabras_extra
                            for c in candidatos
                            if str(c.get("origen", "")).startswith("commons")
                        )
                        if not cubierto:
                            nuevos = banco_visual.obtener(
                                ("commons", consulta_extra,
                                 tuple(pistas_extra), "bitmap"),
                                buscar_commons,
                                consulta_extra, pistas_extra, "bitmap"
                            )
                            candidatos = ordenar_candidatos(
                                nuevos + candidatos,
                                ventana["frase_narrada"],
                                consulta_extra,
                                usados
                            )
                            if nuevos:
                                informe["avisos"].append(
                                    "DN-39: consulta temática para "
                                    + ventana["frase_narrada"][:70]
                                )

            elegido = None

            # ==================================
            # PROBAR CANDIDATOS
            # ==================================

            for candidato in candidatos[:8]:

                if (
                    candidato
                    and candidato["fuente"] in usados
                ):
                    continue

                try:

                    if clase == "animacion":

                        local = preparar_animacion(
                            ventana,
                            ventana["esquema"],
                            temporal,
                            numero
                        )

                        elegido = {
                            **ventana,

                            "origen": (
                                "generado_localmente"
                            ),

                            "titulo": (
                                ventana["esquema"][2]
                            ),

                            "archivo_local": local
                        }

                    else:

                        linea_credito = credito(
                            candidato
                        )

                        anteriores = [
                            credito(item)

                            for item in insertados

                            if item["clase"] != "animacion"
                        ]

                        nuevos_creditos = (
                            anteriores
                            + [linea_credito]
                        )

                        descripcion_propuesta = (
                            descripcion_original
                            + "\n\n"
                            + "Recursos audiovisuales:\n"
                            + "\n".join(
                                nuevos_creditos
                            )
                        )

                        if len(
                            descripcion_propuesta.encode(
                                "utf-8"
                            )
                        ) > MAX_DESC:

                            raise ValueError(
                                "No caben los créditos "
                                "en YouTube"
                            )

                        if clase == "clip":

                            local = preparar_clip(
                                candidato,
                                ventana,
                                temporal,
                                numero
                            )

                        else:

                            local = preparar_foto(
                                candidato,
                                ventana,
                                temporal,
                                numero
                            )

                        elegido = {
                            **ventana,
                            **candidato,

                            "archivo_local": local
                        }

                    break

                except (
                    OSError,
                    ValueError,
                    RuntimeError,
                    subprocess.TimeoutExpired
                ) as error:

                    informe["avisos"].append(
                        "Recurso "
                        + clase
                        + " descartado: "
                        + str(error)[:110]
                    )

            # ==================================
            # RESPALDO: ESQUEMA LOCAL
            # ==================================

            if (
                not elegido
                and clase != "animacion"
                and ventana["esquema"]
            ):

                try:

                    local = preparar_animacion(
                        ventana,
                        ventana["esquema"],
                        temporal,
                        numero
                    )

                    elegido = {
                        **ventana,

                        "clase": "animacion",

                        "origen": (
                            "generado_localmente"
                        ),

                        "titulo": (
                            ventana["esquema"][2]
                        ),

                        "archivo_local": local
                    }

                    informe["avisos"].append(
                        "Sin recurso externo; "
                        "se utilizó un esquema local"
                    )

                except (
                    OSError,
                    ValueError,
                    RuntimeError,
                    subprocess.TimeoutExpired
                ) as error:

                    informe["avisos"].append(
                        "Esquema de respaldo "
                        "no disponible: "
                        + str(error)[:110]
                    )

            # ==================================
            # GUARDAR RECURSO ELEGIDO
            # ==================================

            if elegido:

                insertados.append(
                    elegido
                )

                if elegido["clase"] != "animacion":

                    usados.add(
                        elegido["fuente"]
                    )

        # ======================================
        # MEZCLAR RECURSOS
        # ======================================

        if insertados:

            temporal_mp4 = (
                temporal
                / "resultado.mp4"
            )

            try:

                mezclar(
                    video,
                    insertados,
                    temporal_mp4,
                    ancho,
                    alto
                )

            except (
                OSError,
                ValueError,
                RuntimeError,
                subprocess.TimeoutExpired
            ) as error:

                informe["avisos"].append(
                    "Montaje adicional no aplicado: "
                    + str(error)[:260]
                )

            else:

                externos = [
                    item

                    for item in insertados

                    if item["clase"] != "animacion"
                ]

                # ==================================
                # PREPARAR CRÉDITOS
                # ==================================

                if externos:

                    bloque_creditos = "\n".join(
                        credito(item)
                        for item in externos
                    )

                    nueva_descripcion = (
                        descripcion_original
                        + "\n\n"
                        + "Recursos audiovisuales:\n"
                        + bloque_creditos
                        + "\n"
                    )

                    creditos_actuales = (
                        creditos.read_text(
                            encoding="utf-8"
                        )
                        if creditos.is_file()
                        else ""
                    )

                    nuevos_creditos = (
                        creditos_actuales.rstrip()
                        + "\n"
                        + bloque_creditos
                        + "\n"
                    )

                    if len(
                        nueva_descripcion.encode(
                            "utf-8"
                        )
                    ) > MAX_DESC:

                        raise ValueError(
                            "Créditos excesivos; "
                            "no se modifica el MP4"
                        )

                    archivo_descripcion = (
                        temporal
                        / "descripcion.tmp"
                    )

                    archivo_creditos = (
                        temporal
                        / "creditos.tmp"
                    )

                    archivo_descripcion.write_text(
                        nueva_descripcion,
                        encoding="utf-8"
                    )

                    archivo_creditos.write_text(
                        nuevos_creditos,
                        encoding="utf-8"
                    )

                else:

                    archivo_descripcion = None
                    archivo_creditos = None

                # ==================================
                # GUARDAR VÍDEO FINAL
                # ==================================

                os.replace(
                    temporal_mp4,
                    video
                )

                if externos:

                    os.replace(
                        archivo_descripcion,
                        descripcion
                    )

                    os.replace(
                        archivo_creditos,
                        creditos
                    )

                # ==================================
                # DN-40 - FOTO VERIFICADA PARA MINIATURAS
                # ==================================
                # Solo se conserva una foto que efectivamente
                # quedo incorporada al MP4 y cuyos creditos
                # acabamos de incluir en la descripcion.
                if args.tipo == "short":
                    fotografias = [
                        x for x in insertados
                        if x["clase"] == "fotografia"
                        and x.get("fuente")
                        and x.get("archivo_local")
                    ]
                    fotografias.sort(
                        key=lambda x: -int(x.get("puntuacion_visual", 0))
                    )
                    for candidata in fotografias:
                        indice_foto = Path(
                            candidata["archivo_local"]
                        ).stem.removeprefix("recurso_")
                        if not indice_foto.isdecimal():
                            continue
                        foto = temporal / f"foto_{indice_foto}.jpg"
                        if not foto.is_file():
                            continue
                        try:
                            temporal_foto = (
                                carpeta / "portada_fuente_dn40.tmp"
                            )
                            temporal_foto.write_bytes(foto.read_bytes())
                            os.replace(
                                temporal_foto,
                                carpeta / "portada_fuente_dn40.jpg"
                            )
                            informe["imagen_portada_dn40"] = {
                                "titulo": candidata.get("titulo", ""),
                                "fuente": candidata["fuente"],
                                "licencia": candidata.get("licencia", ""),
                                "autor": candidata.get("autor", ""),
                                "frase": candidata.get("frase_narrada", ""),
                            }
                            break
                        except OSError as error:
                            informe["avisos"].append(
                                "DN-40: foto de portada no exportada: "
                                + str(error)[:100]
                            )

                # ==================================
                # REGISTRAR RESULTADOS
                # ==================================

                for recurso in insertados:

                    clase_recurso = recurso[
                        "clase"
                    ]

                    campo = {
                        "clip": "clips",

                        "fotografia": "fotografias",

                        "animacion": "animaciones"
                    }[clase_recurso]

                    informe[campo].append({
                        clave: valor

                        for clave, valor in recurso.items()

                        if clave not in (
                            "archivo_local",
                            "url_archivo",
                            "esquema",
                            "pistas"
                        )
                    })

                informe[
                    "clips_incorporados"
                ] = len(
                    informe["clips"]
                )

                informe[
                    "fotos_incorporadas"
                ] = len(
                    informe["fotografias"]
                )

                informe[
                    "animaciones_incorporadas"
                ] = len(
                    informe["animaciones"]
                )

    informe["seleccion_visual"] = {
        "sistema": "DN-39",
        "consultas_repetidas_evitadas": banco_visual.consultas_evitadas,
        "recursos_confirmados": (
            informe["clips_incorporados"]
            + informe["fotos_incorporadas"]
        ),
        "nota": "Coincidencia por metadatos, no inspeccion semantica de la imagen",
    }

    # ======================================
    # GUARDAR INFORME
    # ======================================

    ruta_informe = (
        carpeta
        / "informe_clips_nebular.json"
    )

    ruta_informe.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        "Visuales base: "
        f"{informe['clips_incorporados']} clips, "
        f"{informe['fotos_incorporadas']} fotografías y "
        f"{informe['animaciones_incorporadas']} animaciones",
        flush=True
    )


if __name__ == "__main__":
    main()
