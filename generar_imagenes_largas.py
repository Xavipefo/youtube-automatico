"""Visuales por capitulo para los documentales largos de Dato Nebular.

Entradas: videos_largos/trabajo/{tema.json,audio/timeline.json}
Salidas: imagenes/, plan_visual.json, creditos_imagenes.txt,
         revision_visual.txt y control_calidad.json.
No modifica los Shorts, no genera MP4 y no publica.
"""

import hashlib
import html
import io
import json
import math
import os
import random
import re
import shutil
import tempfile
import time
import unicodedata
import urllib.parse
import urllib.request

from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from seleccion_visual_nebular import CacheConsultas, consultas_documental, ordenar_candidatos

from generar_presentacion_larga import (
    capitulos_youtube,
    crear_descripcion,
    creditos_fotos,
    titulos_y_textos,
)


RAIZ = Path(__file__).resolve().parent
TRABAJO = RAIZ / "videos_largos" / "trabajo"

TEMA = TRABAJO / "tema.json"
TIMELINE = TRABAJO / "audio" / "timeline.json"

IMAGENES = TRABAJO / "imagenes"
PLAN = TRABAJO / "plan_visual.json"
CREDITOS = TRABAJO / "creditos_imagenes.txt"
REVISION = TRABAJO / "revision_visual.txt"
CONTROL = TRABAJO / "control_calidad.json"

ANCHO, ALTO = 1280, 720

SEGUNDOS_ESCENA = 7.0
SEGUNDOS_PANTALLA_FINAL = 20.0

MAX_FOTOS = 6
MAX_RESULTADOS = 12
LIMITE_DESCRIPCION_PREVISTA = 4700
MAX_BYTES_IMAGEN = 9_000_000

AGENTE = os.getenv(
    "COMMONS_USER_AGENT",
    (
        "DatoNebularDocumentales/1.0 "
        "(revision editorial manual; "
        "https://github.com/Xavipefo/youtube-automatico)"
    ),
)


# ==========================================
# BUSQUEDAS ESPECIFICAS POR CAPITULO
# ==========================================

# Cada lista tiene siete consultas.
# Corresponden a los siete capitulos del documental.
#
# La apertura y la conclusion utilizan
# ilustraciones propias.

CONSULTAS = {

    "agujeros-negros": [
        "black hole gravity",
        "black hole event horizon",
        "gravitational lensing black hole",
        "black hole accretion disk",
        "M87 black hole Event Horizon Telescope",
        "Hawking radiation black hole",
        "Sagittarius A black hole",
    ],

    "oceano-profundo": [
        "ocean depth zones",
        "deep sea pressure",
        "bioluminescent deep sea fish",
        "hydrothermal vent ocean",
        "deep sea food web",
        "underwater ROV exploration",
        "deep ocean ecosystem",
    ],

    "memoria-cerebro": [
        "brain memory neurons",
        "learning neuron synapse",
        "human hippocampus brain",
        "synaptic plasticity neurons",
        "brain memory forgetting",
        "false memory brain",
        "neuroscience brain research",
    ],

    "voyager": [
        "Voyager spacecraft NASA",
        "Voyager gravitational assist trajectory",
        "Voyager Jupiter Saturn",
        "Voyager deep space antenna",
        "Voyager radioisotope generator",
        "Voyager heliosphere",
        "Voyager interstellar space",
    ],

    "exoplanetas": [
        "exoplanet star imaging",
        "exoplanet transit graph",
        "radial velocity exoplanet",
        "exoplanet mass radius",
        "exoplanet transmission spectrum",
        "habitable zone exoplanet",
        "exoplanet discovery telescope",
    ],

    "superconductores": [
        "electrical wire resistance",
        "superconductivity experiment",
        "superconductor history laboratory",
        "Meissner effect magnetic levitation",
        "superconductor cryogenic",
        "superconducting magnet MRI",
        "superconductivity research laboratory",
    ],

    "terremotos": [
        "geological fault earthquake",
        "tectonic plate stress",
        "seismic waves earthquake",
        "earthquake magnitude intensity",
        "seismograph earthquake",
        "earthquake prediction seismic",
        "earthquake resistant building engineering",
    ],

    "inteligencia-artificial": [
        "machine learning computer",
        "training data artificial intelligence",
        "artificial neural network",
        "large language model tokens",
        "artificial intelligence hallucination",
        "AI model evaluation",
        "artificial intelligence research computer",
    ],
}


# ==========================================
# FILTROS DE BUSQUEDA
# ==========================================

VACIAS = {
    "the",
    "with",
    "from",
    "and",
    "of",
    "in",
    "for",
    "a",
    "an",
    "image",
    "photo",
    "nasa",
    "noaa",
    "science",
    "diagram",
    "model",
    "illustration",
    "research",
    "artificial",
    "computer",
    "space",
    "brain",
}

BLOQUEOS = (
    "logo",
    "flag",
    "meme",
    "poster",
    "advertisement",
    "watermark",
    "screenshot",
)


# ==========================================
# LIMPIAR HTML
# ==========================================

class TextoHTML(HTMLParser):

    def __init__(self):
        super().__init__()
        self.partes = []

    def handle_data(self, dato):
        self.partes.append(dato)


def texto_html(valor):

    p = TextoHTML()
    p.feed(str(valor or ""))

    return re.sub(
        r"\s+",
        " ",
        html.unescape(" ".join(p.partes))
    ).strip()


def metadata(meta, campo):

    return texto_html(
        meta.get(campo, {}).get("value", "")
    )


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):

    s = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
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


# ==========================================
# GUARDAR JSON
# ==========================================

def guardar_json(ruta, valor):

    temporal = ruta.with_name(
        ruta.name + ".tmp"
    )

    temporal.write_text(
        json.dumps(
            valor,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    os.replace(temporal, ruta)


# ==========================================
# CARGAR DOCUMENTAL
# ==========================================

def cargar():

    tema = json.loads(
        TEMA.read_text(encoding="utf-8")
    )

    timeline = json.loads(
        TIMELINE.read_text(encoding="utf-8")
    )

    secciones = timeline["secciones"]

    duracion = float(
        timeline["duracion_total_segundos"]
    )

    if (
        not isinstance(tema, dict)
        or not tema.get("id")
        or not tema.get("tema")
    ):

        raise ValueError(
            "tema.json incompleto"
        )

    if (
        not isinstance(secciones, list)
        or len(secciones) != 9
    ):

        raise ValueError(
            "El documental necesita nueve secciones"
        )

    estructura = (
        ["apertura"]
        + ["capitulo"] * 7
        + ["cierre"]
    )

    if [
        s.get("tipo") for s in secciones
    ] != estructura:

        raise ValueError(
            "Orden incorrecto de secciones"
        )

    if (
        not math.isfinite(duracion)
        or not 600 <= duracion <= 900
    ):

        raise ValueError(
            "Narracion fuera de 10-15 minutos"
        )

    # ======================================
    # VALIDAR TIEMPOS
    # ======================================

    anterior = 0.0

    for sec in secciones:

        inicio = float(
            sec["inicio_segundos"]
        )

        fin = float(
            sec["fin_seccion_segundos"]
        )

        if (
            not math.isfinite(inicio)
            or not math.isfinite(fin)
            or abs(inicio - anterior) > 0.15
            or fin <= inicio
            or not isinstance(
                sec.get("titulo"),
                str
            )
            or not sec["titulo"].strip()
            or not isinstance(
                sec.get("texto"),
                str
            )
            or not sec["texto"].strip()
        ):

            raise ValueError(
                "Timeline o texto de capitulo incorrecto"
            )

        anterior = fin

    if (
        abs(anterior - duracion) > 0.15
        or duracion - float(
            secciones[-1]["inicio_segundos"]
        ) < 20
    ):

        raise ValueError(
            "Timeline incompleta "
            "o conclusion demasiado corta"
        )

    return tema, timeline, secciones, duracion


# ==========================================
# ELEGIR CONSULTAS DEL DOCUMENTAL
# ==========================================

def consultas_capitulo(tema):

    # Los temas nuevos pueden incluir
    # busquedas_capitulos en tema.json.
    #
    # Si no existen consultas especificas,
    # se utilizara solamente arte conceptual.

    busquedas = tema.get(
        "busquedas_capitulos",
        CONSULTAS.get(
            tema["id"],
            []
        )
    )

    if (
        not isinstance(busquedas, list)
        or len(busquedas) != 7
    ):

        consultas = consultas_documental(tema, [])
        if any(consultas):
            print(
                "DN-39: consultas contextuales basadas en "
                "el banco visual del tema y sus capitulos.",
                flush=True
            )
        else:
            print(
                "AVISO: sin fuentes visuales tematicas; "
                "se usara arte conceptual.",
                flush=True
            )
        return consultas

    return [
        q.strip()[:110]
        if isinstance(q, str)
        else ""
        for q in busquedas
    ]


# ==========================================
# DESCARGAS DE WIKIMEDIA
# ==========================================

def solicitar(url, limite):

    permitidos = {
        "commons.wikimedia.org",
        "upload.wikimedia.org",
    }

    if (
        urllib.parse.urlsplit(url).hostname
        not in permitidos
    ):

        raise ValueError(
            "Origen externo no autorizado"
        )

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": AGENTE,
            "Accept": "application/json,image/*",
        }
    )

    with urllib.request.urlopen(
        req,
        timeout=22
    ) as respuesta:

        destino = urllib.parse.urlsplit(
            respuesta.geturl()
        ).hostname

        if destino not in permitidos:

            raise ValueError(
                "Redireccion no autorizada"
            )

        datos = respuesta.read(
            limite + 1
        )

    if len(datos) > limite:

        raise ValueError(
            "Archivo demasiado grande"
        )

    return datos


# ==========================================
# COMPROBAR LICENCIAS
# ==========================================

def licencia(meta):

    nombre = re.sub(
        r"\s+",
        " ",
        metadata(
            meta,
            "LicenseShortName"
        ).upper().replace("-", " ")
    ).strip()

    url = metadata(
        meta,
        "LicenseUrl"
    ).rstrip("/") + "/"

    if (
        nombre in {"CC0", "CC0 1.0"}
        and url == (
            "https://creativecommons.org/"
            "publicdomain/zero/1.0/"
        )
    ):

        return "CC0 1.0", url

    for version in ("3.0", "4.0"):

        if (
            nombre == f"CC BY {version}"
            and url == (
                "https://creativecommons.org/"
                f"licenses/by/{version}/"
            )
        ):

            return nombre, url

    return None


# ==========================================
# MEDIR RELEVANCIA DE UNA IMAGEN
# ==========================================

def puntuacion(
    titulo,
    descripcion,
    consulta
):

    nombre = normalizar(
        titulo.replace(
            "File:",
            ""
        ).replace(
            "_",
            " "
        )
    )

    if any(
        b in nombre
        for b in BLOQUEOS
    ):

        return 0

    palabras = {
        w
        for w in normalizar(consulta).split()

        if (
            len(w) >= 3
            and w not in VACIAS
        )
    }

    if not palabras:
        return 0

    en_titulo = palabras.intersection(
        nombre.split()
    )

    en_descripcion = palabras.intersection(
        normalizar(descripcion)[:550].split()
    )

    minimo = (
        2 if len(palabras) >= 2 else 1
    )

    if (
        len(en_titulo) < minimo
        and not (
            en_titulo
            and len(
                en_titulo | en_descripcion
            ) >= minimo
        )
    ):

        return 0

    return (
        len(en_titulo) * 3
        + len(en_descripcion)
    )


# ==========================================
# BUSCAR EN WIKIMEDIA COMMONS
# ==========================================

def buscar_commons(consulta):

    parametros = {

        "action": "query",

        "generator": "search",

        "gsrsearch": (
            "filetype:bitmap "
            + consulta
        ),

        "gsrnamespace": "6",

        "gsrlimit": str(
            MAX_RESULTADOS
        ),

        "prop": "imageinfo",

        "iiprop": "url|mime|extmetadata",

        "iiurlwidth": "1600",

        "iiextmetadatafilter": (
            "LicenseShortName|"
            "LicenseUrl|"
            "Artist|"
            "ImageDescription"
        ),

        "format": "json",

        "formatversion": "2",
    }

    url = (
        "https://commons.wikimedia.org/"
        "w/api.php?"
        + urllib.parse.urlencode(parametros)
    )

    datos = json.loads(
        solicitar(
            url,
            2_000_000
        ).decode("utf-8")
    )

    candidatos = []

    for pagina in datos.get(
        "query",
        {}
    ).get(
        "pages",
        []
    ):

        infos = pagina.get(
            "imageinfo",
            []
        )

        if not infos:
            continue

        info = infos[0]

        if info.get("mime") not in (
            "image/jpeg",
            "image/png",
            "image/webp",
        ):

            continue

        meta = info.get(
            "extmetadata",
            {}
        )

        lic = licencia(meta)

        titulo = pagina.get(
            "title",
            ""
        )

        descripcion = metadata(
            meta,
            "ImageDescription"
        )

        score = puntuacion(
            titulo,
            descripcion,
            consulta
        )

        if not lic or score == 0:
            continue

        autor = metadata(
            meta,
            "Artist"
        )

        fuente = str(
            info.get("descriptionurl") or ""
        )

        url_imagen = str(
            info.get("thumburl")
            or info.get("url")
            or ""
        )

        if (
            not fuente.startswith(
                "https://commons.wikimedia.org/wiki/File:"
            )
            or urllib.parse.urlsplit(
                url_imagen
            ).hostname != "upload.wikimedia.org"
            or (
                lic[0].startswith("CC BY")
                and not autor
            )
            or any(
                "<" in x or ">" in x
                for x in (autor, titulo)
            )
            or len(autor) > 175
            or len(titulo) > 160
            or len(fuente) > 360
        ):

            continue

        candidatos.append({

            "titulo": titulo,

            "autor": (
                autor or "No indicado (CC0)"
            ),

            "licencia": lic[0],

            "licencia_url": lic[1],

            "fuente": fuente,

            "url_descarga": url_imagen,

            "busqueda": consulta,

            "relevancia": score,
        })

    return sorted(
        candidatos,
        key=lambda x: -x["relevancia"]
    )


# ==========================================
# CALCULAR ESPACIO PARA CREDITOS
# ==========================================

def bytes_descripcion(
    tema,
    timeline,
    fotos
):

    _, _, resumen = titulos_y_textos(
        tema
    )

    simulado = {

        "fotografias": fotos,

        "escenas": [

            {
                "origen": "commons",

                "archivo": (
                    "imagenes/"
                    + f["archivo"]
                ),
            }

            for f in fotos
        ],
    }

    creditos = creditos_fotos(
        simulado
    )

    descripcion = crear_descripcion(
        tema,
        resumen,
        capitulos_youtube(timeline),
        creditos
    )

    return len(
        descripcion.encode("utf-8")
    )


# ==========================================
# ADAPTAR IMAGEN A FORMATO HORIZONTAL
# ==========================================

def horizontal(datos):

    with Image.open(
        io.BytesIO(datos)
    ) as original:

        im = ImageOps.exif_transpose(
            original
        ).convert("RGB")

    if (
        im.width < 600
        or im.height < 380
    ):

        raise ValueError(
            "Resolucion insuficiente"
        )

    fondo = ImageOps.fit(
        im,
        (ANCHO, ALTO),
        method=Image.Resampling.LANCZOS
    )

    fondo = Image.blend(
        fondo.filter(
            ImageFilter.GaussianBlur(22)
        ),
        Image.new(
            "RGB",
            (ANCHO, ALTO),
            "#081426"
        ),
        0.32
    )

    im.thumbnail(
        (
            ANCHO - 50,
            ALTO - 45
        ),
        Image.Resampling.LANCZOS
    )

    fondo.paste(
        im,
        (
            (ANCHO - im.width) // 2,
            (ALTO - im.height) // 2
        )
    )

    return fondo


# ==========================================
# DESCARGAR FOTOGRAFIAS POR CAPITULO
# ==========================================

def descargar_fotos(
    tema,
    timeline,
    carpeta,
    consultas
):

    fotos = []

    titulos_vistos = set()

    descartadas = 0
    cache_consultas = CacheConsultas()

    # Solamente capitulos del 1 al 7.
    # No reutilizar fotografias de otros
    # capitulos por defecto.

    for seccion, consulta in enumerate(
        consultas,
        start=1
    ):

        if len(fotos) >= MAX_FOTOS:
            break

        if not consulta:
            continue

        try:

            candidatos = cache_consultas.obtener(
                ("commons_largo", consulta),
                buscar_commons,
                consulta
            )

            # Comparamos también con el título del capítulo.
            capitulos = tema.get("capitulos", [])
            narracion = (
                str(capitulos[seccion - 1])
                if isinstance(capitulos, list)
                and len(capitulos) >= seccion
                else str(tema.get("tema", ""))
            )
            candidatos = ordenar_candidatos(
                ({**c, "origen": "commons_foto"} for c in candidatos),
                narracion,
                consulta
            )

        except (
            OSError,
            ValueError,
            KeyError,
            TimeoutError,
            json.JSONDecodeError
        ) as e:

            print(
                f"Wikimedia no disponible "
                f"en capitulo {seccion}: {e}",
                flush=True
            )

            continue

        # ==================================
        # ELEGIR FOTOGRAFIA
        # ==================================

        for candidato in candidatos:

            if (
                candidato["titulo"]
                in titulos_vistos
            ):

                continue

            foto = {

                **candidato,

                "archivo": (
                    f"commons_{len(fotos):02d}.jpg"
                ),

                "seccion": seccion,
            }

            try:

                # ==========================
                # COMPROBAR CREDITOS
                # ==========================

                if bytes_descripcion(
                    tema,
                    timeline,
                    fotos + [foto]
                ) > LIMITE_DESCRIPCION_PREVISTA:

                    descartadas += 1
                    continue

                # ==========================
                # DESCARGAR IMAGEN
                # ==========================

                imagen = horizontal(
                    solicitar(
                        foto["url_descarga"],
                        MAX_BYTES_IMAGEN
                    )
                )

                imagen.save(
                    carpeta / foto["archivo"],
                    "JPEG",
                    quality=87,
                    optimize=True
                )

            except (
                OSError,
                ValueError,
                TimeoutError,
                Image.DecompressionBombError
            ) as e:

                print(
                    f"Candidato descartado: {e}",
                    flush=True
                )

                continue

            # ==================================
            # FOTO ACEPTADA
            # ==================================

            fotos.append(foto)

            titulos_vistos.add(
                foto["titulo"]
            )

            print(
                f"Capitulo {seccion}: "
                f"foto aceptada: {foto['titulo']}",
                flush=True
            )

            break

        # Un único descanso por capítulo; las consultas repetidas
        # se responden con memoria durante el mismo documental.
        time.sleep(0.3)

    return fotos, descartadas


# ==========================================
# FUENTES PARA ILUSTRACIONES
# ==========================================

def fuente(tamano):

    rutas = (

        "/usr/share/fonts/truetype/"
        "dejavu/DejaVuSans-Bold.ttf",

        "/usr/share/fonts/truetype/"
        "liberation2/LiberationSans-Bold.ttf",
    )

    for ruta in rutas:

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# ==========================================
# DIVIDIR TEXTO EN LINEAS
# ==========================================

def envolver(
    draw,
    texto,
    tipografia,
    ancho=590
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
                font=tipografia
            )[2] > ancho
        ):

            lineas.append(actual)

            actual = palabra

        else:

            actual = nuevo

    return lineas + (
        [actual] if actual else []
    )


# ==========================================
# GENERAR ILUSTRACION CONCEPTUAL
# ==========================================

def ilustracion(
    tema,
    titulo,
    variante,
    destino
):

    semilla = int(
        hashlib.sha256(
            f"{tema}|{titulo}|{variante}".encode()
        ).hexdigest()[:12],
        16
    )

    rng = random.Random(
        semilla
    )

    bases = [
        (8, 24, 52),
        (9, 45, 61),
        (30, 16, 64),
        (9, 45, 47),
    ]

    acentos = [
        (53, 184, 243),
        (79, 224, 183),
        (241, 177, 102),
        (173, 131, 252),
    ]

    base = bases[
        variante % 4
    ]

    acento = acentos[
        variante % 4
    ]

    img = Image.new(
        "RGB",
        (ANCHO, ALTO),
        base
    )

    d = ImageDraw.Draw(img)

    # ======================================
    # FONDO
    # ======================================

    for y in range(
        0,
        ALTO,
        4
    ):

        color = tuple(
            min(
                255,
                c + int(
                    y / ALTO * 20
                )
            )
            for c in base
        )

        d.rectangle(
            (
                0, y,
                ANCHO, y + 3
            ),
            fill=color
        )

    # ======================================
    # FORMAS CONCEPTUALES
    # ======================================

    cx, cy = 930, 330

    for r in (
        105,
        170,
        235
    ):

        d.ellipse(
            (
                cx-r,
                cy-r,
                cx+r,
                cy+r
            ),
            outline=acento,
            width=3
        )

    for _ in range(55):

        x = rng.randrange(ANCHO)
        y = rng.randrange(ALTO)

        d.ellipse(
            (
                x-2,
                y-2,
                x+2,
                y+2
            ),
            fill=acento
        )

    # ======================================
    # TARJETA
    # ======================================

    d.rounded_rectangle(
        (
            65, 160,
            760, 558
        ),
        radius=25,
        fill=(5, 12, 28),
        outline=acento,
        width=3
    )

    d.text(
        (100, 195),
        "DATO NEBULAR  |  CIENCIA",
        font=fuente(22),
        fill=acento
    )

    # ======================================
    # AJUSTAR TITULO
    # ======================================

    for tam in range(
        46,
        21,
        -2
    ):

        letra = fuente(tam)

        lineas = envolver(
            d,
            titulo.upper(),
            letra
        )

        if len(lineas) <= 4:
            break

    else:

        tam = 26

        letra = fuente(26)

        lineas = [
            "DIVULGACION CIENTIFICA"
        ]

    for i, linea in enumerate(
        lineas
    ):

        d.text(
            (
                100,
                260 + i * (tam + 12)
            ),
            linea,
            font=letra,
            fill="white"
        )

    d.text(
        (75, 667),
        (
            "ILUSTRACION CONCEPTUAL, "
            "NO FOTOGRAFIA REAL"
        ),
        font=fuente(16),
        fill=(205, 218, 232)
    )

    from visuales_navidad_2026 import decorar
    img = decorar(img, tema)
    img.save(
        destino,
        "JPEG",
        quality=88,
        optimize=True
    )


# ==========================================
# RELACIONAR ESCENA CON NARRACION
# ==========================================

def referencia_narracion(
    seccion,
    inicio,
    fin
):

    # Estimacion basada en palabras.
    # No es alineacion exacta del audio.

    palabras = seccion["texto"].split()

    if not palabras:
        return ""

    base = float(
        seccion["inicio_segundos"]
    )

    tope = float(
        seccion["fin_seccion_segundos"]
    )

    progreso = max(
        0.0,
        min(
            1.0,
            (
                (inicio + fin) / 2
                - base
            ) / max(
                0.1,
                tope - base
            )
        )
    )

    pos = min(
        len(palabras) - 1,
        int(
            progreso * len(palabras)
        )
    )

    return " ".join(
        palabras[
            max(0, pos-7):
            min(len(palabras), pos+8)
        ]
    )


# ==========================================
# PLANIFICAR ESCENAS POR CAPITULO
# ==========================================

def planificar(
    tema,
    secciones,
    duracion,
    carpeta,
    fotos,
    consultas
):

    fotos_por_seccion = {
        f["seccion"]: f
        for f in fotos
    }

    movimientos = (
        "zoom_entrada",
        "paneo_derecha",
        "zoom_salida",
        "paneo_izquierda",
    )

    escenas = []

    # ======================================
    # RECORRER LAS NUEVE SECCIONES
    # ======================================

    for i, seccion in enumerate(
        secciones
    ):

        inicio = float(
            seccion["inicio_segundos"]
        )

        fin = float(
            seccion["fin_seccion_segundos"]
        )

        # ==================================
        # RESERVAR PANTALLA FINAL
        # ==================================

        if i == 8:

            fin = (
                duracion
                - SEGUNDOS_PANTALLA_FINAL
            )

        if fin <= inicio:

            raise ValueError(
                "La conclusion no deja "
                "espacio para pantalla final"
            )

        opciones = []

        # ==================================
        # GENERAR ILUSTRACIONES
        # ==================================

        for variante in range(4):

            nombre = (
                f"concepto_{i:02d}_"
                f"{variante}.jpg"
            )

            ilustracion(
                tema["tema"],
                seccion["titulo"],
                variante,
                carpeta / nombre
            )

            opciones.append(
                (
                    nombre,
                    "generado"
                )
            )

        # ==================================
        # FOTOGRAFIA DEL CAPITULO
        # ==================================

        if i in fotos_por_seccion:

            opciones.insert(
                1,
                (
                    fotos_por_seccion[i]["archivo"],
                    "commons"
                )
            )

        # ==================================
        # PLANIFICAR ESCENAS
        # ==================================

        actual = inicio
        numero = 0

        while actual < fin - 0.0001:

            siguiente = min(
                fin,
                actual + SEGUNDOS_ESCENA
            )

            nombre, origen = opciones[
                (numero + i) % len(opciones)
            ]

            escenas.append({

                "seccion": i,

                "titulo_seccion": (
                    seccion["titulo"]
                ),

                "inicio": round(
                    actual,
                    3
                ),

                "fin": round(
                    siguiente,
                    3
                ),

                "archivo": (
                    "imagenes/"
                    + nombre
                ),

                "origen": origen,

                "movimiento": movimientos[
                    (numero + i)
                    % len(movimientos)
                ],

                "tipo": "contenido",

                "consulta_capitulo": (
                    consultas[i-1]
                    if 1 <= i <= 7
                    else ""
                ),

                "referencia_narracion_aproximada": (
                    referencia_narracion(
                        seccion,
                        actual,
                        siguiente
                    )
                ),
            })

            actual = siguiente
            numero += 1

    # ======================================
    # PANTALLA FINAL
    # ======================================

    ilustracion(
        tema["tema"],
        "Sigue descubriendo el universo",
        3,
        carpeta / "pantalla_final.jpg"
    )

    escenas.append({

        "seccion": 8,

        "titulo_seccion": "Pantalla final",

        "tipo": "pantalla_final",

        "inicio": round(
            duracion
            - SEGUNDOS_PANTALLA_FINAL,
            3
        ),

        "fin": round(
            duracion,
            3
        ),

        "archivo": (
            "imagenes/pantalla_final.jpg"
        ),

        "origen": "generado",

        "movimiento": "fijo",
    })

    # ======================================
    # VERIFICAR CONTINUIDAD
    # ======================================

    anterior = 0.0

    for i, e in enumerate(
        escenas
    ):

        if (
            abs(
                e["inicio"] - anterior
            ) > 0.15
            or e["fin"] <= e["inicio"]
        ):

            raise RuntimeError(
                f"Escena {i}: discontinuidad visual"
            )

        anterior = e["fin"]

    if abs(
        anterior - duracion
    ) > 0.15:

        raise RuntimeError(
            "No se cubre el audio completo"
        )

    return escenas


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    # ======================================
    # CARGAR DOCUMENTAL
    # ======================================

    (
        tema,
        timeline,
        secciones,
        duracion
    ) = cargar()

    consultas = consultas_capitulo(
        tema
    )

    # ======================================
    # COMPROBAR DESCRIPCION BASE
    # ======================================

    if bytes_descripcion(
        tema,
        timeline,
        []
    ) > LIMITE_DESCRIPCION_PREVISTA:

        raise RuntimeError(
            "Descripcion base demasiado larga"
        )

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # GENERAR EN CARPETA TEMPORAL
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="visuales_",
        dir=TRABAJO
    ) as temporal:

        carpeta = Path(
            temporal
        )

        fotos, descartadas = descargar_fotos(
            tema,
            timeline,
            carpeta,
            consultas
        )

        escenas = planificar(
            tema,
            secciones,
            duracion,
            carpeta,
            fotos,
            consultas
        )

        # ==================================
        # EXCLUIR IMAGENES NO UTILIZADAS
        # ==================================

        usados = {

            Path(
                e["archivo"]
            ).name

            for e in escenas

            if e["origen"] == "commons"
        }

        fotos = [
            f for f in fotos
            if f["archivo"] in usados
        ]

        for foto in carpeta.glob(
            "commons_*.jpg"
        ):

            if foto.name not in usados:
                foto.unlink()

        # ==================================
        # COMPROBAR CREDITOS
        # ==================================

        creditos = creditos_fotos({

            "fotografias": fotos,

            "escenas": escenas,
        })

        _, _, resumen = titulos_y_textos(
            tema
        )

        descripcion = crear_descripcion(
            tema,
            resumen,
            capitulos_youtube(timeline),
            creditos
        )

        total_bytes = len(
            descripcion.encode("utf-8")
        )

        if (
            total_bytes
            > LIMITE_DESCRIPCION_PREVISTA
        ):

            raise RuntimeError(
                "Faltan bytes para "
                "creditos obligatorios"
            )

        # ==================================
        # ACTUALIZAR CARPETA DE IMAGENES
        # ==================================

        copia = IMAGENES.with_name(
            "imagenes_backup_temporal"
        )

        if copia.exists():

            shutil.rmtree(copia)

        if IMAGENES.exists():

            IMAGENES.rename(copia)

        try:

            shutil.copytree(
                carpeta,
                IMAGENES
            )

        except Exception:

            if IMAGENES.exists():
                shutil.rmtree(IMAGENES)

            if copia.exists():
                copia.rename(IMAGENES)

            raise

        if copia.exists():
            shutil.rmtree(copia)

    # ======================================
    # GUARDAR PLAN VISUAL
    # ======================================

    fotos_limpias = [

        {
            k: v
            for k, v in f.items()
            if k != "url_descarga"
        }

        for f in fotos
    ]

    guardar_json(
        PLAN,
        {

            "canal": "dato_nebular",

            "formato": "16:9",

            "resolucion": [
                ANCHO,
                ALTO
            ],

            "duracion_total_segundos": (
                duracion
            ),

            "escenas": escenas,

            "fotografias": fotos_limpias,

            "fotografias_limite": MAX_FOTOS,

            "consultas_por_capitulo": consultas,

            "descripcion_precalculada_bytes": (
                total_bytes
            ),

            "revision_manual_obligatoria": True,

            "nota": (
                "Busquedas por capitulo. "
                "Referencia narrativa aproximada "
                "por cantidad de palabras, "
                "no alineacion de voz."
            ),
        }
    )

    # ======================================
    # GUARDAR CREDITOS
    # ======================================

    CREDITOS.write_text(

        "CREDITOS DE IMAGENES (revisar)\n\n"

        + (
            "\n\n".join(creditos)

            if creditos

            else (
                "Sin fotos externas; "
                "ilustraciones propias."
            )
        )

        + "\n",

        encoding="utf-8"
    )

    # ======================================
    # GENERAR GUIA DE REVISION VISUAL
    # ======================================

    lineas = [

        "GUIA VISUAL PARA REVISION",

        (
            "Los fragmentos de voz son aproximados "
            "(no subtitulos sincronizados)."
        ),

        ""
    ]

    for i in range(1, 8):

        f = next(
            (
                x
                for x in fotos
                if x["seccion"] == i
            ),
            None
        )

        lineas.extend([

            f"CAPITULO {i}: "
            f"{secciones[i]['titulo']}",

            "Consulta: "
            + (
                consultas[i-1]
                or "sin consulta"
            ),

            (
                f"Fotografia: {f['titulo']}"

                if f

                else (
                    "Sin foto externa validada; "
                    "solo ilustraciones conceptuales."
                )
            ),

            ""
        ])

    REVISION.write_text(
        "\n".join(lineas) + "\n",
        encoding="utf-8"
    )

    # ======================================
    # ACTUALIZAR CONTROL DE CALIDAD
    # ======================================

    control = (

        json.loads(
            CONTROL.read_text(
                encoding="utf-8"
            )
        )

        if CONTROL.is_file()

        else {}
    )

    if not isinstance(
        control,
        dict
    ):

        raise ValueError(
            "control_calidad.json debe "
            "ser un objeto JSON"
        )

    control.update({

        "imagenes_preparadas": True,

        "escenas_visuales": len(
            escenas
        ),

        "fotografias_externas": len(
            fotos
        ),

        "fotografias_descartadas_por_creditos": (
            descartadas
        ),

        "descripcion_prevista_bytes": (
            total_bytes
        ),

        "revision_licencias_pendiente": True,

        "revision_tematico_visual_pendiente": True,

        "estado": (
            "imagenes_preparadas_"
            "pendiente_montaje_y_revision"
        ),

        "imagenes_creadas_utc": (
            datetime.now(
                timezone.utc
            ).isoformat()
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
        f"Plan visual: "
        f"{len(escenas)} escenas; "
        f"fotos validadas: {len(fotos)}; "
        f"bytes: {total_bytes}",
        flush=True
    )

    print(
        "No se genera ni se publica "
        "ningun video.",
        flush=True
    )


if __name__ == "__main__":
    main()
