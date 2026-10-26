"""
Material visual para documentales largos de Dato Nebular.

Lee:
    videos_largos/trabajo/tema.json
    videos_largos/trabajo/audio/timeline.json

Crea:
    videos_largos/trabajo/imagenes/
    videos_largos/trabajo/plan_visual.json
    videos_largos/trabajo/creditos_imagenes.txt
    videos_largos/trabajo/control_calidad.json

No genera el MP4.
No publica videos.
No modifica los Shorts.
"""

import hashlib
import html
import io
import json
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

from PIL import (
    Image,
    ImageDraw,
    ImageFilter,
    ImageFont,
    ImageOps,
)

# ==========================================
# CONFIGURACION GENERAL
# ==========================================

RAIZ = Path(__file__).resolve().parent

TRABAJO = (
    RAIZ
    / "videos_largos"
    / "trabajo"
)

TEMA = TRABAJO / "tema.json"

TIMELINE = (
    TRABAJO
    / "audio"
    / "timeline.json"
)

SALIDA_IMAGENES = (
    TRABAJO
    / "imagenes"
)

PLAN = TRABAJO / "plan_visual.json"

CREDITOS = (
    TRABAJO
    / "creditos_imagenes.txt"
)

CONTROL = (
    TRABAJO
    / "control_calidad.json"
)

# ==========================================
# CONFIGURACION VISUAL
# ==========================================

ANCHO = 1280
ALTO = 720

SEGUNDOS_ESCENA = 7.0

FONDO_FINAL_SEGUNDOS = 20.0

MAX_RESULTADOS_BUSQUEDA = 30

MAX_FOTOS_POR_BUSQUEDA = 4

MAX_DESCARGA_BYTES = 9_000_000

USER_AGENT = os.environ.get(
    "COMMONS_USER_AGENT",
    (
        "DatoNebularDocumentales/1.0 "
        "(proyecto educativo; "
        "seleccion manual antes de publicar)"
    ),
)

# ==========================================
# LIMPIAR HTML
# ==========================================

class TextoHTML(HTMLParser):

    def __init__(self):
        super().__init__()

        self.partes = []

    def handle_data(self, data):
        self.partes.append(data)


def texto_html(valor):

    parser = TextoHTML()

    parser.feed(
        str(valor or "")
    )

    texto = " ".join(
        parser.partes
    )

    texto = html.unescape(
        texto
    )

    return re.sub(
        r"\s+",
        " ",
        texto
    ).strip()


def metadato(meta, clave):

    return texto_html(
        meta.get(
            clave,
            {}
        ).get(
            "value",
            ""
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
        caracter
        for caracter in texto
        if unicodedata.category(
            caracter
        ) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        texto
    ).strip()


# ==========================================
# GUARDAR ARCHIVOS JSON
# ==========================================

def guardar_json(ruta, datos):

    temporal = ruta.with_suffix(
        ruta.suffix + ".tmp"
    )

    temporal.write_text(
        json.dumps(
            datos,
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
# LEER TEMA Y CAPITULOS
# ==========================================

def cargar_entradas():

    if (
        not TEMA.is_file()
        or not TIMELINE.is_file()
    ):

        raise FileNotFoundError(
            "Primero deben existir "
            "tema.json y audio/timeline.json"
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

    secciones = timeline.get(
        "secciones",
        []
    )

    duracion = float(
        timeline.get(
            "duracion_total_segundos",
            0
        )
    )

    # ======================================
    # VALIDAR ESTRUCTURA
    # ======================================

    if (
        not isinstance(tema, dict)
        or not isinstance(secciones, list)
        or len(secciones) != 9
    ):

        raise ValueError(
            "Tema o estructura de "
            "9 secciones incorrectos"
        )

    if not 600 <= duracion <= 900:

        raise ValueError(
            "La narracion debe durar "
            "entre 10 y 15 minutos"
        )

    if not isinstance(
        tema.get("busquedas_visuales"),
        list
    ):

        raise ValueError(
            "Falta busquedas_visuales "
            "en tema.json"
        )

    if not tema["busquedas_visuales"]:

        raise ValueError(
            "El tema necesita al menos "
            "una busqueda visual"
        )

    # ======================================
    # COMPROBAR TIEMPOS DE CAPITULOS
    # ======================================

    anterior = 0.0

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
            not isinstance(
                seccion.get("titulo"),
                str
            )
            or not seccion["titulo"]
        ):

            raise ValueError(
                "Una seccion no tiene titulo"
            )

        if (
            inicio < 0
            or fin <= inicio
            or abs(
                inicio - anterior
            ) > 0.15
        ):

            raise ValueError(
                "Tiempos inconsistentes "
                f"en seccion {indice + 1}"
            )

        anterior = fin

    if abs(
        anterior - duracion
    ) > 0.15:

        raise ValueError(
            "La timeline no coincide "
            "con la duracion total"
        )

    return (
        tema,
        secciones,
        duracion
    )


# ==========================================
# DESCARGAR DESDE WIKIMEDIA
# ==========================================

def obtener_url(
    url,
    max_bytes=1_500_000
):

    host = urllib.parse.urlparse(
        url
    ).hostname

    dominios = {
        "commons.wikimedia.org",
        "upload.wikimedia.org"
    }

    if host not in dominios:

        raise ValueError(
            "Dominio de descarga "
            "no autorizado"
        )

    solicitud = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json,image/*"
        }
    )

    with urllib.request.urlopen(
        solicitud,
        timeout=24
    ) as respuesta:

        datos = respuesta.read(
            max_bytes + 1
        )

    if len(datos) > max_bytes:

        raise ValueError(
            "Descarga demasiado grande"
        )

    return datos


# ==========================================
# COMPROBAR LICENCIAS
# ==========================================

def licencia_permitida(meta):

    """
    Admitir unicamente:
    CC0 1.0
    CC BY 3.0
    CC BY 4.0

    No aceptar NC, ND o SA.
    """

    nombre = metadato(
        meta,
        "LicenseShortName"
    ).upper().replace(
        "-",
        " "
    ).strip()

    url = metadato(
        meta,
        "LicenseUrl"
    )

    # ======================================
    # DOMINIO PUBLICO CC0
    # ======================================

    if nombre == "CC0":

        if re.fullmatch(
            (
                r"https?://creativecommons"
                r"\.org/publicdomain/zero/1\.0/?"
            ),
            url,
            re.I
        ):

            return (
                "CC0 1.0",
                url
            )

    # ======================================
    # CREATIVE COMMONS BY
    # ======================================

    coincidencia = re.fullmatch(
        r"CC BY (3\.0|4\.0)",
        nombre
    )

    if coincidencia:

        version = coincidencia.group(
            1
        )

        patron = (
            r"https?://creativecommons"
            r"\.org/licenses/by/"
            + re.escape(version)
            + r"/?"
        )

        if re.fullmatch(
            patron,
            url,
            re.I
        ):

            return (
                f"CC BY {version}",
                url
            )

    return None


# ==========================================
# PALABRAS POCO REPRESENTATIVAS
# ==========================================

PALABRAS_VACIAS = {
    "the",
    "for",
    "from",
    "and",
    "with",
    "this",
    "into",
    "about",
    "photo",
    "image",
    "illustration",
    "nasa",
    "noaa",
    "usgs",
    "space",
    "artist",
    "concept",
    "diagram",
    "showing",
    "figure",
    "view",
    "science",
    "model",
}

# ==========================================
# IMAGENES QUE NO QUEREMOS
# ==========================================

BLOQUEOS = (
    "logo",
    "flag",
    "coat of arms",
    "poster",
    "meme",
    "cover art",
    "watermark",
    "trademark",
    "advertisement",
    "certificate",
    "screenshot",
    "portrait",
)


# ==========================================
# COMPROBAR RELEVANCIA VISUAL
# ==========================================

def relevante(
    titulo,
    descripcion,
    busqueda
):

    titulo_n = normalizar(
        titulo.replace(
            "File:",
            ""
        ).replace(
            "_",
            " "
        )
    )

    descripcion_n = normalizar(
        descripcion
    )[:700]

    # Evitar resultados no deseados.

    if any(
        bloqueo in titulo_n
        for bloqueo in BLOQUEOS
    ):

        return False

    palabras = [
        palabra
        for palabra in normalizar(
            busqueda
        ).split()

        if (
            len(palabra) > 2
            and palabra not in PALABRAS_VACIAS
        )
    ]

    if not palabras:
        return False

    encontradas_titulo = sum(
        palabra in titulo_n.split()
        for palabra in set(palabras)
    )

    encontradas_descripcion = sum(
        palabra in descripcion_n.split()
        for palabra in set(palabras)
    )

    minimo = (
        2
        if len(set(palabras)) >= 2
        else 1
    )

    return (
        encontradas_titulo >= minimo
        or (
            encontradas_titulo >= 1
            and (
                encontradas_titulo
                + encontradas_descripcion
            ) >= minimo
        )
    )


# ==========================================
# CONSULTAR WIKIMEDIA COMMONS
# ==========================================

def buscar_commons(busqueda):

    parametros = {
        "action": "query",
        "generator": "search",

        "gsrsearch": (
            "filetype:bitmap "
            + busqueda
        ),

        "gsrnamespace": 6,
        "gsrlimit": MAX_RESULTADOS_BUSQUEDA,

        "prop": "imageinfo",

        "iiprop": (
            "url|mime|extmetadata"
        ),

        "iiurlwidth": 1600,

        "format": "json",
        "formatversion": 2,
    }

    url = (
        "https://commons.wikimedia.org/"
        "w/api.php?"
        + urllib.parse.urlencode(
            parametros
        )
    )

    respuesta = obtener_url(
        url,
        4_000_000
    )

    datos = json.loads(
        respuesta.decode(
            "utf-8"
        )
    )

    resultados = []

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
            "image/webp"
        ):

            continue

        metadata = info.get(
            "extmetadata",
            {}
        )

        licencia = licencia_permitida(
            metadata
        )

        titulo = pagina.get(
            "title",
            ""
        )

        descripcion = metadato(
            metadata,
            "ImageDescription"
        )

        if not licencia:

            continue

        if not relevante(
            titulo,
            descripcion,
            busqueda
        ):

            continue

        url_imagen = (
            info.get("thumburl")
            or info.get("url")
        )

        if not url_imagen:
            continue

        autor = metadato(
            metadata,
            "Artist"
        )

        if (
            licencia[0].startswith("CC BY")
            and not autor
        ):

            continue

        resultados.append({

            "titulo": titulo,

            "autor": (
                autor
                or "Autor no indicado"
            ),

            "licencia": licencia[0],

            "licencia_url": licencia[1],

            "fuente": info.get(
                "descriptionurl",
                ""
            ),

            "url_descarga": url_imagen,

            "busqueda": busqueda,

        })

    return resultados


# ==========================================
# ADAPTAR IMAGEN A FORMATO HORIZONTAL
# ==========================================

def lienzo_horizontal(imagen):

    imagen = ImageOps.exif_transpose(
        imagen
    ).convert(
        "RGB"
    )

    if (
        imagen.width < 480
        or imagen.height < 320
    ):

        raise ValueError(
            "Imagen con resolucion insuficiente"
        )

    # Crear fondo difuminado.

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

    # Mantener visible la imagen original.

    imagen.thumbnail(
        (
            ANCHO - 60,
            ALTO - 50
        ),
        Image.Resampling.LANCZOS
    )

    x = (
        ANCHO - imagen.width
    ) // 2

    y = (
        ALTO - imagen.height
    ) // 2

    fondo.paste(
        imagen,
        (x, y)
    )

    return fondo


# ==========================================
# FUENTES
# ==========================================

def fuente(tamano):

    rutas = [

        "/usr/share/fonts/truetype/"
        "dejavu/DejaVuSans-Bold.ttf",

        "/usr/share/fonts/truetype/"
        "liberation2/LiberationSans-Bold.ttf",

    ]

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

def partir_texto(
    dibujo,
    texto,
    letra,
    ancho_maximo,
    max_lineas=3
):

    palabras = texto.split()

    lineas = []
    actual = ""

    for palabra in palabras:

        intento = (
            actual + " " + palabra
        ).strip()

        ancho = dibujo.textbbox(
            (0, 0),
            intento,
            font=letra
        )[2]

        if (
            ancho > ancho_maximo
            and actual
        ):

            lineas.append(
                actual
            )

            actual = palabra

        else:

            actual = intento

    if actual:
        lineas.append(actual)

    if len(lineas) > max_lineas:

        raise ValueError(
            "Titulo demasiado largo "
            "para la tarjeta"
        )

    return lineas


# ==========================================
# GENERAR ILUSTRACION CIENTIFICA
# ==========================================

def ilustracion_conceptual(
    nombre_tema,
    titulo_seccion,
    variante,
    destino
):

    clave = (
        f"{nombre_tema}-"
        f"{titulo_seccion}-"
        f"{variante}"
    )

    seed = int(
        hashlib.sha256(
            clave.encode()
        ).hexdigest()[:12],
        16
    )

    azar = random.Random(
        seed
    )

    colores = [
        (11, 27, 58),
        (12, 47, 67),
        (38, 16, 70),
        (10, 53, 55),
    ]

    base = colores[
        variante % len(colores)
    ]

    imagen = Image.new(
        "RGB",
        (ANCHO, ALTO),
        base
    )

    dibujo = ImageDraw.Draw(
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
                int(
                    valor + factor * 25
                )
            )
            for valor in base
        )

        dibujo.rectangle(
            (
                0, y,
                ANCHO, y + 2
            ),
            fill=color
        )

    # ======================================
    # ELEMENTOS GRAFICOS
    # ======================================

    centro = (
        940 + azar.randint(-100, 100),
        325 + azar.randint(-70, 70)
    )

    acentos = [
        (65, 190, 244),
        (74, 234, 189),
        (245, 169, 106),
        (188, 135, 252),
    ]

    acento = acentos[
        variante % len(acentos)
    ]

    # Graficos conceptuales.
    # No representan datos cientificos medidos.

    for radio in (
        115,
        180,
        245
    ):

        dibujo.ellipse(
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

        x = azar.randrange(
            ANCHO
        )

        y = azar.randrange(
            ALTO
        )

        r = azar.choice(
            [1, 1, 2, 3]
        )

        dibujo.ellipse(
            (
                x-r, y-r,
                x+r, y+r
            ),
            fill=acento
        )

    # ======================================
    # TARJETA CON TITULO
    # ======================================

    dibujo.rounded_rectangle(
        (
            70, 155,
            750, 555
        ),
        radius=26,
        fill=(5, 13, 30),
        outline=acento,
        width=3
    )

    dibujo.text(
        (105, 184),
        "DATO NEBULAR  |  DOCUMENTAL",
        font=fuente(24),
        fill=acento
    )

    for tamano in range(
        46,
        25,
        -2
    ):

        letra = fuente(
            tamano
        )

        try:

            lineas = partir_texto(
                dibujo,
                titulo_seccion.upper(),
                letra,
                595,
                max_lineas=4
            )

            break

        except ValueError:
            continue

    else:

        lineas = [
            "DIVULGACION CIENTIFICA"
        ]

        letra = fuente(35)

    y = 265

    for linea in lineas:

        dibujo.text(
            (105, y),
            linea,
            font=letra,
            fill="white"
        )

        y += tamano + 12

    dibujo.text(
        (80, 663),
        "RECREACION GRAFICA CONCEPTUAL",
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
# DESCARGAR FOTOGRAFIAS
# ==========================================

def descargar_fotografias(
    tema,
    carpeta
):

    recursos = []
    creditos = []
    usados = set()

    busquedas = list(
        dict.fromkeys(
            tema.get(
                "busquedas_visuales",
                []
            )
        )
    )[:8]

    for indice, busqueda in enumerate(
        busquedas
    ):

        if (
            not isinstance(busqueda, str)
            or not busqueda.strip()
        ):
            continue

        print(
            "Buscando en Wikimedia:",
            busqueda,
            flush=True
        )

        try:

            candidatos = buscar_commons(
                busqueda
            )

        except (
            ValueError,
            KeyError,
            urllib.error.URLError,
            TimeoutError,
            OSError
        ) as error:

            print(
                "Wikimedia no disponible "
                f"para '{busqueda}': {error}",
                flush=True
            )

            continue

        descargadas = 0

        for candidata in candidatos:

            if (
                descargadas
                >= MAX_FOTOS_POR_BUSQUEDA
            ):

                break

            if candidata["titulo"] in usados:
                continue

            try:

                datos = obtener_url(
                    candidata["url_descarga"],
                    MAX_DESCARGA_BYTES
                )

                with Image.open(
                    io.BytesIO(datos)
                ) as origen:

                    imagen = lienzo_horizontal(
                        origen
                    )

                nombre = (
                    f"commons_{indice:02d}_"
                    f"{descargadas:02d}.jpg"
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
                    "Imagen descartada:",
                    error,
                    flush=True
                )

                continue

            usados.add(
                candidata["titulo"]
            )

            candidata["archivo"] = nombre

            recursos.append(
                candidata
            )

            creditos.append(
                candidata
            )

            descargadas += 1

        time.sleep(0.3)

    return (
        recursos,
        creditos
    )


# ==========================================
# PLANIFICAR ESCENAS
# ==========================================

def planificar(
    tema,
    secciones,
    duracion,
    carpeta,
    fotos
):

    recursos_por_seccion = {}

    # ======================================
    # PREPARAR RECURSOS POR CAPITULO
    # ======================================

    for indice, seccion in enumerate(
        secciones
    ):

        lista = []

        # Generar tres ilustraciones propias.

        for variante in range(3):

            nombre = (
                f"concepto_{indice:02d}_"
                f"{variante}.jpg"
            )

            ilustracion_conceptual(
                tema["tema"],
                seccion["titulo"],
                variante,
                carpeta / nombre
            )

            lista.append({

                "archivo": nombre,

                "origen": "generado"

            })

        # Añadir fotografias asociadas
        # al tema general del documental.

        for foto in fotos:

            lista.append({

                "archivo": foto["archivo"],

                "origen": "commons"

            })

        recursos_por_seccion[
            indice
        ] = lista

    # ======================================
    # CONFIGURAR MOVIMIENTOS
    # ======================================

    movimientos = (
        "zoom_entrada",
        "zoom_salida",
        "paneo_derecha",
        "paneo_izquierda"
    )

    escenas = []

    # ======================================
    # RECORRER CAPITULOS
    # ======================================

    for indice, seccion in enumerate(
        secciones
    ):

        inicio = float(
            seccion["inicio_segundos"]
        )

        fin = float(
            seccion["fin_seccion_segundos"]
        )

        # Reservar los ultimos 20 segundos
        # para la pantalla final.

        if indice == len(secciones) - 1:

            fin_normal = max(
                inicio,
                duracion - FONDO_FINAL_SEGUNDOS
            )

        else:

            fin_normal = fin

        actual = inicio
        numero = 0

        lista = recursos_por_seccion[
            indice
        ]

        # ==================================
        # CREAR ESCENAS DE 7 SEGUNDOS
        # ==================================

        while actual < fin_normal - 0.01:

            siguiente = min(
                fin_normal,
                actual + SEGUNDOS_ESCENA
            )

            visual = lista[
                (numero + indice) % len(lista)
            ]

            movimiento = movimientos[
                (numero + indice)
                % len(movimientos)
            ]

            escenas.append({

                "seccion": indice,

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
                    + visual["archivo"]
                ),

                "origen": visual["origen"],

                "movimiento": movimiento,

                "tipo": "contenido",

            })

            actual = siguiente

            numero += 1

    # ======================================
    # PREPARAR PANTALLA FINAL
    # ======================================

    nombre_final = (
        "pantalla_final.jpg"
    )

    ilustracion_conceptual(
        tema["tema"],
        "Sigue descubriendo el universo",
        3,
        carpeta / nombre_final
    )

    inicio_final = max(
        float(
            secciones[-1]["inicio_segundos"]
        ),
        duracion - FONDO_FINAL_SEGUNDOS
    )

    escenas.append({

        "seccion": 8,

        "titulo_seccion": (
            "Pantalla final"
        ),

        "tipo": "pantalla_final",

        "inicio": round(
            inicio_final,
            3
        ),

        "fin": round(
            duracion,
            3
        ),

        "archivo": (
            "imagenes/"
            + nombre_final
        ),

        "origen": "generado",

        "movimiento": "fijo",

    })

    # ======================================
    # ORDENAR ESCENAS
    # ======================================

    escenas.sort(
        key=lambda escena: (
            escena["inicio"],
            escena["fin"]
        )
    )

    # ======================================
    # COMPROBAR CONTINUIDAD
    # ======================================

    ultimo = 0.0

    for escena in escenas:

        if (
            abs(
                escena["inicio"] - ultimo
            ) > 0.15
            or (
                escena["fin"]
                <= escena["inicio"]
            )
        ):

            raise RuntimeError(
                "Plan visual discontinuo "
                f"cerca de {ultimo:.2f} segundos"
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
# GENERAR CREDITOS AUTOMATICOS
# ==========================================

def guardar_creditos(fotos):

    lineas = [

        "CRÉDITOS DE IMÁGENES "
        "(revisar antes de publicar)",

        ""

    ]

    if not fotos:

        lineas.append(
            "No se han utilizado "
            "fotografías externas. "
            "Ilustraciones propias "
            "generadas por código."
        )

    for foto in fotos:

        lineas.extend([

            "Obra: "
            + foto["titulo"],

            "Autor: "
            + foto["autor"],

            "Licencia: "
            + foto["licencia"]
            + " — "
            + foto["licencia_url"],

            "Fuente: "
            + foto["fuente"],

            (
                "Modificaciones: ajuste a "
                "formato horizontal, "
                "fondo desenfocado; "
                "el montaje posterior "
                "puede incluir recorte, "
                "paneo o zoom."
            ),

            ""

        ])

    CREDITOS.write_text(
        "\n".join(lineas) + "\n",
        encoding="utf-8"
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    # ======================================
    # LEER DOCUMENTAL
    # ======================================

    tema, secciones, duracion = (
        cargar_entradas()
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
    ) as temporal:

        carpeta = Path(
            temporal
        )

        # Buscar fotografias externas.

        fotos, creditos = (
            descargar_fotografias(
                tema,
                carpeta
            )
        )

        # Preparar todas las escenas.

        escenas = planificar(
            tema,
            secciones,
            duracion,
            carpeta,
            fotos
        )

        # Sustituir imagenes anteriores.

        if SALIDA_IMAGENES.exists():

            shutil.rmtree(
                SALIDA_IMAGENES
            )

        shutil.copytree(
            carpeta,
            SALIDA_IMAGENES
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
                    clave: valor
                    for clave, valor in foto.items()
                    if clave != "url_descarga"
                }

                for foto in fotos

            ],

            "revision_manual_obligatoria": True,

            "nota": (
                "Comprobar pertinencia de "
                "fotografias y licencias antes "
                "de publicar. La sincronizacion "
                "visual es por capitulo, no "
                "por frase hablada."
            ),

        }
    )

    # ======================================
    # GUARDAR CREDITOS
    # ======================================

    guardar_creditos(
        creditos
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

        control = {}

    control.update({

        "imagenes_preparadas": True,

        "escenas_visuales": len(
            escenas
        ),

        "fotografias_externas": len(
            fotos
        ),

        "estado": (
            "imagenes_preparadas_"
            "pendiente_montaje_y_revision"
        ),

        "revision_licencias_pendiente": True,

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
        "Plan visual preparado:",
        len(escenas),
        "escenas.",
        flush=True
    )

    print(
        "Fotografias externas:",
        len(fotos),
        flush=True
    )

    print(
        "Archivos generados:",
        flush=True
    )

    print(
        "videos_largos/trabajo/imagenes/",
        flush=True
    )

    print(
        "videos_largos/trabajo/plan_visual.json",
        flush=True
    )

    print(
        "videos_largos/trabajo/"
        "creditos_imagenes.txt",
        flush=True
    )

    print(
        "No se ha generado "
        "ni publicado ningun video.",
        flush=True
    )


if __name__ == "__main__":
    main()
