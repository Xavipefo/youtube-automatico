"""Dato Nebular · Fase 21: escenas por fragmentos del guion.

Solo afecta al formato científico de Shorts. Conserva el formato clásico,
los subtítulos, la narración y el proceso posterior de clips/animaciones.
No publica vídeos ni modifica Alerta Binaria.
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
import wave
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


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
    "DatoNebular/21.0 (divulgacion cientifica; Wikimedia Commons)"
)


# ==========================================================
# CONCEPTOS CIENTÍFICOS
# ==========================================================

TEMAS_VISUALES = [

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
    ),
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
# TEXTO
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
# TIPOGRAFÍA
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
    d,
    texto,
    tipo,
    ancho,
    max_lineas=None
):

    filas = []
    actual = ""

    for palabra in texto.split():

        nuevo = f"{actual} {palabra}".strip()

        if (
            actual
            and d.textbbox(
                (0, 0),
                nuevo,
                font=tipo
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
            and d.textbbox(
                (0, 0),
                ultima + "…",
                font=tipo
            )[2] > ancho
        ):

            ultima = (
                ultima.rsplit(" ", 1)[0]
                if " " in ultima
                else ultima[:-1]
            )

        filas[-1] = ultima.rstrip() + "…"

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
# LICENCIAS
# ==========================================================

def licencia_tipo(texto):

    k = normalizar(texto).replace(
        " ",
        ""
    )

    if (
        k.startswith("cc0")
        or k in (
            "publicdomain",
            "pd",
            "pdold",
            "pdus"
        )
    ):
        return "libre"

    if (
        k.startswith("ccby")
        and not any(
            x in k
            for x in ("sa", "nd", "nc")
        )
    ):
        return "atribucion"

    return None


# ==========================================================
# DESCARGAR ARCHIVOS
# ==========================================================

def descargar(
    url,
    limite=7_000_000
):

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": AGENTE
        }
    )

    with urllib.request.urlopen(
        req,
        timeout=14
    ) as r:

        if not r.geturl().startswith(
            "https://upload.wikimedia.org/"
        ):

            raise ValueError(
                "Redirección de archivo no permitida"
            )

        datos = r.read(
            limite + 1
        )

    if len(datos) > limite:

        raise ValueError(
            "Archivo demasiado grande"
        )

    return datos


# ==========================================================
# BUSCAR FOTOGRAFÍAS
# ==========================================================

def buscar_foto(
    consulta,
    pistas,
    fuentes_usadas
):

    parametros = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": (
            "filetype:bitmap " + consulta
        ),
        "gsrlimit": 18,
        "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata",
        "iiurlwidth": 900,
        "format": "json",
        "formatversion": 2
    })

    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + parametros
    )

    try:

        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": AGENTE
            }
        )

        with urllib.request.urlopen(
            req,
            timeout=12
        ) as r:

            datos = json.loads(
                r.read(1_500_000)
            )

    except (
        OSError,
        ValueError,
        TimeoutError
    ) as e:

        print(
            "Commons sin resultados:",
            str(e)[:100],
            flush=True
        )

        return None

    for pagina in datos.get(
        "query",
        {}
    ).get(
        "pages",
        []
    ):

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

        if info.get("mime") not in (
            "image/jpeg",
            "image/png"
        ):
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
                r"\b"
                + re.escape(p)
                + r"\b",
                nombre
            )
            for p in IGNORAR_ARCHIVOS
        ):
            continue

        if not any(
            palabras_contiene(nombre, p)
            for p in pistas
        ):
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

        if fuente_url in fuentes_usadas:
            continue

        if not archivo_url.startswith(
            "https://upload.wikimedia.org/"
        ):
            continue

        meta = info.get(
            "extmetadata",
            {}
        )

        def campo(c):

            return limpiar_html(
                meta.get(
                    c,
                    {}
                ).get(
                    "value",
                    ""
                )
            )

        lic = campo(
            "LicenseShortName"
        )

        tipo_lic = licencia_tipo(
            lic
        )

        autor = campo(
            "Artist"
        )

        lic_url = campo(
            "LicenseUrl"
        )

        if not tipo_lic:
            continue

        if not fuente_url.startswith(
            "https://commons.wikimedia.org/"
        ):
            continue

        if (
            tipo_lic == "atribucion"
            and (
                not autor
                or not lic_url
            )
        ):
            continue

        try:

            with Image.open(
                io.BytesIO(
                    descargar(archivo_url)
                )
            ) as im:

                im = ImageOps.exif_transpose(
                    im
                )

                if min(im.size) < 280:
                    continue

                if (
                    im.width * im.height
                    > 20_000_000
                ):
                    continue

                foto = im.convert(
                    "RGB"
                )

            return foto, {
                "titulo": titulo,
                "autor": (
                    autor or "Wikimedia Commons"
                ),
                "licencia": lic,
                "licencia_url": lic_url,
                "fuente": fuente_url,
                "consulta": consulta
            }

        except (
            OSError,
            ValueError,
            TimeoutError
        ) as e:

            print(
                "Fotografía descartada:",
                str(e)[:100],
                flush=True
            )

    return None


# ==========================================================
# FRAGMENTOS DE LA NARRACIÓN
# ==========================================================

def frases_con_tiempos(
    texto,
    duracion
):

    frases = [
        f.strip()
        for f in re.split(
            r"(?<=[.!?;:])\s+",
            re.sub(
                r"\s+",
                " ",
                texto
            )
        )
        if f.strip()
    ]

    if not frases:
        return []

    pesos = [
        max(
            1,
            len(f.split())
        )
        for f in frases
    ]

    total = sum(
        pesos
    )

    acumulado = 0
    salida = []

    for frase, peso in zip(
        frases,
        pesos
    ):

        inicio = (
            duracion
            * acumulado
            / total
        )

        acumulado += peso

        final = (
            duracion
            * acumulado
            / total
        )

        salida.append((
            inicio,
            final,
            frase
        ))

    return salida


def frase_en_segundo(
    frases,
    t
):

    for inicio, final, frase in frases:

        if inicio <= t < final:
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

    im = Image.new(
        "RGB",
        (W, 590),
        "#081b2d"
    )

    d = ImageDraw.Draw(
        im
    )

    d.rounded_rectangle(
        (25, 24, 515, 564),
        radius=22,
        fill="#102b42",
        outline="#27677f",
        width=2
    )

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

        activo = indice % len(
            pasos
        )

        d.text(
            (270, 67),
            "COMPROBAR UNA IDEA",
            font=fuente(22),
            fill="#e8faff",
            anchor="mm"
        )

        for j, etiqueta in enumerate(
            pasos
        ):

            arriba = (
                112 + j * 92
            )

            color = (
                "#42dbd0"
                if j == activo
                else "#2c5367"
            )

            d.rounded_rectangle(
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

            d.text(
                (
                    96,
                    arriba + 34
                ),
                str(j + 1),
                font=fuente(23),
                fill=color,
                anchor="mm"
            )

            d.text(
                (
                    165,
                    arriba + 34
                ),
                etiqueta,
                font=fuente(20),
                fill="white",
                anchor="lm"
            )

        d.text(
            (270, 518),
            "ESQUEMA SIMPLIFICADO",
            font=fuente(15),
            fill="#a6dce7",
            anchor="mm"
        )

    else:

        d.text(
            (270, 74),
            "DATO NEBULAR",
            font=fuente(19),
            fill="#75dff4",
            anchor="mm"
        )

        d.ellipse(
            (
                200,
                145,
                340,
                285
            ),
            outline="#42c7e5",
            width=5
        )

        d.ellipse(
            (
                227,
                172,
                313,
                258
            ),
            fill="#1b708c",
            outline="#abeaf4",
            width=3
        )

        d.text(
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
                d,
                resumen,
                fuente(24),
                420,
                4
            )
        ):

            d.text(
                (
                    270,
                    390 + j * 36
                ),
                linea,
                font=fuente(24),
                fill="#f6fdff",
                anchor="mm"
            )

        d.text(
            (270, 544),
            "TEXTO DE LA NARRACIÓN",
            font=fuente(13),
            fill="#93c4d8",
            anchor="mm"
        )

    return im


# ==========================================================
# PREPARAR ESCENA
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
# SUBTÍTULOS
# ==========================================================

def grupos_subtitulos(
    texto,
    duracion
):

    palabras = texto.split()

    grupos = [
        " ".join(
            palabras[i:i + 5]
        )
        for i in range(
            0,
            len(palabras),
            5
        )
    ]

    pesos = [
        sum(
            1 + min(
                len(p),
                10
            ) * 0.09
            for p in g.split()
        )
        for g in grupos
    ]

    total = sum(pesos) or 1
    acumulado = 0
    salida = []

    for grupo, peso in zip(
        grupos,
        pesos
    ):

        comienzo = (
            duracion
            * acumulado
            / total
        )

        acumulado += peso

        salida.append((
            comienzo,
            duracion * acumulado / total,
            grupo
        ))

    return salida


# ==========================================================
# PLANIFICAR ESCENAS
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

    for i in range(
        total
    ):

        inicio = (
            i * TIEMPO_ESCENA
        )

        momento = min(
            duracion - 0.01,
            inicio + TIEMPO_ESCENA * 0.5
        )

        frase = frase_en_segundo(
            frases,
            momento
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
            "inicio": round(
                inicio,
                2
            ),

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
# CRÉDITOS
# ==========================================================

def insertar_creditos(datos):

    if not datos:

        CREDITOS.write_text(
            "Sin imágenes externas nuevas.\n",
            encoding="utf-8"
        )

        return

    lineas = []

    for d in datos:

        lineas.append(
            f"Wikimedia Commons: "
            f"{d['titulo']} — "
            f"{d['autor']} — "
            f"{d['licencia']} — "
            f"{d['licencia_url']} — "
            f"{d['fuente']}"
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
            (original + bloque).encode(
                "utf-8"
            )
        ) <= 4000:

            DESCRIPCION.write_text(
                original + bloque + "\n",
                encoding="utf-8"
            )

        else:

            raise ValueError(
                "No caben los créditos "
                "de las fotografías "
                "en la descripción"
            )


# ==========================================================
# MONTAJE CIENTÍFICO
# ==========================================================

def montar_cientifico(
    tema,
    guion,
    duracion
):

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

    # Máximo tres búsquedas externas.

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
            (descripcion + cred).encode(
                "utf-8"
            )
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

    # Fotografías y tarjetas alternadas.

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

        key = (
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

        cache[key] = [
            preparar_escena(
                imagen,
                p
            )
            for p in range(9)
        ]

        escena["cache"] = key

        escena["tipo"] = (
            "fotografia"
            if foto is not None
            else "tarjeta"
        )

    # Base del vídeo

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

    # Título superior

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
            (
                270,
                65 + 25 * i
            ),
            linea,
            font=tipo_titulo,
            fill="white",
            anchor="mm"
        )

    dibujo.rectangle(
        (0, 710, W, 712),
        fill="#17445b"
    )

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

    subt = grupos_subtitulos(
        guion,
        duracion
    )

    # FFmpeg

    cmd = [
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
        cmd,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    try:

        sub = 0

        for n in range(
            math.ceil(duracion * FPS)
        ):

            t = n / FPS

            e = plan[
                min(
                    len(plan) - 1,
                    int(t / TIEMPO_ESCENA)
                )
            ]

            frames = cache[
                e["cache"]
            ]

            fase = (
                t - e["inicio"]
            ) / TIEMPO_ESCENA

            idx = max(
                0,
                min(
                    8,
                    int(fase * 9)
                )
            )

            frame = base.copy()

            frame.paste(
                frames[idx],
                (0, 120)
            )

            # Subtítulos

            while (
                sub + 1 < len(subt)
                and t >= subt[sub][1]
            ):
                sub += 1

            texto_sub = subt[sub][2]

            d = ImageDraw.Draw(
                frame
            )

            tam = 26

            lineas = envolver(
                d,
                texto_sub,
                fuente(tam),
                436
            )

            if len(lineas) > 3:

                tam = 21

                lineas = envolver(
                    d,
                    texto_sub,
                    fuente(tam),
                    445,
                    3
                )

            y = (
                799
                - (
                    (len(lineas) - 1)
                    * 31
                ) // 2
            )

            for linea in lineas:

                d.text(
                    (270, y),
                    linea,
                    font=fuente(tam),
                    fill="white",
                    anchor="mm",
                    stroke_width=2,
                    stroke_fill="#06111f"
                )

                y += 31

            # Barra de progreso

            d.rounded_rectangle(
                (38, 927, 502, 934),
                radius=3,
                fill="#1a374a"
            )

            prog = max(
                1,
                round(
                    464
                    * t
                    / max(duracion, 0.1)
                )
            )

            d.rounded_rectangle(
                (
                    38,
                    927,
                    min(
                        502,
                        38 + prog
                    ),
                    934
                ),
                radius=3,
                fill="#65e3ff"
            )

            proceso.stdin.write(
                frame.tobytes()
            )

        proceso.stdin.close()

        err = proceso.stderr.read().decode(
            "utf-8",
            "replace"
        )

        codigo = proceso.wait(
            timeout=70
        )

        if codigo:

            raise RuntimeError(
                "FFmpeg no pudo montar el Short: "
                + err[-550:]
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

    return plan, len(creditos)


# ==========================================================
# FORMATO CLÁSICO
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
# VALIDAR MP4 FINAL
# ==========================================================

def validar_video_final(
    duracion
):

    if (
        not VIDEO.is_file()
        or VIDEO.stat().st_size < 20_000
    ):

        raise RuntimeError(
            "No se ha generado un MP4 completo"
        )

    res = subprocess.run(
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
        res.stdout
    )

    streams = datos.get(
        "streams",
        []
    )

    video = next(
        (
            p for p in streams
            if p.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            p for p in streams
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
# MAIN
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
    num_fotos = 0
    real = modo

    if modo == "cientifico":

        try:

            plan, num_fotos = montar_cientifico(
                tema,
                guion,
                duracion
            )

        except Exception as error:

            print(
                "Aviso: montaje científico falló; "
                "se usa formato clásico:",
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
                    num_fotos
                    if real == "cientifico"
                    else None
                ),

                "escenas": [
                    {
                        k: v
                        for k, v in e.items()
                        if k != "cache"
                    }
                    for e in plan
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
        "| formato",
        real,
        "| fotos",
        num_fotos,
        flush=True
    )


if __name__ == "__main__":
    main()
