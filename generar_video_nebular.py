"""Fase 5: compara formato clasico con formato cientifico de Dato Nebular.

No cambia generar_video.py ni afecta al canal Alerta Binaria.
Requisitos: Pillow, ffmpeg, una narracion WAV y archivos del guion.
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


# ==========================================
# CONFIGURACION GENERAL
# ==========================================

BASE = Path(__file__).resolve().parent

SALIDA = BASE / "videos" / "short.mp4"
CREDITOS = BASE / "videos" / "creditos.txt"
INFORME = BASE / "videos" / "formato_nebular.json"

GUION = BASE / "guiones" / "guion.txt"
TEMA = BASE / "guiones" / "tema_actual.txt"
AUDIO = BASE / "audio" / "narracion.wav"

HISTORIAL = (
    BASE
    / "canales"
    / "dato_nebular"
    / "historial_temas.json"
)

ANCHO = 540
ALTO = 960
FPS = 24

CAMBIO = 4.5

USUARIO = (
    "DatoNebular/5.0 "
    "(proyecto educativo; consulta Wikimedia Commons)"
)


# ==========================================
# CATEGORIAS VISUALES
# ==========================================

BUSQUEDAS = [

    (
        "agujero negro",
        "black hole astronomy",
        "black hole|m87"
    ),

    (
        "galaxia",
        "spiral galaxy astronomy",
        "galaxy|andromeda"
    ),

    (
        "via lactea",
        "Milky Way galaxy",
        "milky way"
    ),

    (
        "nebulosa",
        "nebula astronomy",
        "nebula"
    ),

    (
        "exoplaneta",
        "exoplanet astronomy",
        "exoplanet"
    ),

    (
        "jupiter",
        "planet Jupiter",
        "jupiter"
    ),

    (
        "saturno",
        "planet Saturn",
        "saturn"
    ),

    (
        "marte",
        "planet Mars",
        "mars planet|planet mars"
    ),

    (
        "luna",
        "lunar surface moon",
        "moon|lunar"
    ),

    (
        "sol",
        "solar photosphere sun",
        "sun|solar"
    ),

    (
        "estrella",
        "stars astronomy",
        "stars|star field"
    ),

    (
        "cometa",
        "comet astronomy",
        "comet"
    ),

    (
        "asteroide",
        "asteroid astronomy",
        "asteroid"
    ),

    (
        "telescopio",
        "astronomical telescope",
        "telescope"
    ),

    (
        "gravedad",
        "gravity physics",
        "gravity"
    ),

    (
        "magnet",
        "magnetic field lines",
        "magnetic field|magnet"
    ),

    (
        "rayo x",
        "x-ray radiograph",
        "x-ray|radiograph"
    ),

    (
        "cerebro",
        "human brain anatomy",
        "brain"
    ),

    (
        "neurona",
        "neuron microscopy",
        "neuron"
    ),

    (
        "corazon",
        "human heart anatomy",
        "heart anatomy|human heart"
    ),

    (
        "pulmon",
        "human lungs anatomy",
        "lung"
    ),

    (
        "ojo",
        "human eye iris",
        "eye iris|human eye"
    ),

    (
        "adn",
        "DNA double helix",
        "dna|double helix"
    ),

    (
        "bacteria",
        "bacteria microscope",
        "bacteria"
    ),

    (
        "virus",
        "virus electron micrograph",
        "virus|virion"
    ),

    (
        "celula",
        "animal cell microscopy",
        "cell microscopy|animal cell"
    ),

    (
        "volcan",
        "volcano eruption",
        "volcano|volcanic"
    ),

    (
        "terremoto",
        "earthquake fault geology",
        "earthquake|fault"
    ),

    (
        "tornado",
        "tornado weather",
        "tornado"
    ),

    (
        "huracan",
        "hurricane satellite view",
        "hurricane"
    ),

    (
        "aurora",
        "aurora borealis",
        "aurora|northern lights"
    ),

    (
        "oceano",
        "ocean sea underwater",
        "ocean|underwater"
    ),

    (
        "coral",
        "coral reef",
        "coral reef|coral"
    ),

    (
        "pulpo",
        "octopus underwater",
        "octopus"
    ),

    (
        "tiburon",
        "shark underwater",
        "shark"
    ),

    (
        "medusa",
        "jellyfish underwater",
        "jellyfish"
    ),

    (
        "hormiga",
        "ant insect macro",
        "ant insect|ants"
    ),

    (
        "abeja",
        "bee pollination",
        "bee|pollination"
    ),

    (
        "camaleon",
        "chameleon reptile",
        "chameleon"
    ),

    (
        "tardigrado",
        "tardigrade microscope",
        "tardigrade"
    ),

    (
        "glaciar",
        "glacier ice",
        "glacier"
    ),

    (
        "fosil",
        "fossil paleontology",
        "fossil"
    ),

    (
        "robot",
        "industrial robot arm",
        "robot arm|industrial robot"
    ),

    (
        "microprocesador",
        "microprocessor chip",
        "microprocessor|computer chip"
    ),

]


# ==========================================
# IMAGENES PROHIBIDAS
# ==========================================

PROHIBIDAS = (
    "logo",
    "flag",
    "coat of arms",
    "badge",
    "football",
    "soccer",
    "book cover",
    "poster",
    "mascot",
    "advertisement",
    "album cover",
)


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(valor):

    valor = unicodedata.normalize(
        "NFD",
        str(valor).casefold()
    )

    valor = "".join(
        c
        for c in valor
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        valor
    ).strip()


# ==========================================
# LIMPIAR HTML
# ==========================================

def limpiar_html(valor):

    return re.sub(
        r"\s+",
        " ",
        html.unescape(
            re.sub(
                r"<[^>]*>",
                " ",
                valor or ""
            )
        )
    ).strip()


# ==========================================
# CARGAR FUENTES
# ==========================================

def fuentes(tamano):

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

def lineas(
    texto,
    dibujo,
    font,
    max_ancho
):

    resultado = []
    actual = ""

    for palabra in texto.split():

        prueba = (
            f"{actual} {palabra}"
        ).strip()

        if (
            actual
            and dibujo.textbbox(
                (0, 0),
                prueba,
                font=font
            )[2] > max_ancho
        ):

            resultado.append(actual)
            actual = palabra

        else:

            actual = prueba

    if actual:
        resultado.append(actual)

    return resultado


# ==========================================
# DESCARGAR ARCHIVOS
# ==========================================

def descargar(
    url,
    max_bytes=7_000_000
):

    solicitud = urllib.request.Request(
        url,
        headers={
            "User-Agent": USUARIO,
            "Accept": "application/json,image/*"
        }
    )

    with urllib.request.urlopen(
        solicitud,
        timeout=12
    ) as respuesta:

        contenido = respuesta.read(
            max_bytes + 1
        )

    if len(contenido) > max_bytes:

        raise ValueError(
            "Imagen o respuesta demasiado grande"
        )

    return contenido


# ==========================================
# IDENTIFICAR CONCEPTO VISUAL
# ==========================================

def criterio_imagen(tema):

    normal = (
        f" {normalizar(tema)} "
    )

    opciones = [
        busqueda
        for busqueda in BUSQUEDAS
        if f" {busqueda[0]} " in normal
    ]

    if not opciones:
        return None

    return max(
        opciones,
        key=lambda x: len(x[0])
    )


# ==========================================
# COMPROBAR LICENCIA
# ==========================================

def licencia_permitida(etiqueta):

    identificador = normalizar(
        etiqueta
    ).replace(
        " ",
        ""
    )

    permitida = (
        identificador.startswith("cc0")
        or identificador.startswith("ccby")
        or identificador.startswith("publicdomain")
        or identificador.startswith("pdold")
        or identificador.startswith("pdus")
        or identificador == "pd"
    )

    restringida = any(
        palabra in identificador
        for palabra in ("nc", "nd")
    )

    return (
        permitida
        and not restringida
    )


# ==========================================
# BUSCAR FOTOGRAFIAS RELEVANTES
# ==========================================

def fotos_wikimedia(tema):

    seleccion = criterio_imagen(
        tema
    )

    if not seleccion:

        print(
            "Tema sin imagen identificable; "
            "se usara tarjeta cientifica.",
            flush=True
        )

        return [], []

    _, consulta, evidencias = seleccion

    parametros = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {consulta}",
        "gsrnamespace": 6,
        "gsrlimit": 35,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime",
        "iiurlwidth": 1000,
        "format": "json",
        "formatversion": 2,
    }

    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode(parametros)
    )

    print(
        "Buscando imagenes:",
        consulta,
        flush=True
    )

    try:

        datos = json.loads(
            descargar(
                url,
                2_000_000
            ).decode("utf-8")
        )

    except (
        OSError,
        ValueError,
        TimeoutError
    ) as error:

        print(
            "Wikimedia no disponible:",
            error,
            flush=True
        )

        return [], []

    imagenes = []
    creditos = []

    pistas = [
        normalizar(v)
        for v in evidencias.split("|")
    ]

    for pagina in datos.get(
        "query", {}
    ).get("pages", []):

        if len(imagenes) >= 5:
            break

        info = next(
            iter(
                pagina.get(
                    "imageinfo", []
                )
            ),
            None
        )

        if not info:
            continue

        if info.get("mime") not in (
            "image/jpeg",
            "image/png",
            "image/webp"
        ):
            continue

        titulo = pagina.get(
            "title",
            ""
        )

        nombre = normalizar(
            urllib.parse.unquote(
                titulo.replace(
                    "_",
                    " "
                )
            )
        )

        # Comprobar relacion con el tema.

        if not any(
            pista in nombre
            for pista in pistas
        ):
            continue

        # Bloquear archivos irrelevantes.

        if any(
            prohibida in nombre
            for prohibida in PROHIBIDAS
        ):
            continue

        metadata = info.get(
            "extmetadata", {}
        )

        licencia = limpiar_html(
            metadata.get(
                "LicenseShortName", {}
            ).get("value", "")
        )

        if not licencia_permitida(
            licencia
        ):
            continue

        url_imagen = (
            info.get("thumburl")
            or info.get("url")
        )

        if not url_imagen:
            continue

        try:

            imagen = Image.open(
                io.BytesIO(
                    descargar(url_imagen)
                )
            )

            imagen = ImageOps.exif_transpose(
                imagen
            )

            imagen.load()

            if min(imagen.size) < 250:
                continue

            imagenes.append(
                imagen.convert("RGB")
            )

            creditos.append({
                "archivo": titulo,

                "autor": limpiar_html(
                    metadata.get(
                        "Artist", {}
                    ).get("value", "")
                ) or "No indicado",

                "licencia": licencia,

                "licencia_url": limpiar_html(
                    metadata.get(
                        "LicenseUrl", {}
                    ).get("value", "")
                ),

                "fuente": info.get(
                    "descriptionurl",
                    ""
                ),
            })

        except (
            OSError,
            ValueError,
            TimeoutError
        ) as error:

            print(
                "Imagen descartada:",
                error,
                flush=True
            )

    print(
        "Imagenes relevantes descargadas:",
        len(imagenes),
        flush=True
    )

    return imagenes, creditos


# ==========================================
# CREAR TARJETA CIENTIFICA
# ==========================================

def tarjeta(tema):

    imagen = Image.new(
        "RGB",
        (ANCHO, 590),
        "#0B172B"
    )

    d = ImageDraw.Draw(
        imagen
    )

    # Fondo decorativo.

    for radio in (
        90,
        155,
        225,
        295
    ):

        d.ellipse(
            (
                270 - radio,
                295 - radio,
                270 + radio,
                295 + radio
            ),
            outline="#193B55",
            width=2
        )

    d.ellipse(
        (230, 255, 310, 335),
        fill="#1E7596",
        outline="#8AE8FF",
        width=3
    )

    d.text(
        (270, 100),
        "CIENCIA EN 60 SEGUNDOS",
        font=fuentes(19),
        fill="#89DEEF",
        anchor="mm"
    )

    titulo_font = fuentes(28)

    filas = lineas(
        tema,
        d,
        titulo_font,
        430
    )[:5]

    y = (
        380
        - len(filas) * 19
    )

    for fila in filas:

        d.text(
            (270, y),
            fila,
            fill="white",
            font=titulo_font,
            anchor="mt"
        )

        y += 40

    return imagen


# ==========================================
# PREPARAR ESCENA CIENTIFICA
# ==========================================

def crear_escena(
    imagen,
    tema,
    paso
):

    # Fondo desenfocado.

    fondo = ImageOps.fit(
        imagen,
        (ANCHO, 590),
        method=Image.Resampling.BILINEAR
    )

    fondo = fondo.filter(
        ImageFilter.GaussianBlur(15)
    )

    sombra = Image.new(
        "RGB",
        fondo.size,
        "#08101E"
    )

    fondo = Image.blend(
        fondo,
        sombra,
        0.38
    )

    # Mostrar fotografia sin recortar.

    foto = ImageOps.contain(
        imagen,
        (ANCHO - 30, 560),
        Image.Resampling.LANCZOS
    )

    x = (
        ANCHO - foto.width
    ) // 2

    y = (
        590 - foto.height
    ) // 2

    # Movimiento suave.

    x += round(
        (paso - 4)
        * min(
            2,
            max(
                0,
                (ANCHO - foto.width) // 10
            )
        )
    )

    fondo.paste(
        foto,
        (x, y)
    )

    d = ImageDraw.Draw(
        fondo,
        "RGBA"
    )

    d.rectangle(
        (0, 0, ANCHO, 65),
        fill=(4, 11, 24, 125)
    )

    d.rectangle(
        (0, 525, ANCHO, 590),
        fill=(4, 11, 24, 145)
    )

    return fondo


# ==========================================
# PREPARAR SUBTITULOS
# ==========================================

def subtitulos(
    texto,
    duracion
):

    palabras = texto.split()

    if not palabras:

        raise ValueError(
            "El guion esta vacio"
        )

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
            1 + min(len(p), 10) * 0.09
            for p in grupo.split()
        )
        for grupo in grupos
    ]

    suma = sum(
        pesos
    )

    acumulado = 0.0
    salida = []

    for frase, peso in zip(
        grupos,
        pesos
    ):

        inicio = (
            duracion
            * acumulado
            / suma
        )

        acumulado += peso

        fin = (
            duracion
            * acumulado
            / suma
        )

        salida.append((
            inicio,
            fin,
            frase
        ))

    return salida


# ==========================================
# GENERAR VIDEO CIENTIFICO
# ==========================================

def crear_video_cientifico(
    tema,
    texto,
    duracion
):

    imagenes, atribuciones = (
        fotos_wikimedia(tema)
    )

    if not imagenes:

        imagenes = [
            tarjeta(tema)
        ]

    # ======================================
    # GUARDAR CREDITOS
    # ======================================

    CREDITOS.write_text(
        "\n".join(
            (
                "Archivo: {archivo}\n"
                "Autor: {autor}\n"
                "Licencia: {licencia}\n"
                "Licencia URL: {licencia_url}\n"
                "Fuente: {fuente}\n"
            ).format(**dato)
            for dato in atribuciones
        )
        if atribuciones
        else "Sin imágenes externas.",
        encoding="utf-8"
    )

    # ======================================
    # PREPARAR ESCENAS
    # ======================================

    escenas = [
        [
            crear_escena(
                img,
                tema,
                paso
            )
            for paso in range(9)
        ]
        for img in imagenes
    ]

    bloques = subtitulos(
        texto,
        duracion
    )

    # ======================================
    # CREAR FONDO GENERAL
    # ======================================

    base = Image.new(
        "RGB",
        (ANCHO, ALTO),
        "#081222"
    )

    d = ImageDraw.Draw(
        base
    )

    # Marca del canal.

    d.rounded_rectangle(
        (155, 20, 385, 62),
        radius=17,
        fill="#12273D"
    )

    d.text(
        (270, 41),
        "DATO NEBULAR",
        font=fuentes(19),
        fill="#89E5FA",
        anchor="mm"
    )

    # Tema del video.

    font_tema = fuentes(20)

    filas = lineas(
        tema.upper(),
        d,
        font_tema,
        490
    )[:2]

    for i, fila in enumerate(
        filas
    ):

        d.text(
            (270, 84 + 28 * i),
            fila,
            font=font_tema,
            fill="white",
            anchor="mt"
        )

    # Separador.

    d.rectangle(
        (0, 710, ANCHO, 712),
        fill="#17445B"
    )

    # Fondo de subtitulos.

    d.rounded_rectangle(
        (26, 745, 514, 858),
        radius=21,
        fill="#11273F"
    )

    d.text(
        (270, 883),
        "DESCUBRE LA CIENCIA",
        font=fuentes(14),
        fill="#66B8D1",
        anchor="mm"
    )

    # ======================================
    # CONFIGURAR SUBTITULOS
    # ======================================

    fuente_sub = fuentes(26)

    # ======================================
    # CONFIGURAR FFMPEG
    # ======================================

    comando = [
        "ffmpeg",
        "-y",
        "-loglevel", "error",

        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{ANCHO}x{ALTO}",
        "-r", str(FPS),
        "-i", "-",

        "-i", str(AUDIO),

        "-map", "0:v:0",
        "-map", "1:a:0",

        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",

        "-c:a", "aac",
        "-b:a", "128k",

        "-t", f"{duracion:.3f}",
        "-movflags", "+faststart",

        str(SALIDA),
    ]

    proceso = subprocess.Popen(
        comando,
        stdin=subprocess.PIPE
    )

    # ======================================
    # RENDERIZAR FOTOGRAMAS
    # ======================================

    try:

        indice_sub = 0

        total_frames = math.ceil(
            duracion * FPS
        )

        for i in range(
            total_frames
        ):

            tiempo = (
                i / FPS
            )

            # Seleccionar imagen.

            indice_foto = (
                int(tiempo // CAMBIO)
                % len(escenas)
            )

            fase = (
                (tiempo % CAMBIO)
                / CAMBIO
            )

            subfoto = min(
                8,
                int(fase * 9)
            )

            # Crear fotograma.

            fotograma = base.copy()

            fotograma.paste(
                escenas[indice_foto][subfoto],
                (0, 120)
            )

            # Seleccionar subtitulo.

            while (
                indice_sub < len(bloques) - 1
                and tiempo >= bloques[indice_sub][1]
            ):

                indice_sub += 1

            frase = (
                bloques[indice_sub][2]
            )

            dib = ImageDraw.Draw(
                fotograma
            )

            filas_sub = lineas(
                frase,
                dib,
                fuente_sub,
                435
            )

            y = (
                777
                - (len(filas_sub) - 1) * 15
            )

            # Dibujar subtitulos.

            for fila in filas_sub:

                dib.text(
                    (270, y),
                    fila,
                    font=fuente_sub,
                    fill="#FFFFFF",
                    anchor="mm",
                    stroke_width=2,
                    stroke_fill="#06111F"
                )

                y += 34

            # Barra de progreso.

            dib.rounded_rectangle(
                (38, 925, 502, 931),
                radius=3,
                fill="#1A374A"
            )

            progreso = max(
                1,
                round(
                    464
                    * tiempo
                    / duracion
                )
            )

            dib.rounded_rectangle(
                (
                    38,
                    925,
                    38 + progreso,
                    931
                ),
                radius=3,
                fill="#65E3FF"
            )

            proceso.stdin.write(
                fotograma.tobytes()
            )

        proceso.stdin.close()

        codigo = proceso.wait()

        if codigo:

            raise RuntimeError(
                f"ffmpeg fallo: {codigo}"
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

    return len(atribuciones)


# ==========================================
# GENERAR FORMATO CLASICO
# ==========================================

def ejecutar_clasico():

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


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    if os.environ.get(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "Este generador es exclusivo "
            "de Dato Nebular"
        )

    # ======================================
    # COMPROBAR ARCHIVOS
    # ======================================

    for ruta in (
        GUION,
        TEMA,
        AUDIO
    ):

        if not ruta.is_file():

            raise FileNotFoundError(
                str(ruta)
            )

    texto = GUION.read_text(
        encoding="utf-8"
    ).strip()

    tema = TEMA.read_text(
        encoding="utf-8"
    ).strip()

    if not texto or not tema:

        raise RuntimeError(
            "Faltan tema o guion"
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

        raise RuntimeError(
            "Duracion de narracion no admitida"
        )

    SALIDA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # ELEGIR FORMATO
    # ======================================

    modo = os.environ.get(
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

    # ======================================
    # ALTERNANCIA AUTOMATICA
    # ======================================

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
                "Historial de temas no valido"
            )

        if len(historial) % 2 == 0:

            modo = "cientifico"

        else:

            modo = "clasico"

    print(
        "FORMATO VISUAL SELECCIONADO:",
        modo,
        flush=True
    )

    usadas = 0
    real = modo

    # ======================================
    # GENERAR FORMATO CIENTIFICO
    # ======================================

    if modo == "cientifico":

        try:

            usadas = crear_video_cientifico(
                tema,
                texto,
                duracion
            )

        except Exception as error:

            print(
                "Fallo en formato cientifico; "
                "recuperando formato clasico:",
                error,
                flush=True
            )

            ejecutar_clasico()

            real = "clasico_respaldo"

    # ======================================
    # GENERAR FORMATO CLASICO
    # ======================================

    else:

        ejecutar_clasico()

    # ======================================
    # COMPROBAR RESULTADO
    # ======================================

    if (
        not SALIDA.is_file()
        or SALIDA.stat().st_size < 200_000
    ):

        raise RuntimeError(
            "No se genero correctamente "
            "videos/short.mp4"
        )

    # ======================================
    # REGISTRAR FORMATO UTILIZADO
    # ======================================

    INFORME.write_text(
        json.dumps(
            {
                "canal": "dato_nebular",
                "tema": tema,
                "formato": real,

                "imagenes_externas": (
                    usadas
                    if real == "cientifico"
                    else None
                ),

                "fecha_utc": datetime.now(
                    timezone.utc
                ).isoformat(),
            },
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        "Video listo:",
        SALIDA,
        "| formato:",
        real,
        flush=True
    )


if __name__ == "__main__":
    main()
