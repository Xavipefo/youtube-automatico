"""Visuales de Dato Nebular: documentales largos, sin publicar.

Genera imagenes/, plan_visual.json y creditos_imagenes.txt.
Lee tema.json y audio/timeline.json. No modifica los Shorts.
Usa exclusivamente bibliotecas gratuitas y Wikimedia Commons.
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
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

# Compartir las reglas de descripcion y creditos
# con el modulo de presentacion del documental.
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
CONTROL = TRABAJO / "control_calidad.json"

# ==========================================
# CONFIGURACION
# ==========================================

ANCHO = 1280
ALTO = 720

SEGUNDOS_ESCENA = 7.0
SEGUNDOS_PANTALLA_FINAL = 20.0

MAX_FOTOS_TOTALES = 6
MAX_FOTOS_POR_BUSQUEDA = 2
MAX_RESULTADOS = 15

MAX_BYTES_IMAGEN = 9_000_000

# La descripcion admite 5000 bytes.
# Reservamos 300 bytes de margen.
MAX_BYTES_DESCRIPCION_PLANIFICADA = 4700

PAUSA_BUSQUEDAS = 0.35

USER_AGENT = os.environ.get(
    "COMMONS_USER_AGENT",
    (
        "DatoNebularDocumentales/1.0 "
        "(revision editorial manual; "
        "https://github.com/Xavipefo/youtube-automatico)"
    ),
)


# ==========================================
# LIMPIAR HTML DE WIKIMEDIA
# ==========================================

class LimpiarHTML(HTMLParser):

    def __init__(self):
        super().__init__()
        self.piezas = []

    def handle_data(self, texto):
        self.piezas.append(texto)


def solo_texto(valor):

    limpiador = LimpiarHTML()

    limpiador.feed(
        str(valor or "")
    )

    return re.sub(
        r"\s+",
        " ",
        html.unescape(
            " ".join(limpiador.piezas)
        )
    ).strip()


def meta_texto(metadatos, campo):

    return solo_texto(
        metadatos.get(
            campo, {}
        ).get(
            "value", ""
        )
    )


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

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


# ==========================================
# GUARDAR JSON
# ==========================================

def guardar_json(ruta, contenido):

    temporal = ruta.with_suffix(
        ruta.suffix + ".tmp"
    )

    temporal.write_text(
        json.dumps(
            contenido,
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
# LEER DATOS DEL DOCUMENTAL
# ==========================================

def cargar_datos():

    if (
        not TEMA.is_file()
        or not TIMELINE.is_file()
    ):

        raise FileNotFoundError(
            "Primero genera tema.json "
            "y audio/timeline.json"
        )

    tema = json.loads(
        TEMA.read_text(
            encoding="utf-8"
        )
    )

    timeline = json.loads(
        TIMELINE.read_text(
            encoding="utf-8"
        )
    )

    if (
        not isinstance(tema, dict)
        or not tema.get("tema")
        or not tema.get("id")
    ):

        raise ValueError(
            "tema.json incompleto"
        )

    secciones = timeline.get(
        "secciones", []
    )

    duracion = float(
        timeline.get(
            "duracion_total_segundos",
            0
        )
    )

    if (
        not isinstance(secciones, list)
        or len(secciones) != 9
    ):

        raise ValueError(
            "La timeline debe contener "
            "nueve secciones"
        )

    if (
        not math.isfinite(duracion)
        or not 600 <= duracion <= 900
    ):

        raise ValueError(
            "La narracion debe durar "
            "entre 10 y 15 minutos"
        )

    if (
        not isinstance(
            tema.get("busquedas_visuales"),
            list
        )
        or not tema["busquedas_visuales"]
    ):

        raise ValueError(
            "El tema no incluye "
            "busquedas visuales"
        )

    # ======================================
    # VALIDAR TIEMPOS
    # ======================================

    ultimo = 0.0

    for indice, seccion in enumerate(
        secciones
    ):

        inicio = float(
            seccion.get(
                "inicio_segundos",
                -1
            )
        )

        fin = float(
            seccion.get(
                "fin_seccion_segundos",
                -1
            )
        )

        if (
            not seccion.get("titulo")
            or not math.isfinite(
                inicio + fin
            )
        ):

            raise ValueError(
                f"Seccion {indice}: "
                "titulo o tiempos invalidos"
            )

        if (
            abs(inicio - ultimo) > 0.15
            or fin <= inicio
        ):

            raise ValueError(
                f"Seccion {indice}: "
                "tiempos discontinuos"
            )

        ultimo = fin

    if abs(
        ultimo - duracion
    ) > 0.15:

        raise ValueError(
            "La timeline no cubre "
            "la narracion"
        )

    if (
        duracion
        - float(
            secciones[-1][
                "inicio_segundos"
            ]
        )
        < SEGUNDOS_PANTALLA_FINAL
    ):

        raise ValueError(
            "La conclusion debe durar "
            "al menos 20 segundos"
        )

    return (
        tema,
        timeline,
        secciones,
        duracion
    )


# ==========================================
# CONSULTAS SEGURAS A WIKIMEDIA
# ==========================================

def obtener_url(
    url,
    maximo=2_000_000
):

    permitidos = {
        "commons.wikimedia.org",
        "upload.wikimedia.org"
    }

    if (
        urllib.parse.urlsplit(
            url
        ).hostname not in permitidos
    ):

        raise ValueError(
            "Dominio no autorizado"
        )

    solicitud = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": (
                "application/json,image/*"
            )
        }
    )

    with urllib.request.urlopen(
        solicitud,
        timeout=25
    ) as respuesta:

        destino = urllib.parse.urlsplit(
            respuesta.geturl()
        ).hostname

        if destino not in permitidos:

            raise ValueError(
                "Redireccion a dominio "
                "no autorizado"
            )

        datos = respuesta.read(
            maximo + 1
        )

    if len(datos) > maximo:

        raise ValueError(
            "Archivo demasiado grande"
        )

    return datos


# ==========================================
# LICENCIAS ACEPTADAS
# ==========================================

def licencia_aceptada(meta):

    nombre = meta_texto(
        meta,
        "LicenseShortName"
    ).upper().replace(
        "-",
        " "
    )

    nombre = re.sub(
        r"\s+",
        " ",
        nombre
    ).strip()

    url = meta_texto(
        meta,
        "LicenseUrl"
    ).rstrip("/") + "/"

    # ======================================
    # CC0
    # ======================================

    if nombre in (
        "CC0",
        "CC0 1.0"
    ):

        if url == (
            "https://creativecommons.org/"
            "publicdomain/zero/1.0/"
        ):

            return (
                "CC0 1.0",
                url
            )

    # ======================================
    # CC BY 3.0 Y CC BY 4.0
    # ======================================

    for version in (
        "3.0",
        "4.0"
    ):

        if (
            nombre == f"CC BY {version}"
            and url == (
                "https://creativecommons.org/"
                f"licenses/by/{version}/"
            )
        ):

            return (
                f"CC BY {version}",
                url
            )

    return None


# ==========================================
# PALABRAS Y CONTENIDO NO DESEADO
# ==========================================

VACIAS = {
    "the",
    "and",
    "from",
    "with",
    "this",
    "that",
    "image",
    "photo",
    "nasa",
    "noaa",
    "usgs",
    "space",
    "artist",
    "concept",
    "illustration",
    "view",
    "for",
    "model",
    "showing",
    "diagram",
    "science",
    "of",
    "in",
    "a",
    "an",
}

EXCLUIR = (
    "logo",
    "flag",
    "poster",
    "meme",
    "trademark",
    "screenshot",
    "watermark",
    "advertisement",
)


# ==========================================
# COMPROBAR RELEVANCIA
# ==========================================

def coincide_tema(
    titulo,
    descripcion,
    consulta
):

    titulo_n = normalizar(
        titulo.replace(
            "File:", ""
        ).replace(
            "_", " "
        )
    )

    descripcion_n = normalizar(
        descripcion
    )[:650]

    if any(
        x in titulo_n
        for x in EXCLUIR
    ):

        return False

    claves = {
        p
        for p in normalizar(
            consulta
        ).split()

        if (
            len(p) >= 3
            and p not in VACIAS
        )
    }

    if not claves:
        return False

    en_titulo = claves.intersection(
        titulo_n.split()
    )

    en_descripcion = claves.intersection(
        descripcion_n.split()
    )

    minimo = min(
        2,
        len(claves)
    )

    return (
        len(en_titulo) >= minimo
        or (
            bool(en_titulo)
            and len(
                en_titulo | en_descripcion
            ) >= minimo
        )
    )


# ==========================================
# BUSCAR FOTOGRAFIAS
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

        "iiprop": (
            "url|mime|extmetadata"
        ),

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
        + urllib.parse.urlencode(
            parametros
        )
    )

    respuesta = json.loads(
        obtener_url(
            url,
            2_000_000
        ).decode("utf-8")
    )

    opciones = []

    for pagina in respuesta.get(
        "query", {}
    ).get(
        "pages", []
    ):

        infos = pagina.get(
            "imageinfo", []
        )

        if not infos:
            continue

        info = infos[0]

        if info.get("mime") not in (
            "image/jpeg",
            "image/png",
            "image/webp"
        ):

            continue

        metadatos = info.get(
            "extmetadata", {}
        )

        licencia = licencia_aceptada(
            metadatos
        )

        titulo = pagina.get(
            "title", ""
        )

        descripcion = meta_texto(
            metadatos,
            "ImageDescription"
        )

        if (
            not licencia
            or not coincide_tema(
                titulo,
                descripcion,
                consulta
            )
        ):

            continue

        fuente = str(
            info.get(
                "descriptionurl"
            ) or ""
        ).strip()

        url_imagen = (
            info.get("thumburl")
            or info.get("url")
        )

        autor = meta_texto(
            metadatos,
            "Artist"
        )

        if not fuente.startswith(
            "https://commons.wikimedia.org/wiki/File:"
        ):

            continue

        if (
            not url_imagen
            or urllib.parse.urlsplit(
                url_imagen
            ).hostname
            != "upload.wikimedia.org"
        ):

            continue

        if (
            licencia[0].startswith("CC BY")
            and not autor
        ):

            continue

        # ==================================
        # EVITAR METADATOS INMANEJABLES
        # ==================================

        excesivo = any(
            len(valor) > maximo

            for valor, maximo in (
                (titulo, 160),
                (autor, 175),
                (fuente, 360)
            )
        )

        if excesivo:
            continue

        if (
            "<" in autor
            or ">" in autor
            or "<" in titulo
            or ">" in titulo
        ):

            continue

        opciones.append({

            "titulo": titulo,

            "autor": (
                autor
                or "No indicado (CC0)"
            ),

            "licencia": licencia[0],

            "licencia_url": licencia[1],

            "fuente": fuente,

            "url_descarga": url_imagen,

            "busqueda": consulta,

        })

    return opciones


# ==========================================
# CALCULAR DESCRIPCION ANTES DE DESCARGAR
# ==========================================

def descripcion_proyectada(
    tema,
    timeline,
    fotos
):

    (
        _,
        _,
        resumen
    ) = titulos_y_textos(
        tema
    )

    capitulos = capitulos_youtube(
        timeline
    )

    visual_simulado = {

        "fotografias": fotos,

        "escenas": [

            {
                "origen": "commons",

                "archivo": (
                    "imagenes/"
                    + f["archivo"]
                )
            }

            for f in fotos

        ],
    }

    creditos = creditos_fotos(
        visual_simulado
    )

    descripcion = crear_descripcion(
        tema,
        resumen,
        capitulos,
        creditos
    )

    return len(
        descripcion.encode(
            "utf-8"
        )
    )


# ==========================================
# ADAPTAR FOTOGRAFIAS A 16:9
# ==========================================

def horizontal(imagen):

    imagen = ImageOps.exif_transpose(
        imagen
    ).convert(
        "RGB"
    )

    if (
        imagen.width < 600
        or imagen.height < 380
    ):

        raise ValueError(
            "Imagen con resolucion insuficiente"
        )

    # ======================================
    # FONDO DIFUMINADO
    # ======================================

    fondo = ImageOps.fit(
        imagen,
        (ANCHO, ALTO),
        method=Image.Resampling.LANCZOS
    )

    fondo = fondo.filter(
        ImageFilter.GaussianBlur(24)
    )

    fondo = Image.blend(
        fondo,
        Image.new(
            "RGB",
            (ANCHO, ALTO),
            "#081426"
        ),
        0.35
    )

    # ======================================
    # CONSERVAR IMAGEN ORIGINAL
    # ======================================

    imagen.thumbnail(
        (
            ANCHO - 60,
            ALTO - 50
        ),
        Image.Resampling.LANCZOS
    )

    fondo.paste(
        imagen,
        (
            (
                ANCHO - imagen.width
            ) // 2,

            (
                ALTO - imagen.height
            ) // 2
        )
    )

    return fondo


# ==========================================
# SELECCIONAR Y DESCARGAR FOTOGRAFIAS
# ==========================================

def descargar_fotos(
    tema,
    timeline,
    carpeta
):

    consultas = [

        x.strip()

        for x in tema[
            "busquedas_visuales"
        ]

        if (
            isinstance(x, str)
            and x.strip()
        )

    ]

    consultas = list(
        dict.fromkeys(
            consultas
        )
    )[:8]

    # ======================================
    # BUSCAR PRIMERO SIN DESCARGAR
    # ======================================

    grupos = []

    for consulta in consultas:

        try:

            candidatos = buscar_commons(
                consulta
            )

        except (
            ValueError,
            KeyError,
            urllib.error.URLError,
            TimeoutError,
            OSError,
            json.JSONDecodeError
        ) as error:

            print(
                f"Busqueda omitida: "
                f"{consulta} ({error})",
                flush=True
            )

            candidatos = []

        grupos.append(
            candidatos
        )

        time.sleep(
            PAUSA_BUSQUEDAS
        )

    # ======================================
    # SELECCION POR RONDAS
    # ======================================

    fotos = []

    titulos_usados = set()

    urls_usadas = set()

    bloqueados_por_creditos = 0

    # Primera ronda: una por busqueda.
    # Segunda ronda: ampliar variedad.

    for ronda in range(
        MAX_FOTOS_POR_BUSQUEDA
    ):

        for indice, grupo in enumerate(
            grupos
        ):

            if len(fotos) >= MAX_FOTOS_TOTALES:
                break

            elegidos_grupo = sum(
                1
                for f in fotos
                if f["indice_busqueda"] == indice
            )

            if (
                elegidos_grupo
                >= MAX_FOTOS_POR_BUSQUEDA
            ):

                continue

            for candidato in grupo:

                if (
                    candidato["titulo"]
                    in titulos_usados
                    or candidato["url_descarga"]
                    in urls_usadas
                ):

                    continue

                nombre = (
                    f"commons_{len(fotos):02d}.jpg"
                )

                propuesta = {

                    **candidato,

                    "archivo": nombre,

                    "indice_busqueda": indice,
                }

                # ==========================
                # COMPROBAR CREDITOS
                # ==========================

                try:

                    bytes_previstos = (
                        descripcion_proyectada(
                            tema,
                            timeline,
                            fotos + [propuesta]
                        )
                    )

                except ValueError:

                    bloqueados_por_creditos += 1

                    continue

                if (
                    bytes_previstos
                    >
                    MAX_BYTES_DESCRIPCION_PLANIFICADA
                ):

                    bloqueados_por_creditos += 1

                    continue

                # ==========================
                # DESCARGAR SOLO SI CABE
                # ==========================

                try:

                    datos = obtener_url(
                        candidato[
                            "url_descarga"
                        ],
                        MAX_BYTES_IMAGEN
                    )

                    with Image.open(
                        io.BytesIO(datos)
                    ) as origen:

                        imagen = horizontal(
                            origen
                        )

                    imagen.save(
                        carpeta / nombre,
                        "JPEG",
                        quality=87,
                        optimize=True
                    )

                except (
                    ValueError,
                    OSError,
                    urllib.error.URLError,
                    TimeoutError,
                    Image.DecompressionBombError
                ) as error:

                    print(
                        "Fotografia descartada:",
                        error,
                        flush=True
                    )

                    continue

                # ==========================
                # REGISTRAR FOTOGRAFIA
                # ==========================

                fotos.append(
                    propuesta
                )

                titulos_usados.add(
                    candidato["titulo"]
                )

                urls_usadas.add(
                    candidato["url_descarga"]
                )

                print(
                    f"Fotografia {len(fotos)}/"
                    f"{MAX_FOTOS_TOTALES}: "
                    f"{candidato['titulo']}",
                    flush=True
                )

                break

        if len(fotos) >= MAX_FOTOS_TOTALES:
            break

    return (
        fotos,
        bloqueados_por_creditos
    )


# ==========================================
# FUENTES DE TEXTO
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
# AJUSTAR TEXTO DE ILUSTRACIONES
# ==========================================

def lineas_tarjeta(
    dibujo,
    titulo,
    letra,
    ancho=595
):

    lineas = []

    actual = ""

    for palabra in titulo.split():

        prueba = (
            actual + " " + palabra
        ).strip()

        if (
            actual
            and dibujo.textbbox(
                (0, 0),
                prueba,
                font=letra
            )[2] > ancho
        ):

            lineas.append(
                actual
            )

            actual = palabra

        else:

            actual = prueba

    if actual:
        lineas.append(actual)

    return lineas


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
        (11, 27, 58),
        (12, 47, 67),
        (38, 16, 70),
        (10, 53, 55),
    ]

    base = bases[
        variante % len(bases)
    ]

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO),
        base
    )

    d = ImageDraw.Draw(
        imagen
    )

    # ======================================
    # DEGRADADO
    # ======================================

    for y in range(
        0,
        ALTO,
        3
    ):

        factor = y / ALTO

        color = tuple(
            min(
                255,
                int(c + factor * 25)
            )

            for c in base
        )

        d.rectangle(
            (
                0,
                y,
                ANCHO,
                y + 2
            ),
            fill=color
        )

    # ======================================
    # FIGURAS CONCEPTUALES
    # ======================================

    centro = (
        940 + rng.randint(-90, 90),
        325 + rng.randint(-70, 70)
    )

    acento = [
        (65, 190, 244),
        (74, 234, 189),
        (245, 169, 106),
        (188, 135, 252),
    ][variante % 4]

    for radio in (
        115,
        180,
        245
    ):

        d.ellipse(
            (
                centro[0] - radio,
                centro[1] - radio,
                centro[0] + radio,
                centro[1] + radio
            ),
            outline=acento,
            width=3
        )

    # ======================================
    # PARTICULAS DECORATIVAS
    # ======================================

    for _ in range(80):

        x = rng.randrange(
            ANCHO
        )

        y = rng.randrange(
            ALTO
        )

        r = rng.choice(
            (1, 1, 2, 3)
        )

        d.ellipse(
            (
                x-r,
                y-r,
                x+r,
                y+r
            ),
            fill=acento
        )

    # ======================================
    # TARJETA DE CAPITULO
    # ======================================

    d.rounded_rectangle(
        (
            70,
            155,
            750,
            555
        ),
        radius=26,
        fill=(5, 13, 30),
        outline=acento,
        width=3
    )

    d.text(
        (105, 184),
        "DATO NEBULAR | DOCUMENTAL",
        font=fuente(24),
        fill=acento
    )

    for tamano in range(
        46,
        23,
        -2
    ):

        letra = fuente(
            tamano
        )

        lineas = lineas_tarjeta(
            d,
            titulo.upper(),
            letra
        )

        if len(lineas) <= 4:
            break

    else:

        lineas = [
            "DIVULGACION CIENTIFICA"
        ]

        tamano = 34

        letra = fuente(34)

    y = 265

    for linea in lineas:

        d.text(
            (105, y),
            linea,
            font=letra,
            fill="white"
        )

        y += tamano + 12

    d.text(
        (80, 663),
        "ILUSTRACION CONCEPTUAL",
        font=fuente(18),
        fill=(208, 225, 236)
    )

    imagen.save(
        destino,
        "JPEG",
        quality=88,
        optimize=True
    )


# ==========================================
# PLANIFICAR ESCENAS DEL DOCUMENTAL
# ==========================================

def planificar(
    tema,
    secciones,
    duracion,
    carpeta,
    fotos
):

    # Las fotografias se descargan una vez
    # y pueden reutilizarse entre escenas.
    # Los creditos no se duplican.

    fotos_por_grupo = {}

    for foto in fotos:

        fotos_por_grupo.setdefault(
            foto["indice_busqueda"],
            []
        ).append(
            foto
        )

    grupos = max(
        1,
        len([
            x
            for x in tema[
                "busquedas_visuales"
            ]

            if (
                isinstance(x, str)
                and x.strip()
            )
        ])
    )

    grupos = min(
        grupos,
        8
    )

    escenas = []

    movimientos = (
        "zoom_entrada",
        "zoom_salida",
        "paneo_derecha",
        "paneo_izquierda",
    )

    # ======================================
    # RECORRER LOS NUEVE BLOQUES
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
        # RESERVAR LOS ULTIMOS 20 SEGUNDOS
        # ==================================

        if i == 8:

            fin = (
                duracion
                - SEGUNDOS_PANTALLA_FINAL
            )

        disponibles = []

        # ==================================
        # CREAR ILUSTRACIONES PROPIAS
        # ==================================

        for variante in range(3):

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

            disponibles.append({

                "archivo": nombre,

                "origen": "generado"
            })

        # ==================================
        # ASOCIAR BUSQUEDAS POR GRUPOS
        # ==================================

        grupo = min(
            grupos - 1,
            i * grupos // len(secciones)
        )

        asociadas = fotos_por_grupo.get(
            grupo,
            []
        )

        for foto in asociadas:

            disponibles.append({

                "archivo": foto["archivo"],

                "origen": "commons"
            })

        if not asociadas and fotos:

            print(
                f"Seccion {i+1}: "
                "solo arte conceptual; "
                "revisar visualmente",
                flush=True
            )

        # ==================================
        # CREAR ESCENAS
        # ==================================

        actual = inicio

        numero = 0

        while actual < fin - 0.01:

            siguiente = min(
                fin,
                actual + SEGUNDOS_ESCENA
            )

            elegido = disponibles[
                (numero + i)
                % len(disponibles)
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
                    + elegido["archivo"]
                ),

                "origen": elegido["origen"],

                "movimiento": movimientos[
                    (numero + i) % 4
                ],

                "tipo": "contenido",
            })

            actual = siguiente

            numero += 1

    # ======================================
    # PREPARAR PANTALLA FINAL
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
            "imagenes/"
            "pantalla_final.jpg"
        ),

        "origen": "generado",

        "movimiento": "fijo",
    })

    # ======================================
    # VERIFICAR CONTINUIDAD
    # ======================================

    ultimo = 0.0

    for indice, escena in enumerate(
        escenas
    ):

        if (
            abs(
                escena["inicio"] - ultimo
            ) > 0.15

            or escena["fin"]
            <= escena["inicio"]
        ):

            raise RuntimeError(
                "Plan visual discontinuo: "
                f"escena {indice}"
            )

        ultimo = escena["fin"]

    if abs(
        ultimo - duracion
    ) > 0.15:

        raise RuntimeError(
            "El plan visual no cubre "
            "toda la narracion"
        )

    return escenas


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    (
        tema,
        timeline,
        secciones,
        duracion
    ) = cargar_datos()

    # ======================================
    # COMPROBAR DESCRIPCION SIN FOTOS
    # ======================================

    base = descripcion_proyectada(
        tema,
        timeline,
        []
    )

    if (
        base
        > MAX_BYTES_DESCRIPCION_PLANIFICADA
    ):

        raise RuntimeError(
            "La descripcion sin fotos "
            "deja espacio insuficiente "
            "para creditos"
        )

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # PREPARAR IMAGENES TEMPORALES
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="visuales_",
        dir=TRABAJO
    ) as tmp:

        temporal = Path(
            tmp
        )

        (
            fotos,
            descartadas_creditos
        ) = descargar_fotos(
            tema,
            timeline,
            temporal
        )

        escenas = planificar(
            tema,
            secciones,
            duracion,
            temporal,
            fotos
        )

        # ==================================
        # ELIMINAR FOTOS NO UTILIZADAS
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

        for archivo in temporal.glob(
            "commons_*.jpg"
        ):

            if archivo.name not in usados:

                archivo.unlink()

        # ==================================
        # COMPROBAR CREDITOS DEFINITIVOS
        # ==================================

        simulacion = {

            "fotografias": fotos,

            "escenas": escenas,
        }

        creditos = creditos_fotos(
            simulacion
        )

        (
            _,
            _,
            resumen
        ) = titulos_y_textos(
            tema
        )

        descripcion = crear_descripcion(
            tema,
            resumen,
            capitulos_youtube(timeline),
            creditos
        )

        bytes_descripcion = len(
            descripcion.encode(
                "utf-8"
            )
        )

        if (
            bytes_descripcion
            > MAX_BYTES_DESCRIPCION_PLANIFICADA
        ):

            raise RuntimeError(
                "Presupuesto de "
                "atribuciones superado"
            )

        # ==================================
        # GUARDAR IMAGENES
        # ==================================

        destino_anterior = (
            IMAGENES.with_name(
                "imagenes_anteriores_tmp"
            )
        )

        if destino_anterior.exists():

            shutil.rmtree(
                destino_anterior
            )

        if IMAGENES.exists():

            IMAGENES.rename(
                destino_anterior
            )

        try:

            shutil.copytree(
                temporal,
                IMAGENES
            )

        except Exception:

            if IMAGENES.exists():

                shutil.rmtree(
                    IMAGENES
                )

            if destino_anterior.exists():

                destino_anterior.rename(
                    IMAGENES
                )

            raise

        if destino_anterior.exists():

            shutil.rmtree(
                destino_anterior
            )

    # ======================================
    # GUARDAR PLAN VISUAL
    # ======================================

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

            "fotografias": [

                {
                    k: v
                    for k, v in f.items()
                    if k != "url_descarga"
                }

                for f in fotos

            ],

            "fotografias_limite": (
                MAX_FOTOS_TOTALES
            ),

            "descripcion_precalculada_bytes": (
                bytes_descripcion
            ),

            "revision_manual_obligatoria": True,

            "nota": (
                "Fotos orientativas por grupos "
                "de busqueda. Verificar "
                "pertinencia, licencia y autores "
                "antes de publicar."
            ),
        }
    )

    # ======================================
    # GUARDAR CREDITOS
    # ======================================

    lineas = [

        "CRÉDITOS DE IMÁGENES "
        "(revisión manual obligatoria)",

        ""
    ]

    lineas.extend(
        creditos or [
            "Sin fotografías externas: "
            "ilustraciones conceptuales propias."
        ]
    )

    CREDITOS.write_text(
        "\n\n".join(lineas) + "\n",
        encoding="utf-8"
    )

    # ======================================
    # ACTUALIZAR CONTROL DE CALIDAD
    # ======================================

    if CONTROL.is_file():

        control = json.loads(
            CONTROL.read_text(
                encoding="utf-8"
            )
        )

    else:

        control = {}

    if not isinstance(
        control,
        dict
    ):

        raise ValueError(
            "control_calidad.json "
            "no es un objeto"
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
            descartadas_creditos
        ),

        "descripcion_prevista_bytes": (
            bytes_descripcion
        ),

        "revision_licencias_pendiente": True,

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
        f"{len(escenas)} escenas, "
        f"{len(fotos)} fotos externas.",
        flush=True
    )

    print(
        f"Descripcion proyectada: "
        f"{bytes_descripcion} / 5000 bytes.",
        flush=True
    )

    print(
        "No se ha montado ni publicado "
        "ningun video.",
        flush=True
    )


if __name__ == "__main__":
    main()
