"""Dato Nebular - Fase 25.

Mantiene las mejoras visuales de la Fase 21 y el formato clasico.

En el formato cientifico:
- Agrupa subtitulos respetando las frases.
- Evita cortar articulos y preposiciones.
- Detecta pausas del audio Piper.
- Ajusta aproximadamente los cambios de subtitulo.

No modifica publicaciones, Alerta Binaria, clips ni animaciones.
"""

import html
import io
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request
from commons_restricciones_dn42 import abrir as abrir_commons, AGENTE as AGENTE_COMMONS
import wave

from array import array
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from ilustraciones_termicas_dn42 import tarjeta_termica
from ilustraciones_camellos_dn43 import dibujar_camello
from ilustraciones_isotopos_dn44 import dibujar_isotopos


# ==========================================================
# CONFIGURACION
# ==========================================================

BASE = Path(__file__).resolve().parent

VIDEO = BASE / "videos/short.mp4"
CREDITOS = BASE / "videos/creditos.txt"
INFORME = BASE / "videos/formato_nebular.json"
DESCRIPCION = BASE / "guiones/descripcion.txt"

GUION = BASE / "guiones/guion.txt"
TEMA = BASE / "guiones/tema_actual.txt"
AUDIO = BASE / "audio/narracion.wav"

HISTORIAL = (
    BASE / "canales/dato_nebular/historial_temas.json"
)

W = 540
H = 960
FPS = 24

TIEMPO_ESCENA = 4.3

AGENTE = os.environ.get(
    "COMMONS_USER_AGENT",
    AGENTE_COMMONS
)


# ==========================================================
# CATEGORIAS CIENTIFICAS
# ==========================================================

TEMAS_VISUALES = [
    (
        "isotopos",
        ("isotopo", "isotopos", "helio-3", "helio-4"),
        "helium isotope nucleus",
        ("isotope", "helium", "nucleus")
    ),
    (
        "camello",
        ("camello", "camellos", "dromedario", "dromedarios"),
        "camel desert animal",
        ("camel", "dromedary", "bactrian")
    ),
    (
        "termica",
        ("radiacion termica", "radiacion infrarroja",
         "camara termica", "camara infrarroja", "infrarrojo",
         "infrarroja", "ondas infrarrojas"),
        "infrared thermal imaging",
        ("infrared", "thermal", "thermography")
    ),
    (
        "agujero_negro",
        ("agujero negro", "agujeros negros"),
        "black hole astronomy",
        ("black hole", "m87")
    ),
    (
        "galaxia",
        ("galaxia", "galaxias", "via lactea"),
        "galaxy astronomy",
        ("galaxy", "milky way", "andromeda")
    ),
    (
        "nebulosa",
        ("nebulosa", "nebulosas"),
        "nebula astronomy",
        ("nebula",)
    ),
    (
        "exoplaneta",
        ("exoplaneta", "exoplanetas"),
        "exoplanet astronomy",
        ("exoplanet",)
    ),
    (
        "saturno",
        ("saturno",),
        "saturn planet nasa",
        ("saturn",)
    ),
    (
        "jupiter",
        ("jupiter",),
        "jupiter planet nasa",
        ("jupiter",)
    ),
    (
        "marte",
        ("marte",),
        "mars planet nasa",
        ("mars",)
    ),
    (
        "luna",
        ("luna", "lunar"),
        "moon lunar surface",
        ("moon", "lunar")
    ),
    (
        "sol",
        ("sol", "solar"),
        "sun solar nasa",
        ("sun", "solar")
    ),
    (
        "estrellas",
        ("estrella", "estrellas"),
        "stars astronomy",
        ("stars", "star field")
    ),
    (
        "telescopio",
        ("telescopio", "telescopios"),
        "astronomical telescope",
        ("telescope",)
    ),
    (
        "gravedad",
        ("gravedad", "gravitacion"),
        "gravity physics experiment",
        ("gravity", "gravitational")
    ),
    (
        "magnetismo",
        ("magnetismo", "iman", "campo magnetico"),
        "magnetic field experiment",
        ("magnet", "magnetic")
    ),
    (
        "adn",
        ("adn", "doble helice", "genetica"),
        "DNA double helix",
        ("dna", "double helix")
    ),
    (
        "cerebro",
        ("cerebro", "cerebral"),
        "human brain neuroscience",
        ("brain",)
    ),
    (
        "neuronas",
        ("neurona", "neuronas", "sinapsis"),
        "neuron microscopy",
        ("neuron",)
    ),
    (
        "celulas",
        ("celula", "celulas"),
        "cells microscopy",
        ("cell", "cells")
    ),
    (
        "bacteria",
        ("bacteria", "bacterias"),
        "bacteria microscope",
        ("bacteria", "bacterium")
    ),
    (
        "virus",
        ("virus", "virion"),
        "virus micrograph",
        ("virus", "virion")
    ),
    (
        "corazon",
        ("corazon", "cardiaco"),
        "human heart anatomy",
        ("human heart", "heart anatomy")
    ),
    (
        "pulmones",
        ("pulmon", "pulmones"),
        "human lungs anatomy",
        ("lung",)
    ),
    (
        "volcan",
        ("volcan", "volcanes", "erupcion"),
        "volcano eruption",
        ("volcano", "volcanic")
    ),
    (
        "sismos",
        ("terremoto", "terremotos", "sismo", "seismo"),
        "earthquake geology",
        ("earthquake", "seismic")
    ),
    (
        "oceano",
        ("oceano", "mar profundo", "marino"),
        "underwater ocean",
        ("ocean", "underwater")
    ),
    (
        "corales",
        ("coral", "corales"),
        "coral reef",
        ("coral",)
    ),
    (
        "pulpo",
        ("pulpo", "pulpos"),
        "octopus underwater",
        ("octopus",)
    ),
    (
        "tiburon",
        ("tiburon", "tiburones"),
        "shark underwater",
        ("shark",)
    ),
    (
        "robotica",
        ("robot", "robots", "robotica"),
        "industrial robotics",
        ("robot",)
    ),
    (
        "microchips",
        ("microprocesador", "microchip", "procesador"),
        "microprocessor computer chip",
        ("microprocessor", "microchip")
    ),
    (
        "laboratorio",
        ("laboratorio", "cientificos", "investigadores"),
        "science laboratory",
        ("laboratory", "science lab")
    ),
    (
        "metodo",
        (
            "metodo cientifico",
            "hipotesis",
            "hipotesis cientifica",
            "experimento",
            "experimentos",
            "variable controlada",
            "variables controladas"
        ),
        "scientific laboratory experiment",
        ("laboratory", "experiment")
    ),
    (
        "medicion",
        (
            "medicion",
            "medir",
            "mediciones",
            "instrumento cientifico"
        ),
        "laboratory measurement instrument",
        ("measurement", "laboratory")
    ),
    (
        "microscopio",
        ("microscopio", "microscopios"),
        "microscope science",
        ("microscope",)
    )
]


IGNORAR_ARCHIVOS = (
    "logo",
    "flag",
    "coat of arms",
    "football",
    "soccer",
    "poster",
    "book cover",
    "advert",
    "politician",
    "selfie",
    "album cover",
    "icon",
    "mascot",
    "cartoon",
    "diagram",
    "map of",
    "screenshot"
)


# ==========================================================
# NORMALIZAR TEXTO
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


def palabras_contiene(texto, expresion):

    return (
        f" {normalizar(expresion)} "
        in f" {normalizar(texto)} "
    )


def conceptos(texto):

    encontrados = []

    for clave, sinonimos, consulta, pistas in TEMAS_VISUALES:

        coincidencias = [
            s for s in sinonimos
            if palabras_contiene(texto, s)
        ]

        if coincidencias:

            encontrados.append((
                max(map(len, coincidencias)),
                clave,
                consulta,
                pistas
            ))

    return sorted(
        encontrados,
        reverse=True
    )


def elegir_concepto(texto):

    lista = conceptos(texto)

    return lista[0] if lista else None


# ==========================================================
# TIPOGRAFIA
# ==========================================================

def fuente(tamano):

    for ruta in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
    ):

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


def envolver(
    dibujo,
    texto,
    tipografia,
    ancho,
    max_lineas=None
):

    filas = []
    actual = ""

    for palabra in texto.split():

        nuevo = (
            f"{actual} {palabra}"
        ).strip()

        if (
            actual
            and dibujo.textbbox(
                (0, 0),
                nuevo,
                font=tipografia
            )[2] > ancho
        ):

            filas.append(actual)
            actual = palabra

        else:

            actual = nuevo

    if actual:
        filas.append(actual)

    if max_lineas and len(filas) > max_lineas:

        filas = filas[:max_lineas]

        ultima = filas[-1]

        while (
            ultima
            and dibujo.textbbox(
                (0, 0),
                ultima + "…",
                font=tipografia
            )[2] > ancho
        ):

            ultima = (
                ultima.rsplit(" ", 1)[0]
                if " " in ultima
                else ultima[:-1]
            )

        filas[-1] = (
            ultima.rstrip() + "…"
        )

    return filas


def limpiar_html(texto):

    return re.sub(
        r"\s+",
        " ",
        html.unescape(
            re.sub(
                r"<[^>]*>",
                " ",
                texto or ""
            )
        )
    ).strip()


# ==========================================================
# COMPROBAR LICENCIAS
# ==========================================================

def licencia_tipo(texto):

    clave = normalizar(
        texto
    ).replace(" ", "")

    if (
        clave.startswith("cc0")
        or clave in (
            "publicdomain",
            "pd",
            "pdold",
            "pdus"
        )
    ):
        return "libre"

    if (
        clave.startswith("ccby")
        and not any(
            x in clave
            for x in ("sa", "nd", "nc")
        )
    ):
        return "atribucion"

    return None


# ==========================================================
# DESCARGAR RECURSOS
# ==========================================================

def url_wikimedia_foto_valida(url):
    """Commons puede devolver miniaturas desde thumb.wikimedia.org.

    Aceptar exclusivamente los dos CDN oficiales HTTPS, sin credenciales.
    La validación se repite tras cada redirección.
    """
    try:
        parsed = urllib.parse.urlsplit(str(url))
        return (
            parsed.scheme == "https"
            and parsed.hostname in {"upload.wikimedia.org", "thumb.wikimedia.org"}
            and not parsed.username and not parsed.password
        )
    except (ValueError, TypeError):
        return False


def descargar(
    url,
    limite=7_000_000
):

    if not url_wikimedia_foto_valida(url):
        raise ValueError("URL de imagen fuera de los CDN oficiales de Commons")

    peticion = urllib.request.Request(
        url,
        headers={
            "User-Agent": AGENTE
        }
    )

    with abrir_commons(
        peticion,
        timeout=14
    ) as respuesta:

        if not url_wikimedia_foto_valida(respuesta.geturl()):
            raise ValueError(
                "Redirección de archivo no permitida"
            )

        datos = respuesta.read(
            limite + 1
        )

    if len(datos) > limite:
        raise ValueError(
            "Archivo demasiado grande"
        )

    return datos


# ==========================================================
# FOTOGRAFIAS DE WIKIMEDIA
# ==========================================================

def buscar_foto(
    consulta,
    pistas,
    fuentes_usadas
):

    # DN-49: para fotografías ya verificadas de Commons, consultar el
    # título de archivo EXACTO. Evita que una búsqueda genérica devuelva
    # ballenas de otra especie o diagramas irrelevantes.
    consulta_exacta = str(consulta).startswith("File:")
    opciones = {
        "action": "query",
        "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata",
        "iiextmetadatafilter": "ImageDescription|ObjectName|Categories|LicenseShortName|LicenseUrl|Artist",
        "iiurlwidth": 900,
        "format": "json",
        "formatversion": 2
    }
    if consulta_exacta:
        opciones["titles"] = str(consulta)
    else:
        opciones.update({
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": "filetype:bitmap " + consulta,
            "gsrlimit": 32,
        })
    parametros = urllib.parse.urlencode(opciones)

    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + parametros
    )

    try:

        peticion = urllib.request.Request(
            url,
            headers={
                "User-Agent": AGENTE
            }
        )

        with abrir_commons(
            peticion,
            timeout=12
        ) as respuesta:

            datos = json.loads(
                respuesta.read(1_500_000)
            )

    except (
        OSError,
        ValueError,
        TimeoutError
    ) as error:

        print(
            "Commons sin resultados:",
            str(error)[:100],
            flush=True
        )

        return None

    paginas = datos.get("query", {}).get("pages", [])
    rechazos = {}

    def rechazar(motivo):
        rechazos[motivo] = rechazos.get(motivo, 0) + 1

    for pagina in paginas:

        info = next(
            iter(
                pagina.get("imageinfo", [])
            ),
            None
        )

        if not info:
            rechazar('sin_imageinfo')
            continue

        if info.get("mime") not in (
            "image/jpeg",
            "image/png"
        ):
            rechazar("formato_no_admitido")
            continue

        titulo = pagina.get(
            "title",
            ""
        )

        nombre = normalizar(
            titulo
        )

        if any(
            re.search(
                r"\b" + re.escape(p) + r"\b",
                nombre
            )
            for p in IGNORAR_ARCHIVOS
        ):
            rechazar('titulo_excluido')
            continue

        # DN-109: descripción original y categorías como evidencia adicional.
        # No se acepta la consulta como evidencia de relevancia.
        from visuales_evidencia_dn109 import evidencia_commons
        evidencia = evidencia_commons(info.get("extmetadata", {}))
        if not any(palabras_contiene(nombre, p) for p in pistas) and not any(
            palabras_contiene(normalizar(evidencia), p) for p in pistas
        ):
            rechazar('titulo_sin_coincidencia')
            continue

        fuente_url = info.get(
            "descriptionurl",
            ""
        )

        archivo_url = (
            info.get("thumburl")
            or info.get("url")
            or ""
        )

        if (
            fuente_url in fuentes_usadas
            or not url_wikimedia_foto_valida(archivo_url)
        ):
            rechazar('fuente_repetida_o_url_invalida')
            continue

        metadatos = info.get(
            "extmetadata",
            {}
        )

        def campo(c):

            return limpiar_html(
                metadatos.get(
                    c,
                    {}
                ).get(
                    "value",
                    ""
                )
            )

        licencia = campo(
            "LicenseShortName"
        )

        tipo_licencia = licencia_tipo(
            licencia
        )

        autor = campo(
            "Artist"
        )

        licencia_url = campo(
            "LicenseUrl"
        )

        if (
            not tipo_licencia
            or not fuente_url.startswith(
                "https://commons.wikimedia.org/"
            )
        ):
            rechazar("licencia_o_fuente_no_admitida")
            continue

        if (
            tipo_licencia == "atribucion"
            and (
                not autor
                or not licencia_url
            )
        ):
            rechazar('atribucion_incompleta')
            continue

        try:

            with Image.open(
                io.BytesIO(
                    descargar(archivo_url)
                )
            ) as imagen:

                imagen = ImageOps.exif_transpose(
                    imagen
                )

                if (
                    min(imagen.size) < 280
                    or imagen.width * imagen.height
                    > 20_000_000
                ):
                    rechazar('resolucion_no_admitida')
                    continue

                foto = imagen.convert(
                    "RGB"
                )

            return foto, {
                "titulo": titulo,
                "evidencia_semantica": evidencia,
                "autor": autor or "Wikimedia Commons",
                "licencia": licencia,
                "licencia_url": licencia_url,
                "fuente": fuente_url,
                "consulta": consulta
            }

        except (
            OSError,
            ValueError,
            TimeoutError
        ) as error:

            rechazar("error_descarga_o_decodificacion")
            print(
                "Fotografía descartada:",
                str(error)[:100],
                flush=True
            )

    print("DN-107: consulta sin foto válida:", consulta,
          "candidatos:", len(paginas), "rechazos:", rechazos, flush=True)
    return None


# ==========================================================
# FRASES Y TIEMPOS DE LA NARRACION
# ==========================================================

def frases_con_tiempos(
    texto,
    duracion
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

    if not frases:
        return []

    pesos = [
        max(
            1,
            len(frase.split())
        )
        for frase in frases
    ]

    total = sum(pesos)
    acumulado = 0
    salida = []

    for frase, peso in zip(
        frases,
        pesos
    ):

        inicio = (
            duracion * acumulado / total
        )

        acumulado += peso

        final = (
            duracion * acumulado / total
        )

        salida.append((
            inicio,
            final,
            frase
        ))

    return salida


def frase_en_segundo(
    frases,
    tiempo
):

    for inicio, final, frase in frases:

        if inicio <= tiempo < final:
            return frase

    return (
        frases[-1][2]
        if frases
        else ""
    )


def resumen_frase(
    frase,
    max_palabras=10
):

    limpia = re.sub(
        r"\s+",
        " ",
        frase
    ).strip().strip(
        "¿?¡!"
    )

    palabras = limpia.split()

    return (
        " ".join(
            palabras[:max_palabras]
        )
        + (
            "…"
            if len(palabras) > max_palabras
            else ""
        )
    )


# ==========================================================
# TARJETAS EXPLICATIVAS
# ==========================================================

def tarjeta(
    tema,
    frase,
    indice,
    clave
):

    imagen = Image.new(
        "RGB",
        (W, 590),
        "#081b2d"
    )

    dibujo = ImageDraw.Draw(
        imagen
    )

    dibujo.rounded_rectangle(
        (25, 24, 515, 564),
        radius=22,
        fill="#102b42",
        outline="#27677f",
        width=2
    )

    if clave == "termica":
        return tarjeta_termica(indice, frase, W, 590)
    if clave == "camello":
        return dibujar_camello(indice, W, 590)
    if clave == "isotopos":
        return dibujar_isotopos(indice, W, 590)

    if (
        clave == "metodo"
        or any(
            palabras_contiene(tema, p)
            for p in (
                "hipotesis",
                "metodo cientifico",
                "experimento"
            )
        )
    ):

        pasos = (
            "OBSERVAR",
            "HIPÓTESIS",
            "EXPERIMENTO",
            "RESULTADOS"
        )

        activo = indice % len(pasos)

        dibujo.text(
            (270, 67),
            "COMPROBAR UNA IDEA",
            font=fuente(22),
            fill="#e8faff",
            anchor="mm"
        )

        for j, etiqueta in enumerate(
            pasos
        ):

            arriba = 112 + j * 92

            color = (
                "#42dbd0"
                if j == activo
                else "#2c5367"
            )

            dibujo.rounded_rectangle(
                (
                    60,
                    arriba,
                    480,
                    arriba + 68
                ),
                radius=15,
                fill="#18384f",
                outline=color,
                width=3
            )

            dibujo.text(
                (96, arriba + 34),
                str(j + 1),
                font=fuente(23),
                fill=color,
                anchor="mm"
            )

            dibujo.text(
                (165, arriba + 34),
                etiqueta,
                font=fuente(20),
                fill="white",
                anchor="lm"
            )

        dibujo.text(
            (270, 518),
            "ESQUEMA SIMPLIFICADO",
            font=fuente(15),
            fill="#a6dce7",
            anchor="mm"
        )

    else:

        dibujo.text(
            (270, 74),
            "DATO NEBULAR",
            font=fuente(19),
            fill="#75dff4",
            anchor="mm"
        )

        dibujo.ellipse(
            (200, 145, 340, 285),
            outline="#42c7e5",
            width=5
        )

        dibujo.ellipse(
            (227, 172, 313, 258),
            fill="#1b708c",
            outline="#abeaf4",
            width=3
        )

        dibujo.text(
            (270, 333),
            "IDEA CLAVE",
            font=fuente(19),
            fill="#7fe1eb",
            anchor="mm"
        )

        resumen = resumen_frase(
            frase or tema,
            13
        )

        for j, linea in enumerate(
            envolver(
                dibujo,
                resumen,
                fuente(24),
                420,
                4
            )
        ):

            dibujo.text(
                (270, 390 + j * 36),
                linea,
                font=fuente(24),
                fill="#f6fdff",
                anchor="mm"
            )

        dibujo.text(
            (270, 544),
            "TEXTO DE LA NARRACIÓN",
            font=fuente(13),
            fill="#93c4d8",
            anchor="mm"
        )

    return imagen


# ==========================================================
# PREPARAR ESCENAS
# ==========================================================

def preparar_escena(
    imagen,
    paso
):

    fondo = ImageOps.fit(
        imagen,
        (W, 590),
        method=Image.Resampling.BILINEAR
    )

    fondo = Image.blend(
        fondo.filter(
            ImageFilter.GaussianBlur(12)
        ),
        Image.new(
            "RGB",
            (W, 590),
            "#0c1524"
        ),
        0.32
    )

    foto = ImageOps.contain(
        imagen,
        (W - 20, 568),
        Image.Resampling.LANCZOS
    )

    x = (
        W - foto.width
    ) // 2

    y = (
        590 - foto.height
    ) // 2

    margen = max(
        0,
        min(x, 10)
    )

    x += max(
        -margen,
        min(
            margen,
            (paso - 4) // 2
        )
    )

    fondo.paste(
        foto,
        (x, y)
    )

    return fondo


# ==========================================================
# FASE 25 - SUBTITULOS MEJORADOS
# ==========================================================

PALABRAS_SIN_CORTE = {
    "el",
    "la",
    "los",
    "las",
    "un",
    "una",
    "unos",
    "unas",
    "de",
    "del",
    "a",
    "al",
    "en",
    "con",
    "sin",
    "por",
    "para",
    "que",
    "se",
    "su",
    "sus",
    "y",
    "o",
    "e",
    "u",
    "como",
    "cuando",
    "aunque",
    "entre",
    "sobre",
    "desde",
    "hacia"
}


# ==========================================================
# DETECTAR PAUSAS DE LA VOZ PIPER
# ==========================================================

def detectar_pausas_piper(ruta):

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

            frecuencia = wav.getframerate()

            ventana = max(
                1,
                round(frecuencia * 0.02)
            )

            energias = []

            while True:

                bloque = wav.readframes(
                    ventana
                )

                if not bloque:
                    break

                valores = array("h")

                valores.frombytes(
                    bloque
                )

                if sys.byteorder != "little":
                    valores.byteswap()

                energias.append(
                    sum(
                        abs(x)
                        for x in valores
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
                (len(energias) - 1) * 0.85
            )
        ]

        umbral = max(
            50.0,
            referencia * 0.075
        )

        marcas = []
        comienzo = None

        for i, volumen in enumerate(
            energias + [float("inf")]
        ):

            if volumen < umbral:

                if comienzo is None:
                    comienzo = i

            elif comienzo is not None:

                if i - comienzo >= 6:

                    centro = (
                        comienzo + i
                    ) * 0.01

                    if (
                        0.18 < centro
                        < len(energias) * 0.02 - 0.18
                    ):
                        marcas.append(
                            round(centro, 3)
                        )

                comienzo = None

        return marcas

    except (
        OSError,
        ValueError,
        EOFError,
        wave.Error
    ):
        return []


# ==========================================================
# DIVIDIR EL GUION EN ORACIONES
# ==========================================================

def separar_oraciones(texto):

    texto = re.sub(
        r"\s+",
        " ",
        texto
    ).strip()

    return [
        oracion.split()
        for oracion in re.split(
            r"(?<=[.!?;:])\s+",
            texto
        )
        if oracion.strip()
    ]


# ==========================================================
# AGRUPAR PALABRAS SIN CORTES EXTRAÑOS
# ==========================================================

def agrupar_palabras(palabras):

    n = len(palabras)

    if n <= 2:
        return [palabras] if palabras else []

    mejor = [
        (float("inf"), [])
        for _ in range(n + 1)
    ]

    mejor[n] = (
        0.0,
        []
    )

    for i in range(
        n - 1,
        -1,
        -1
    ):

        for j in range(
            i + 1,
            min(i + 5, n) + 1
        ):

            tramo = palabras[i:j]

            texto = " ".join(
                tramo
            )

            longitud = len(
                texto
            )

            if (
                longitud > 38
                and j > i + 1
            ):
                continue

            puntuacion = (
                (len(tramo) - 3.7) ** 2
                * 0.7
            )

            if (
                len(tramo) == 1
                and n > 1
            ):
                puntuacion += 9

            if longitud > 38:
                puntuacion += 9

            if j < n:

                ultimo = re.sub(
                    r"[^a-záéíóúüñ]",
                    "",
                    tramo[-1].lower()
                )

                primero = re.sub(
                    r"[^a-záéíóúüñ]",
                    "",
                    palabras[j].lower()
                )

                if ultimo in PALABRAS_SIN_CORTE:
                    puntuacion += 6

                if primero in PALABRAS_SIN_CORTE:
                    puntuacion += 2

                if tramo[-1].endswith(
                    (",", ";", ":")
                ):
                    puntuacion -= 1.6

            total = (
                puntuacion
                + mejor[j][0]
            )

            if total < mejor[i][0]:

                mejor[i] = (
                    total,
                    [tramo] + mejor[j][1]
                )

    return (
        mejor[0][1]
        or [palabras]
    )


# ==========================================================
# ESTIMAR DURACION DE UN BLOQUE
# ==========================================================

def peso_bloque(palabras):

    peso = 0.0

    for palabra in palabras:

        letras = re.sub(
            r"[^a-záéíóúüñ0-9]",
            "",
            palabra.lower()
        )

        peso += (
            1.0
            + min(12, len(letras)) * 0.12
        )

    if (
        palabras
        and palabras[-1].endswith(
            (".", "!", "?", ";", ":")
        )
    ):
        peso += 0.65

    elif (
        palabras
        and palabras[-1].endswith(",")
    ):
        peso += 0.25

    return peso


# ==========================================================
# CALCULAR SUBTITULOS
# ==========================================================

def subtitulos_fase25(
    texto,
    duracion,
    archivo_audio
):

    oraciones = separar_oraciones(
        texto
    )

    bloques = []

    for oracion in oraciones:

        bloques.extend(
            agrupar_palabras(oracion)
        )

    if not bloques:

        raise ValueError(
            "No existen palabras para los subtítulos"
        )

    pesos = [
        peso_bloque(b)
        for b in bloques
    ]

    total = sum(pesos)

    pausas = detectar_pausas_piper(
        archivo_audio
    )

    fronteras = [0.0]
    acumulado = 0.0

    for i, peso in enumerate(
        pesos[:-1]
    ):

        acumulado += peso

        esperado = (
            duracion * acumulado / total
        )

        final_frase = bloques[i][-1].endswith(
            (".", "?", "!", ";", ":")
        )

        coma = bloques[i][-1].endswith(
            ","
        )

        margen = (
            0.55
            if final_frase
            else (
                0.30
                if coma
                else 0.0
            )
        )

        if margen:

            opciones = [
                p
                for p in pausas
                if (
                    abs(p - esperado) <= margen
                    and p > fronteras[-1] + 0.14
                )
            ]

            if opciones:

                esperado = min(
                    opciones,
                    key=lambda x: abs(x - esperado)
                )

        minimo = (
            fronteras[-1] + 0.12
        )

        maximo = (
            duracion
            - (len(bloques) - i - 1) * 0.12
        )

        fronteras.append(
            max(
                minimo,
                min(maximo, esperado)
            )
        )

    fronteras.append(
        duracion
    )

    salida = []

    for i, bloque in enumerate(
        bloques
    ):

        salida.append((
            round(fronteras[i], 3),
            round(fronteras[i + 1], 3),
            " ".join(bloque)
        ))

    informacion = {
        "metodo": "frases_y_pausas_estimadas",
        "bloques": len(salida),
        "pausas_detectadas": len(pausas),
        "alineacion_palabra_a_palabra": False,
        "ejemplo_bloques": [
            b[2]
            for b in salida[:6]
        ]
    }

    return salida, informacion


# ==========================================================
# PLANIFICAR ESCENAS VISUALES
# ==========================================================

def plan_de_escenas(
    tema,
    guion,
    duracion
):

    frases = frases_con_tiempos(
        guion,
        duracion
    )

    total = max(
        1,
        math.ceil(
            duracion / TIEMPO_ESCENA
        )
    )

    plan = []

    for i in range(total):

        inicio = (
            i * TIEMPO_ESCENA
        )

        frase = frase_en_segundo(
            frases,
            min(
                duracion - 0.01,
                inicio + TIEMPO_ESCENA * 0.5
            )
        )

        especifico = elegir_concepto(
            frase
        )

        general = elegir_concepto(
            tema
        )

        elegido = (
            especifico
            or general
        )

        plan.append({
            "inicio": round(inicio, 2),
            "frase": frase,
            "clave": (
                elegido[1]
                if elegido
                else "general"
            ),
            "consulta": (
                elegido[2]
                if elegido
                else ""
            ),
            "pistas": (
                elegido[3]
                if elegido
                else ()
            ),
            "origen_criterio": (
                "frase"
                if especifico
                else (
                    "titulo"
                    if general
                    else "sin_concepto"
                )
            )
        })

    return plan


# ==========================================================
# CREDITOS
# ==========================================================

def insertar_creditos(datos):

    if not datos:

        CREDITOS.write_text(
            "Sin imágenes externas nuevas.\n",
            encoding="utf-8"
        )

        return

    lineas = []

    for dato in datos:

        lineas.append(
            ("iNaturalist: " if dato.get("origen")=="inaturalist_foto" else "Wikimedia Commons: ")
            + f"{dato['titulo']} — "
            f"{dato['autor']} — "
            f"{dato['licencia']} — "
            f"{dato['licencia_url']} — "
            f"{dato['fuente']}"
        )

    CREDITOS.write_text(
        "\n".join(lineas) + "\n",
        encoding="utf-8"
    )

    if DESCRIPCION.is_file():

        original = DESCRIPCION.read_text(
            encoding="utf-8"
        ).rstrip()

        bloque = (
            "\n\nImágenes utilizadas:\n"
            + "\n".join(lineas)
        )

        if len(
            (original + bloque).encode("utf-8")
        ) <= 4000:

            DESCRIPCION.write_text(
                original + bloque + "\n",
                encoding="utf-8"
            )

        else:

            raise ValueError(
                "No caben los créditos de las fotografías "
                "en la descripción"
            )


# ==========================================================
# MONTAR SHORT CIENTIFICO
# ==========================================================

def montar_cientifico(
    tema,
    guion,
    duracion
):

    if os.getenv("DN45_IMAGE_FIRST", "0") == "1":
        from montar_imagenes_dn45 import montar as montar_dn45
        return montar_dn45(tema, guion, duracion)

    plan = plan_de_escenas(
        tema,
        guion,
        duracion
    )

    fotos = {}
    creditos = []
    usadas = set()
    consultas = []

    for escena in plan:

        if (
            escena["consulta"]
            and escena["clave"] not in consultas
        ):

            consultas.append(
                escena["clave"]
            )

    for clave in consultas[:3]:

        escena = next(
            e for e in plan
            if e["clave"] == clave
        )

        hallazgo = buscar_foto(
            escena["consulta"],
            escena["pistas"],
            usadas
        )

        if not hallazgo:
            continue

        imagen, atribucion = hallazgo

        candidato = (
            creditos + [atribucion]
        )

        descripcion = (
            DESCRIPCION.read_text(
                encoding="utf-8"
            )
            if DESCRIPCION.is_file()
            else ""
        )

        cred = (
            "\n\nImágenes utilizadas:\n"
            + "\n".join(
                f"{d['titulo']} — "
                f"{d['autor']} — "
                f"{d['licencia']} — "
                f"{d['licencia_url']} — "
                f"{d['fuente']}"
                for d in candidato
            )
        )

        if len(
            (descripcion + cred).encode("utf-8")
        ) > 4000:
            continue

        fotos[clave] = imagen

        creditos.append(
            atribucion
        )

        usadas.add(
            atribucion["fuente"]
        )

    insertar_creditos(
        creditos
    )

    # ======================================
    # PREPARAR FOTOGRAMAS
    # ======================================

    cache = {}

    for i, escena in enumerate(
        plan
    ):

        foto = (
            fotos.get(
                escena["clave"]
            )
            if i % 3 == 2
            else None
        )

        clave_cache = (
            escena["clave"]
            if foto is not None
            else f"tarjeta_{i}"
        )

        imagen = (
            foto
            if foto is not None
            else tarjeta(
                tema,
                escena["frase"],
                i,
                escena["clave"]
            )
        )

        cache[clave_cache] = [
            preparar_escena(
                imagen,
                paso
            )
            for paso in range(9)
        ]

        escena["cache"] = clave_cache

        escena["tipo"] = (
            "fotografia"
            if foto is not None
            else "tarjeta"
        )
        escena["ilustracion_local_especifica"] = (
            foto is None
            and escena["clave"] in ("camello", "termica", "isotopos")
        )

    # ======================================
    # FONDO GENERAL
    # ======================================

    base = Image.new(
        "RGB",
        (W, H),
        "#081222"
    )

    dibujo = ImageDraw.Draw(
        base
    )

    dibujo.rounded_rectangle(
        (155, 12, 385, 48),
        radius=15,
        fill="#12273d"
    )

    dibujo.text(
        (270, 30),
        "DATO NEBULAR",
        font=fuente(18),
        fill="#8ce9f7",
        anchor="mm"
    )

    tipo_titulo = fuente(17)

    titulo_lineas = envolver(
        dibujo,
        tema.upper(),
        tipo_titulo,
        485,
        2
    )

    for i, linea in enumerate(
        titulo_lineas
    ):

        dibujo.text(
            (270, 65 + 25 * i),
            linea,
            font=tipo_titulo,
            fill="white",
            anchor="mm"
        )

    dibujo.rectangle(
        (0, 710, W, 712),
        fill="#17445b"
    )

    # Panel de subtitulos

    dibujo.rounded_rectangle(
        (26, 746, 514, 862),
        radius=21,
        fill="#11273f"
    )

    dibujo.text(
        (270, 894),
        "DESCUBRE LA CIENCIA",
        font=fuente(14),
        fill="#66b8d1",
        anchor="mm"
    )

    # ======================================
    # NUEVA GENERACION DE SUBTITULOS
    # ======================================

    subtitulos, info_subtitulos = subtitulos_fase25(
        guion,
        duracion,
        AUDIO
    )

    print(
        "FASE 25:",
        info_subtitulos["bloques"],
        "bloques de subtitulos;",
        info_subtitulos["pausas_detectadas"],
        "pausas detectadas",
        flush=True
    )

    # ======================================
    # CONFIGURAR FFMPEG
    # ======================================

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
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(AUDIO),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "23",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-t",
        f"{duracion:.3f}",
        "-movflags",
        "+faststart",
        str(VIDEO)
    ]

    proceso = subprocess.Popen(
        comando,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    try:

        indice_sub = 0

        total_frames = math.ceil(
            duracion * FPS
        )

        for n in range(
            total_frames
        ):

            tiempo = n / FPS

            escena = plan[
                min(
                    len(plan) - 1,
                    int(
                        tiempo / TIEMPO_ESCENA
                    )
                )
            ]

            frames = cache[
                escena["cache"]
            ]

            fase = (
                tiempo - escena["inicio"]
            ) / TIEMPO_ESCENA

            indice = max(
                0,
                min(
                    8,
                    int(fase * 9)
                )
            )

            fotograma = base.copy()

            fotograma.paste(
                frames[indice],
                (0, 120)
            )

            # ==================================
            # SUBTITULO ACTUAL
            # ==================================

            while (
                indice_sub + 1 < len(subtitulos)
                and tiempo >= subtitulos[indice_sub][1]
            ):
                indice_sub += 1

            texto_sub = subtitulos[
                indice_sub
            ][2]

            dibujo_frame = ImageDraw.Draw(
                fotograma
            )

            tamano = 26

            lineas = envolver(
                dibujo_frame,
                texto_sub,
                fuente(tamano),
                436
            )

            if len(lineas) > 3:

                tamano = 21

                lineas = envolver(
                    dibujo_frame,
                    texto_sub,
                    fuente(tamano),
                    445,
                    3
                )

            y = (
                799
                - (
                    (len(lineas) - 1) * 31
                ) // 2
            )

            for linea in lineas:

                dibujo_frame.text(
                    (270, y),
                    linea,
                    font=fuente(tamano),
                    fill="white",
                    anchor="mm",
                    stroke_width=2,
                    stroke_fill="#06111f"
                )

                y += 31

            # ==================================
            # BARRA DE PROGRESO
            # ==================================

            dibujo_frame.rounded_rectangle(
                (38, 927, 502, 934),
                radius=3,
                fill="#1a374a"
            )

            progreso = max(
                1,
                round(
                    464
                    * tiempo
                    / max(duracion, 0.1)
                )
            )

            dibujo_frame.rounded_rectangle(
                (
                    38,
                    927,
                    min(
                        502,
                        38 + progreso
                    ),
                    934
                ),
                radius=3,
                fill="#65e3ff"
            )

            proceso.stdin.write(
                fotograma.tobytes()
            )

        proceso.stdin.close()

        error = proceso.stderr.read().decode(
            "utf-8",
            "replace"
        )

        codigo = proceso.wait(
            timeout=70
        )

        if codigo:

            raise RuntimeError(
                "FFmpeg no pudo montar el Short: "
                + error[-550:]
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

    return (
        plan,
        len(creditos),
        info_subtitulos
    )


# ==========================================================
# FORMATO CLASICO
# ==========================================================

def montar_clasico():

    subprocess.run(
        [
            sys.executable,
            str(
                BASE / "generar_video.py"
            )
        ],
        cwd=BASE,
        env={
            **os.environ,
            "CANAL": "dato_nebular"
        },
        check=True
    )


# ==========================================================
# VALIDAR VIDEO FINAL
# ==========================================================

def validar_video_final(duracion):

    if (
        not VIDEO.is_file()
        or VIDEO.stat().st_size < 20_000
    ):

        raise RuntimeError(
            "No se ha generado un MP4 completo"
        )

    respuesta = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,width,height",
            "-of",
            "json",
            str(VIDEO)
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=30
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

    if not video or not audio:

        raise RuntimeError(
            "Falta la pista de vídeo o audio"
        )

    if (
        video.get("width"),
        video.get("height")
    ) != (W, H):

        raise RuntimeError(
            "Resolución inesperada del Short"
        )

    if abs(
        float(
            datos["format"]["duration"]
        ) - duracion
    ) > 0.5:

        raise RuntimeError(
            "Duración incorrecta del Short"
        )


# ==========================================================
# PROGRAMA PRINCIPAL
# ==========================================================

def main():

    if os.environ.get(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "Este generador es exclusivo de Dato Nebular"
        )

    for ruta in (
        GUION,
        TEMA,
        AUDIO,
        DESCRIPCION
    ):

        if not ruta.is_file():

            raise FileNotFoundError(
                str(ruta)
            )

    tema = TEMA.read_text(
        encoding="utf-8"
    ).strip()

    guion = GUION.read_text(
        encoding="utf-8"
    ).strip()

    if not tema or not guion:

        raise ValueError(
            "Tema o guion vacío"
        )

    with wave.open(
        str(AUDIO),
        "rb"
    ) as wav:

        duracion = (
            wav.getnframes()
            / wav.getframerate()
        )

    if not 8 <= duracion <= 180:

        raise ValueError(
            "Duración de audio no admitida"
        )

    VIDEO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    modo = os.getenv(
        "FORMATO_NEBULAR",
        "alterno"
    ).strip().lower()

    if modo not in (
        "alterno",
        "clasico",
        "cientifico"
    ):

        raise ValueError(
            "FORMATO_NEBULAR debe ser "
            "alterno, clasico o cientifico"
        )

    if modo == "alterno":

        historial = json.loads(
            HISTORIAL.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(
            historial,
            list
        ):

            raise ValueError(
                "Historial de temas inválido"
            )

        modo = (
            "cientifico"
            if len(historial) % 2 == 0
            else "clasico"
        )

    plan = []
    numero_fotos = 0

    informacion_subtitulos = {
        "metodo": "clasico_con_pausas_existente",
        "alineacion_palabra_a_palabra": False
    }

    real = modo

    if modo == "cientifico":

        try:

            (
                plan,
                numero_fotos,
                informacion_subtitulos
            ) = montar_cientifico(
                tema,
                guion,
                duracion
            )

        except Exception as error:

            if os.getenv("DN45_IMAGE_FIRST", "0") == "1":
                # Jamás entregar tarjetas en lugar de fotografías.
                raise RuntimeError(
                    "DN-45: banco fotográfico insuficiente o render fallido; "
                    "se bloquea la publicación privada"
                ) from error

            print(
                "Aviso: montaje científico falló; "
                "se utiliza el formato clásico:",
                error,
                flush=True
            )

            montar_clasico()

            real = "clasico_respaldo"

    else:

        montar_clasico()

    validar_video_final(
        duracion
    )

    INFORME.write_text(
        json.dumps(
            {
                "canal": "dato_nebular",
                "formato": real,
                "tema": tema,
                "imagenes_externas": (
                    numero_fotos
                    if real == "cientifico"
                    else None
                ),
                "subtitulos_fase25": (
                    informacion_subtitulos
                ),
                "escenas": [
                    {
                        k: v
                        for k, v in escena.items()
                        if k != "cache"
                    }
                    for escena in plan
                ],
                "fecha_utc": datetime.now(
                    timezone.utc
                ).isoformat()
            },
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        "Short generado:",
        VIDEO,
        "| formato:",
        real,
        "| fotografías:",
        numero_fotos,
        flush=True
    )


if __name__ == "__main__":
    main()
