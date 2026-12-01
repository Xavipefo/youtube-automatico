"""
Presentacion privada de documentales de Dato Nebular.

Genera titulo, alternativas, descripcion con capitulos y
atribuciones, y tres miniaturas.

No publica ni modifica Shorts o historiales.

Requiere pillow.
Se ejecuta despues de generar_video_largo.py.
"""

import hashlib
import json
import math
import os
import random
import re

from datetime import datetime, timezone
from pathlib import Path

from PIL import (
    Image,
    ImageDraw,
    ImageEnhance,
    ImageFilter,
    ImageFont,
    ImageOps,
)

# ==========================================
# CONFIGURACION GENERAL
# ==========================================

RAIZ = Path(__file__).resolve().parent

CARPETA = (
    RAIZ
    / "videos_largos"
    / "trabajo"
)

ANCHO = 1280
ALTO = 720

LIMITE_DESCRIPCION = 5000

LIMITE_MINIATURA = 2 * 1024 * 1024

# ==========================================
# IDEAS PARA TITULOS Y MINIATURAS
# ==========================================

IDEAS = {

    "las-lagrimas": {
        "titulos": ["Las lágrimas: por qué lloramos", "La ciencia de las lágrimas humanas", "Qué revela una lágrima sobre nuestro cuerpo"],
        "miniaturas": ["¿POR QUÉ LLORAMOS?", "ANATOMÍA DE UNA LÁGRIMA", "LÁGRIMAS Y EMOCIONES"],
        "resumen": "La ciencia de las lágrimas y sus funciones en el organismo.",
    },
    "geometria-universo": {
        "titulos": ["La geometría del universo", "¿Qué forma tiene el universo?", "La curvatura del espacio explicada"],
        "miniaturas": ["¿QUÉ FORMA TIENE?", "GEOMETRÍA DEL UNIVERSO", "EL ESPACIO SE CURVA"],
        "resumen": "Una exploración de la geometría y la curvatura del universo.",
    },
    "agujeros-negros": {

        "titulos": [
            "Agujeros negros: lo que sabemos y lo que aún ignoramos",
            "Cómo sabemos que existen los agujeros negros",
            "Agujeros negros: las preguntas que desafían a la física",
        ],

        "miniaturas": [
            "¿QUÉ HAY DENTRO?",
            "EL LÍMITE DEL ESPACIO",
            "MISTERIOS REALES",
        ],

        "resumen": (
            "¿Qué podemos observar realmente de un agujero negro? "
            "Descubre cómo los estudiamos, qué nos revelan sus "
            "señales y dónde empiezan las preguntas que la física "
            "todavía investiga."
        ),

    },

    "oceano-profundo": {

        "titulos": [
            "Cómo sobrevive la vida en el océano profundo",
            "El océano profundo: un mundo casi desconocido",
            "La ciencia detrás de la vida en las profundidades",
        ],

        "miniaturas": [
            "VIDA SIN LUZ",
            "BAJO EL OCÉANO",
            "UN MUNDO OCULTO",
        ],

        "resumen": (
            "Descendemos a las profundidades del océano para "
            "entender la presión, la bioluminiscencia y los "
            "ecosistemas que prosperan lejos de la superficie."
        ),

    },

    "memoria-cerebro": {

        "titulos": [
            "Por qué tu memoria puede cambiar lo que recuerdas",
            "Cómo funciona la memoria: lo que revela la neurociencia",
            "Falsos recuerdos: por qué el cerebro reconstruye el pasado",
        ],

        "miniaturas": [
            "¿RECUERDAS BIEN?",
            "TU CEREBRO RECONSTRUYE",
            "RECUERDOS FALSOS",
        ],

        "resumen": (
            "Los recuerdos no funcionan como una grabación. "
            "Exploramos cómo el cerebro aprende, consolida "
            "información y puede reconstruir experiencias "
            "de manera imperfecta."
        ),

    },

    "voyager": {

        "titulos": [
            "Voyager: cómo seguimos comunicándonos con el espacio lejano",
            "Las sondas Voyager y la exploración más allá de los planetas",
            "Cómo funcionan las Voyager tan lejos de la Tierra",
        ],

        "miniaturas": [
            "MUY LEJOS DE CASA",
            "EL VIAJE CONTINÚA",
            "¿CÓMO NOS ESCUCHA?",
        ],

        "resumen": (
            "La historia científica de las sondas Voyager: "
            "sus encuentros con los planetas, sus comunicaciones "
            "y los desafíos de explorar regiones cada vez más lejanas."
        ),

    },

    "exoplanetas": {

        "titulos": [
            "Cómo descubrimos planetas alrededor de otras estrellas",
            "Exoplanetas: cómo encontrar mundos que no podemos visitar",
            "Lo que podemos saber de un planeta a años luz",
        ],

        "miniaturas": [
            "OTROS MUNDOS",
            "¿HAY OTRA TIERRA?",
            "PLANETAS INVISIBLES",
        ],

        "resumen": (
            "¿Cómo se descubre un planeta que no podemos visitar? "
            "Explicamos los tránsitos, la velocidad radial y "
            "qué podemos deducir de las atmósferas de otros mundos."
        ),

    },

    "superconductores": {

        "titulos": [
            "Superconductores: qué significa conducir sin resistencia",
            "La física de los superconductores, explicada paso a paso",
            "Por qué los superconductores son tan especiales",
        ],

        "miniaturas": [
            "SIN RESISTENCIA",
            "FÍSICA SORPRENDENTE",
            "IMANES EXTRAORDINARIOS",
        ],

        "resumen": (
            "Una explicación de la superconductividad: "
            "por qué importa la temperatura, cómo interactúa "
            "con los campos magnéticos y dónde se utiliza "
            "en la ciencia."
        ),

    },

    "terremotos": {

        "titulos": [
            "Terremotos: por qué no podemos predecirlos con exactitud",
            "Qué sucede realmente cuando tiembla la Tierra",
            "La ciencia de los terremotos: fallas y ondas sísmicas",
        ],

        "miniaturas": [
            "BAJO NUESTROS PIES",
            "¿SE PUEDE PREDECIR?",
            "LA TIERRA SE MUEVE",
        ],

        "resumen": (
            "¿Por qué tiembla el suelo? Analizamos las fallas, "
            "las ondas sísmicas y lo que la ciencia puede "
            "—y todavía no puede— decir sobre los terremotos."
        ),

    },

    "inteligencia-artificial": {

        "titulos": [
            "Por qué una inteligencia artificial puede equivocarse",
            "Cómo aprende una IA y por qué a veces inventa respuestas",
            "Inteligencia artificial: entender sus errores y límites",
        ],

        "miniaturas": [
            "¿POR QUÉ FALLA?",
            "NO TODO ES VERDAD",
            "ASÍ APRENDE UNA IA",
        ],

        "resumen": (
            "Los modelos de inteligencia artificial aprenden "
            "patrones, pero eso no garantiza respuestas correctas. "
            "Explicamos su entrenamiento, sus errores y las "
            "formas de evaluarlos."
        ),

    },

}


# ==========================================
# LEER JSON
# ==========================================

def leer_json(ruta):

    if not ruta.is_file():

        raise FileNotFoundError(
            f"Falta {ruta}"
        )

    return json.loads(
        ruta.read_text(
            encoding="utf-8"
        )
    )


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
# PREPARAR DATOS DEL DOCUMENTAL
# ==========================================

def preparar_datos():

    tema = leer_json(
        CARPETA / "tema.json"
    )

    tiempo = leer_json(
        CARPETA
        / "audio"
        / "timeline.json"
    )

    visual = leer_json(
        CARPETA / "plan_visual.json"
    )

    video = CARPETA / "documental.mp4"

    if (
        not video.is_file()
        or video.stat().st_size < 1024
    ):

        raise FileNotFoundError(
            "Primero debe existir documental.mp4"
        )

    if (
        not isinstance(tema, dict)
        or not tema.get("id")
        or not tema.get("tema")
    ):

        raise ValueError(
            "tema.json no contiene id y tema"
        )

    if (
        visual.get("canal") != "dato_nebular"
        or visual.get("formato") != "16:9"
    ):

        raise ValueError(
            "El plan visual no corresponde "
            "a Dato Nebular 16:9"
        )

    duracion = float(
        tiempo.get(
            "duracion_total_segundos",
            0
        )
    )

    if not 600 <= duracion <= 900:

        raise ValueError(
            "La narración debe durar "
            "entre 10 y 15 minutos"
        )

    duracion_visual = float(
        visual.get(
            "duracion_total_segundos",
            0
        )
    )

    if abs(
        duracion_visual - duracion
    ) > 0.15:

        raise ValueError(
            "Plan visual y narración "
            "tienen duraciones distintas"
        )

    secciones = tiempo.get(
        "secciones"
    )

    if (
        not isinstance(secciones, list)
        or len(secciones) != 9
    ):

        raise ValueError(
            "Se esperan 9 secciones "
            "del documental"
        )

    tipos = [
        s.get("tipo")
        for s in secciones
    ]

    estructura = (
        ["apertura"]
        + ["capitulo"] * 7
        + ["cierre"]
    )

    if tipos != estructura:

        raise ValueError(
            "Orden de capítulos incorrecto"
        )

    return tema, tiempo, visual


# ==========================================
# GENERAR CAPITULOS DE YOUTUBE
# ==========================================

def capitulos_youtube(tiempo):

    secciones = tiempo["secciones"]

    duracion = float(
        tiempo["duracion_total_segundos"]
    )

    lineas = []
    comienzos = []

    for i, sec in enumerate(
        secciones
    ):

        inicio = float(
            sec["inicio_segundos"]
        )

        if (
            not math.isfinite(inicio)
            or inicio < 0
            or inicio >= duracion
        ):

            raise ValueError(
                "Tiempo de capítulo inválido"
            )

        if (
            i == 0
            and abs(inicio) > 0.10
        ):

            raise ValueError(
                "El primer capítulo debe "
                "comenzar en 00:00"
            )

        if (
            i
            and inicio - comienzos[-1] < 10.0
        ):

            raise ValueError(
                "Hay un capítulo de "
                "menos de 10 segundos"
            )

        titulo = re.sub(
            r"\s+",
            " ",
            str(sec["titulo"])
        ).strip()

        if not titulo:

            raise ValueError(
                "Hay un capítulo sin título"
            )

        minutos, segundos = divmod(
            int(inicio + 0.00001),
            60
        )

        lineas.append(
            f"{minutos:02d}:"
            f"{segundos:02d} "
            f"{titulo}"
        )

        comienzos.append(
            inicio
        )

    if duracion - comienzos[-1] < 10:

        raise ValueError(
            "El capítulo final debe durar "
            "al menos 10 segundos"
        )

    return "\n".join(
        lineas
    )


# ==========================================
# SELECCIONAR TITULOS Y TEXTOS
# ==========================================

def titulos_y_textos(tema):

    idea = IDEAS.get(
        tema["id"]
    )

    if idea:

        return (
            idea["titulos"],
            idea["miniaturas"],
            idea["resumen"]
        )

    # Alternativa para temas futuros.

    base = re.sub(
        r"\s+",
        " ",
        tema["tema"]
    ).strip()

    titulos = [

        base,

        f"La ciencia de {base[:65]}",

        f"{base[:70]} | Documental científico",

    ]

    miniaturas = [

        " ".join(base.split()[:5]).upper(),

        " ".join(base.split()[-5:]).upper() + "?",

        "CIENCIA: " + " ".join(base.split()[:4]).upper(),

    ]

    resumen = (
        "Un documental de Dato Nebular "
        f"sobre {base.lower()}. "
        f"{tema.get('enfoque', '')}"
    )

    return (
        titulos,
        miniaturas,
        resumen
    )


# ==========================================
# VALIDAR TITULOS
# ==========================================

def validar_titulos(titulos):

    salida = []

    for t in titulos:

        t = re.sub(
            r"\s+",
            " ",
            t
        ).strip()

        if (
            len(t) > 100
            or len(t) < 12
            or "<" in t
            or ">" in t
        ):

            raise ValueError(
                "Título fuera de los límites "
                f"de YouTube: {t}"
            )

        if t not in salida:

            salida.append(
                t
            )

    if len(salida) != 3:

        raise ValueError(
            "Deben existir tres "
            "títulos distintos"
        )

    return salida


# ==========================================
# PREPARAR CREDITOS DE FOTOGRAFIAS
# ==========================================

def creditos_fotos(visual):

    fotos = visual.get(
        "fotografias",
        []
    )

    escenas = visual.get(
        "escenas",
        []
    )

    usados = {

        Path(
            e.get("archivo", "")
        ).name

        for e in escenas

        if e.get("origen") == "commons"

    }

    indice = {

        f.get("archivo"): f

        for f in fotos

    }

    faltantes = usados - set(
        indice
    )

    if faltantes:

        raise ValueError(
            "Faltan atribuciones para: "
            + ", ".join(
                sorted(faltantes)
            )
        )

    lineas = []

    for archivo in sorted(
        usados
    ):

        foto = indice[
            archivo
        ]

        titulo = str(
            foto.get("titulo", "")
        ).strip()

        autor = str(
            foto.get("autor", "")
        ).strip()

        licencia = str(
            foto.get("licencia", "")
        ).strip()

        url_licencia = str(
            foto.get("licencia_url", "")
        ).strip()

        fuente = str(
            foto.get("fuente", "")
        ).strip()

        if not all(
            (
                titulo,
                autor,
                licencia,
                url_licencia,
                fuente
            )
        ):

            raise ValueError(
                "Crédito incompleto: "
                + archivo
            )

        if licencia not in {
            "CC0 1.0",
            "CC BY 3.0",
            "CC BY 4.0"
        }:

            raise ValueError(
                "Licencia no permitida: "
                + archivo
            )

        if (
            not fuente.startswith(
                "https://commons.wikimedia.org/"
            )
            or not url_licencia.startswith(
                "https://creativecommons.org/"
            )
        ):

            raise ValueError(
                "Enlace de atribución "
                "no verificable: "
                + archivo
            )

        lineas.append(

            f"{titulo} — {autor} — {licencia}\n"

            f"Fuente: {fuente}\n"

            f"Licencia: {url_licencia}\n"

            "Cambios: recorte, fondo "
            "y movimiento de cámara."

        )

    return lineas


# ==========================================
# GENERAR DESCRIPCION
# ==========================================

def crear_descripcion(
    tema,
    resumen,
    capitulos,
    creditos
):

    secciones = [

        resumen.strip(),

        (
            "En este documental de Dato Nebular "
            "abordamos la ciencia detrás del tema, "
            "con explicaciones, ejemplos y los "
            "límites de lo que conocemos."
        ),

        (
            "¿Te ha resultado interesante? "
            "Suscríbete a Dato Nebular, "
            "deja tu Me gusta y comparte el vídeo."
        ),

        "CAPÍTULOS\n" + capitulos,

    ]

    # ======================================
    # AÑADIR CREDITOS
    # ======================================

    if creditos:

        secciones.append(
            "CRÉDITOS DE IMÁGENES\n\n"
            + "\n\n".join(
                creditos
            )
        )

    else:

        secciones.append(
            "RECURSOS VISUALES\n"
            "Ilustraciones conceptuales "
            "creadas por código "
            "para el documental."
        )

    # ======================================
    # AÑADIR HASHTAGS
    # ======================================

    secciones.append(
        "#DatoNebular #Ciencia #Divulgación"
    )

    descripcion = (
        "\n\n".join(
            secciones
        ).strip() + "\n"
    )

    tamano = len(
        descripcion.encode(
            "utf-8"
        )
    )

    # ======================================
    # COMPROBAR LIMITE DE YOUTUBE
    # ======================================

    if tamano > LIMITE_DESCRIPCION:

        raise ValueError(
            f"Descripción de {tamano} bytes: "
            "supera los 5.000 permitidos. "
            "No se eliminan créditos "
            "obligatorios; revisa la "
            "selección de imágenes."
        )

    if (
        "<" in descripcion
        or ">" in descripcion
    ):

        raise ValueError(
            "La descripción contiene "
            "signos no admitidos por la API"
        )

    return descripcion


# ==========================================
# CARGAR FUENTES
# ==========================================

def fuente(tamano):

    rutas = [

        "/usr/share/fonts/truetype/"
        "dejavu/DejaVuSans-Bold.ttf",

        "/System/Library/Fonts/"
        "Supplemental/Arial Bold.ttf",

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
# GENERAR FONDO CONCEPTUAL
# ==========================================

def fondo_conceptual(
    id_tema,
    variante
):

    """
    Arte propio de respaldo cuando Wikimedia
    no aporta una fotografía adecuada.
    """

    img = Image.new(
        "RGB",
        (ANCHO, ALTO),
        (4, 13, 32)
    )

    d = ImageDraw.Draw(
        img
    )

    # ======================================
    # DEGRADADO
    # ======================================

    for y in range(
        0,
        ALTO,
        3
    ):

        q = y / ALTO

        d.rectangle(
            (
                0, y,
                ANCHO, y + 2
            ),
            fill=(
                int(4 + 8 * q),
                int(16 + 14 * q),
                int(36 + 25 * q)
            )
        )

    seed = int(
        hashlib.sha256(
            f"{id_tema}:{variante}".encode()
        ).hexdigest()[:12],
        16
    )

    rnd = random.Random(
        seed
    )

    # ======================================
    # PARTICULAS
    # ======================================

    for _ in range(165):

        x = rnd.randrange(
            ANCHO
        )

        y = rnd.randrange(
            ALTO
        )

        r = rnd.choice(
            [1, 1, 2]
        )

        d.ellipse(
            (
                x-r, y-r,
                x+r, y+r
            ),
            fill=(80, 150, 185)
        )

    cx = 890
    cy = 348

    # ======================================
    # TEMAS ESPACIALES
    # ======================================

    if id_tema in (
        "agujeros-negros",
        "exoplanetas",
        "voyager"
    ):

        for r in range(
            245,
            80,
            -8
        ):

            d.ellipse(
                (
                    cx-r,
                    cy-r*0.58,
                    cx+r,
                    cy+r*0.58
                ),
                outline=(
                    min(255, 85+245-r),
                    160,
                    230
                ),
                width=3
            )

        if id_tema == "agujeros-negros":

            color = (
                5, 12, 24
            )

        else:

            color = (
                29, 76, 124
            )

        d.ellipse(
            (
                cx-115,
                cy-115,
                cx+115,
                cy+115
            ),
            fill=color
        )

        if id_tema == "voyager":

            d.polygon(
                [
                    (cx-90, cy-80),
                    (cx+75, cy-30),
                    (cx+70, cy+12),
                    (cx-90, cy+40)
                ],
                outline=(
                    213, 232, 245
                ),
                width=6
            )

    # ======================================
    # CEREBRO E INTELIGENCIA ARTIFICIAL
    # ======================================

    elif id_tema in (
        "memoria-cerebro",
        "inteligencia-artificial"
    ):

        nodos = [

            (
                rnd.randrange(
                    665,
                    1190
                ),
                rnd.randrange(
                    115,
                    615
                )
            )

            for _ in range(30)

        ]

        for i, (x, y) in enumerate(
            nodos
        ):

            for xx, yy in nodos[i+1:]:

                distancia = (
                    (x-xx)**2
                    + (y-yy)**2
                )

                if distancia < 150**2:

                    d.line(
                        (
                            x, y,
                            xx, yy
                        ),
                        fill=(
                            54, 131, 180
                        ),
                        width=2
                    )

            d.ellipse(
                (
                    x-7, y-7,
                    x+7, y+7
                ),
                fill=(
                    89, 225, 234
                )
            )

    # ======================================
    # OCEANO PROFUNDO
    # ======================================

    elif id_tema == "oceano-profundo":

        for y in range(
            220,
            740,
            68
        ):

            puntos = [

                (
                    x,
                    int(
                        y
                        + 22 * math.sin(
                            x / 65 + y / 70
                        )
                    )
                )

                for x in range(
                    0,
                    1281,
                    15
                )

            ]

            d.line(
                puntos,
                fill=(
                    25, 126, 155
                ),
                width=3
            )

        for _ in range(12):

            x = rnd.randrange(
                690,
                1160
            )

            y = rnd.randrange(
                130,
                620
            )

            d.ellipse(
                (
                    x-11, y-11,
                    x+11, y+11
                ),
                fill=(
                    44, 185, 216
                )
            )

    # ======================================
    # TERREMOTOS
    # ======================================

    elif id_tema == "terremotos":

        colores = (

            (23, 95, 116),

            (30, 115, 126),

            (65, 123, 134),

            (108, 110, 117),

        )

        for j, col in enumerate(
            colores
        ):

            y = 280 + j * 90

            puntos = [

                (500, y),

                (820, y+50),

                (1020, y-55),

                (1280, y+10),

                (1280, 720),

                (500, 720),

            ]

            d.polygon(
                puntos,
                fill=col
            )

        d.line(
            (
                920, 150,
                825, 285,
                925, 380,
                845, 490,
                970, 580
            ),
            fill=(
                250, 192, 103
            ),
            width=8
        )

    # ======================================
    # SUPERCONDUCTORES Y OTROS TEMAS
    # ======================================

    else:

        for r in range(
            50,
            260,
            23
        ):

            d.ellipse(
                (
                    cx-r,
                    cy-r*.7,
                    cx+r,
                    cy+r*.7
                ),
                outline=(
                    64, 180, 216
                ),
                width=4
            )

        d.rounded_rectangle(
            (
                770, 250,
                1025, 450
            ),
            radius=20,
            outline=(
                224, 235, 252
            ),
            width=7
        )

    return img.filter(
        ImageFilter.GaussianBlur(
            0.5
        )
    )


# ==========================================
# IDENTIFICAR FOTOGRAFIAS DISPONIBLES
# ==========================================

def fuentes_visuales(visual):

    usados = {

        Path(
            e.get("archivo", "")
        ).name

        for e in visual.get(
            "escenas",
            []
        )

        if e.get("origen") == "commons"

    }

    opciones = []

    for f in visual.get(
        "fotografias",
        []
    ):

        nombre = f.get(
            "archivo",
            ""
        )

        ruta = (
            CARPETA
            / "imagenes"
            / nombre
        ).resolve()

        imagenes = (
            CARPETA
            / "imagenes"
        ).resolve()

        if (
            nombre in usados
            and ruta.is_relative_to(
                imagenes
            )
            and ruta.is_file()
        ):

            opciones.append(
                (
                    ruta,
                    nombre
                )
            )

    return opciones


# ==========================================
# DIVIDIR TEXTO DE MINIATURA
# ==========================================

def lineas_texto(
    draw,
    texto,
    letra,
    ancho_maximo
):

    lineas = []

    actual = ""

    for palabra in texto.split():

        propuesta = (
            actual
            + " "
            + palabra
        ).strip()

        ancho = draw.textbbox(
            (0, 0),
            propuesta,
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

            actual = propuesta

    if actual:

        lineas.append(
            actual
        )

    return lineas


# ==========================================
# GENERAR MINIATURA
# ==========================================

def miniatura(
    tema,
    texto,
    variante,
    visual
):

    fotos = fuentes_visuales(
        visual
    )

    es_foto = bool(
        fotos
    )

    origen = None

    # ======================================
    # FONDO FOTOGRAFICO
    # ======================================

    if es_foto:

        origen, nombre = fotos[
            (variante - 1) % len(fotos)
        ]

        with Image.open(
            origen
        ) as im:

            fondo = ImageOps.fit(
                ImageOps.exif_transpose(
                    im
                ).convert("RGB"),
                (ANCHO, ALTO),
                method=Image.Resampling.LANCZOS
            )

        fondo = ImageEnhance.Contrast(
            fondo
        ).enhance(
            1.12
        )

    # ======================================
    # FONDO CONCEPTUAL PROPIO
    # ======================================

    else:

        fondo = fondo_conceptual(
            tema["id"],
            variante
        )

    # ======================================
    # OSCURECER AREA DEL TEXTO
    # ======================================

    oscuridad = Image.new(
        "RGB",
        (ANCHO, ALTO),
        (2, 10, 24)
    )

    # ======================================
    # DISEÑO 1: TEXTO A LA IZQUIERDA
    # ======================================

    if variante == 1:

        xs = [

            int(
                237 * (
                    1 - x / ANCHO
                ) ** 0.66
            )

            for x in range(
                ANCHO
            )

        ]

        mascara = Image.new(
            "L",
            (ANCHO, 1)
        )

        mascara.putdata(
            xs
        )

        mascara = mascara.resize(
            (ANCHO, ALTO)
        )

        x0 = 78
        y0 = 262
        disponible = 690

    # ======================================
    # DISEÑO 2: TEXTO A LA DERECHA
    # ======================================

    elif variante == 2:

        xs = [

            int(
                237 * (
                    x / ANCHO
                ) ** 0.65
            )

            for x in range(
                ANCHO
            )

        ]

        mascara = Image.new(
            "L",
            (ANCHO, 1)
        )

        mascara.putdata(
            xs
        )

        mascara = mascara.resize(
            (ANCHO, ALTO)
        )

        x0 = 590
        y0 = 262
        disponible = 620

    # ======================================
    # DISEÑO 3: TEXTO INFERIOR
    # ======================================

    else:

        ys = [

            int(
                218 * (
                    y / ALTO
                ) ** 1.30
            )

            for y in range(
                ALTO
            )

        ]

        mascara = Image.new(
            "L",
            (1, ALTO)
        )

        mascara.putdata(
            ys
        )

        mascara = mascara.resize(
            (ANCHO, ALTO)
        )

        x0 = 90
        y0 = 415
        disponible = 1100

    fondo = Image.composite(
        oscuridad,
        fondo,
        mascara
    )

    draw = ImageDraw.Draw(
        fondo
    )

    # ======================================
    # COLOR DE CADA VARIANTE
    # ======================================

    colores = [

        (85, 226, 235),

        (255, 193, 87),

        (143, 220, 186),

    ]

    acento = colores[
        variante - 1
    ]

    # ======================================
    # IDENTIDAD DEL CANAL
    # ======================================

    draw.rounded_rectangle(
        (
            72, 55,
            345, 112
        ),
        radius=16,
        fill=(
            6, 20, 36
        ),
        outline=acento,
        width=2
    )

    draw.text(
        (91, 69),
        "DATO NEBULAR",
        font=fuente(27),
        fill=(
            241, 247, 255
        )
    )

    # ======================================
    # AJUSTAR TAMAÑO DE TITULO
    # ======================================

    for tamano in range(
        82,
        39,
        -2
    ):

        letra = fuente(
            tamano
        )

        lineas = lineas_texto(
            draw,
            texto,
            letra,
            disponible
        )

        alto = len(lineas) * (
            tamano + 13
        )

        limite_alto = (
            250
            if variante == 3
            else 285
        )

        if (
            len(lineas) <= 3
            and alto <= limite_alto
        ):

            break

    else:

        raise ValueError(
            "El texto de la miniatura "
            "es demasiado largo"
        )

    # ======================================
    # ESCRIBIR TEXTO CON SOMBRA
    # ======================================

    for linea in lineas:

        draw.text(
            (
                x0 + 3,
                y0 + 4
            ),
            linea,
            font=letra,
            fill=(
                0, 0, 0
            ),
            stroke_width=2,
            stroke_fill=(
                0, 0, 0
            )
        )

        draw.text(
            (
                x0,
                y0
            ),
            linea,
            font=letra,
            fill=(
                255, 255, 255
            ),
            stroke_width=1,
            stroke_fill=(
                14, 25, 40
            )
        )

        y0 += (
            tamano + 13
        )

    # ======================================
    # LINEA DECORATIVA
    # ======================================

    draw.rectangle(
        (
            x0,
            min(
                ALTO - 70,
                y0 + 4
            ),
            x0 + 130,
            min(
                ALTO - 63,
                y0 + 11
            )
        ),
        fill=acento
    )

    # ======================================
    # TEXTO INFERIOR
    # ======================================

    draw.text(
        (86, 655),
        "DOCUMENTAL CIENTÍFICO",
        font=fuente(19),
        fill=(
            223, 233, 239
        )
    )

    if not es_foto:

        draw.text(
            (
                ANCHO - 282,
                663
            ),
            "ARTE CONCEPTUAL",
            font=fuente(14),
            fill=(
                195, 218, 228
            )
        )

    fuente_imagen = (
        str(
            origen.relative_to(
                RAIZ
            )
        )
        if origen
        else None
    )

    return (
        fondo,
        fuente_imagen
    )


# ==========================================
# GUARDAR MINIATURA
# ==========================================

def guardar_miniatura(
    img,
    destino
):

    for calidad in (
        91,
        84,
        76,
        68
    ):

        img.save(
            destino,
            "JPEG",
            quality=calidad,
            optimize=True,
            subsampling=0
        )

        if (
            destino.stat().st_size
            < LIMITE_MINIATURA
        ):

            break

    else:

        raise ValueError(
            "La miniatura supera 2 MB"
        )

    with Image.open(
        destino
    ) as verificacion:

        if verificacion.size != (
            ANCHO,
            ALTO
        ):

            raise RuntimeError(
                "Miniatura generada "
                "con tamaño incorrecto"
            )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    # ======================================
    # LEER DATOS
    # ======================================

    tema, tiempo, visual = (
        preparar_datos()
    )

    # ======================================
    # GENERAR PROPUESTAS
    # ======================================

    titulos, frases, resumen = (
        titulos_y_textos(
            tema
        )
    )

    titulos = validar_titulos(
        titulos
    )

    # ======================================
    # GENERAR CAPITULOS
    # ======================================

    capitulos = capitulos_youtube(
        tiempo
    )

    # ======================================
    # GENERAR CREDITOS
    # ======================================

    creditos = creditos_fotos(
        visual
    )

    # ======================================
    # GENERAR DESCRIPCION
    # ======================================

    descripcion = crear_descripcion(
        tema,
        resumen,
        capitulos,
        creditos
    )

    # ======================================
    # GENERAR TRES MINIATURAS
    # ======================================

    fuentes = []

    miniaturas = []

    for variante in (
        1,
        2,
        3
    ):

        imagen, fuente_visual = miniatura(
            tema,
            frases[variante - 1],
            variante,
            visual
        )

        if variante == 1:

            archivo = (
                "miniatura.jpg"
            )

        else:

            archivo = (
                f"miniatura_alternativa_{variante}.jpg"
            )

        guardar_miniatura(
            imagen,
            CARPETA / archivo
        )

        miniaturas.append(
            archivo
        )

        fuentes.append(
            fuente_visual
            or "arte_conceptual_propio"
        )

    # ======================================
    # GUARDAR TITULO PRINCIPAL
    # ======================================

    (
        CARPETA / "titulo.txt"
    ).write_text(
        titulos[0] + "\n",
        encoding="utf-8"
    )

    # ======================================
    # GUARDAR TITULOS ALTERNATIVOS
    # ======================================

    alternativas = "\n".join(

        f"{i}. {t}"

        for i, t in enumerate(
            titulos,
            1
        )

    ) + "\n"

    (
        CARPETA / "titulos_alternativos.txt"
    ).write_text(
        alternativas,
        encoding="utf-8"
    )

    # ======================================
    # GUARDAR DESCRIPCION
    # ======================================

    (
        CARPETA / "descripcion.txt"
    ).write_text(
        descripcion,
        encoding="utf-8"
    )

    # ======================================
    # GUARDAR CAPITULOS
    # ======================================

    (
        CARPETA / "capitulos_youtube.txt"
    ).write_text(
        capitulos + "\n",
        encoding="utf-8"
    )

    # ======================================
    # CREAR REPORTE DE PRESENTACION
    # ======================================

    reporte = {

        "canal": "dato_nebular",

        "formato": "documental_largo",

        "tema_id": tema["id"],

        "titulo_principal": titulos[0],

        "titulos_alternativos": titulos[1:],

        "miniaturas": miniaturas,

        "fuentes_miniaturas": fuentes,

        "descripcion_bytes": len(
            descripcion.encode(
                "utf-8"
            )
        ),

        "fotografias_con_creditos": len(
            creditos
        ),

        "privacidad_prevista": "private",

        "publicado": False,

        "revision_manual_obligatoria": True,

        "creado_utc": (
            datetime.now(
                timezone.utc
            ).isoformat()
        ),

    }

    guardar_json(
        CARPETA / "presentacion.json",
        reporte
    )

    # ======================================
    # ACTUALIZAR CONTROL DE CALIDAD
    # ======================================

    control_ruta = (
        CARPETA
        / "control_calidad.json"
    )

    if control_ruta.is_file():

        control = leer_json(
            control_ruta
        )

    else:

        control = {}

    if not isinstance(
        control,
        dict
    ):

        raise ValueError(
            "control_calidad.json "
            "debe ser un objeto JSON"
        )

    control.update({

        "presentacion_generada": True,

        "revision_manual_obligatoria": True,

        "estado": (
            "presentacion_lista_pendiente_"
            "subida_privada_y_revision"
        ),

    })

    guardar_json(
        control_ruta,
        control
    )

    # ======================================
    # GENERAR INSTRUCCIONES DE REVISION
    # ======================================

    texto_revision = (

        "REVISIÓN ANTES DE HACER PÚBLICO "
        "EL DOCUMENTAL\n"

        "1. Comprueba la exactitud científica "
        "y la sincronización del vídeo.\n"

        "2. Compara las tres miniaturas en "
        "tamaño pequeño y elige la más clara.\n"

        "3. Revisa los tres títulos: deben "
        "describir realmente el contenido.\n"

        "4. Revisa los capítulos y todos los "
        "créditos de las imágenes.\n"

        "5. En YouTube Studio, añade los "
        "elementos interactivos en los "
        "últimos 20 segundos.\n"

        "6. Mantén el vídeo PRIVADO hasta "
        "terminar la revisión manual.\n"

    )

    (
        CARPETA / "revision_manual.txt"
    ).write_text(
        texto_revision,
        encoding="utf-8"
    )

    # ======================================
    # RESULTADO FINAL
    # ======================================

    print(
        "PRESENTACIÓN LISTA. "
        "Título principal:",
        titulos[0],
        flush=True
    )

    print(
        "Miniaturas:",
        ", ".join(miniaturas),
        flush=True
    )

    print(
        "Descripción:",
        reporte["descripcion_bytes"],
        "bytes; créditos:",
        len(creditos),
        flush=True
    )

    print(
        "NO se ha subido ni publicado "
        "ningún vídeo.",
        flush=True
    )


if __name__ == "__main__":
    main()
