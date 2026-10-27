"""Fase 14: B-roll científico con vídeos de Wikimedia Commons y Pexels opcional.

MODO SHORT: después de generar_video_nebular.py y antes del control de calidad.
MODO LARGO: después de generar_presentacion_larga.py y antes de revisar_presentacion_larga_nebular.py.

- No modifica la narración ni utiliza sonido de los clips.
- No sustituye las fotografías si no encuentra vídeo relevante/licenciado.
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

BASE = Path(__file__).resolve().parent
MAX_DESC = 4900
MAX_BYTES = 26_000_000
MAX_CANDIDATOS = 12

AGENTE = os.getenv(
    "COMMONS_USER_AGENT",
    "DatoNebular/14.0 (divulgacion cientifica; https://github.com/Xavipefo/youtube-automatico)",
)

CATEGORIAS = (
    ("agujero negro", "black hole astronomy", ("black hole", "m87")),
    ("galaxia", "galaxy astronomy", ("galaxy", "andromeda")),
    ("via lactea", "milky way night sky", ("milky way",)),
    ("nebulosa", "nebula astronomy", ("nebula",)),
    ("exoplaneta", "exoplanet astronomy animation", ("exoplanet",)),
    ("jupiter", "jupiter planet", ("jupiter",)),
    ("saturno", "saturn planet", ("saturn",)),
    ("marte", "mars planet", ("mars",)),
    ("luna", "moon lunar surface", ("moon", "lunar")),
    ("sol", "sun solar surface", ("sun", "solar")),
    ("estrella", "stars night sky", ("stars", "star")),
    ("cohete", "rocket launch", ("rocket", "launch")),
    ("voyager", "voyager spacecraft", ("voyager",)),
    ("telescopio", "telescope astronomy", ("telescope",)),
    ("aurora", "aurora borealis timelapse", ("aurora",)),
    ("cerebro", "brain neuroscience", ("brain",)),
    ("neurona", "neuron microscopic", ("neuron",)),
    ("corazon", "human heart beating", ("heart",)),
    ("adn", "DNA molecule", ("dna",)),
    ("bacteria", "bacteria microscope", ("bacteria",)),
    ("celula", "cell microscopy", ("cell",)),
    ("virus", "virus microscope", ("virus", "virion")),
    ("volcan", "volcano eruption", ("volcano",)),
    ("terremoto", "earthquake seismograph", ("earthquake", "seismograph")),
    ("tornado", "tornado storm", ("tornado",)),
    ("huracan", "hurricane satellite", ("hurricane",)),
    ("oceano", "ocean underwater", ("ocean", "underwater")),
    ("abismo", "deep ocean creatures", ("ocean", "deep sea")),
    ("profundo", "deep sea underwater", ("deep sea", "underwater")),
    ("coral", "coral reef underwater", ("coral",)),
    ("pulpo", "octopus underwater", ("octopus",)),
    ("tiburon", "shark swimming underwater", ("shark",)),
    ("abeja", "bee flower pollination", ("bee",)),
    ("hormiga", "ants insect macro", ("ant", "ants")),
    ("glaciar", "glacier ice", ("glacier",)),
    ("robot", "robot industrial arm", ("robot",)),
    ("microprocesador", "computer microchip", ("microchip", "chip")),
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
    ("magnet", "magnetic levitation", ("magnet",)),
)

CONSULTAS_LARGOS = {
    "agujeros-negros": [
        "black hole",
        "black hole animation",
        "gravitational lensing",
        "black hole disk",
        "m87 black hole",
        "stars galaxy",
        "milky way",
    ],
    "oceano-profundo": [
        "ocean underwater",
        "deep sea",
        "jellyfish ocean",
        "hydrothermal vent",
        "deep ocean fish",
        "underwater robot",
        "coral reef",
    ],
    "memoria-cerebro": [
        "brain neuroscience",
        "neurons microscope",
        "human brain",
        "neuron signals",
        "brain imaging",
        "brain science",
        "neurons",
    ],
    "voyager": [
        "voyager spacecraft",
        "jupiter planet",
        "saturn rings",
        "spacecraft antenna",
        "space probe",
        "solar system",
        "milky way",
    ],
    "exoplanetas": [
        "exoplanet",
        "stars planets",
        "telescope astronomy",
        "exoplanet",
        "planet atmosphere",
        "solar system",
        "observatory telescope",
    ],
    "superconductores": [
        "electrical wires",
        "superconductor",
        "science laboratory",
        "magnetic levitation",
        "cryogenic liquid nitrogen",
        "MRI magnet",
        "physics lab",
    ],
    "terremotos": [
        "earthquake",
        "tectonic plates",
        "earthquake damage",
        "seismograph",
        "seismic activity",
        "geological fault",
        "earthquake building",
    ],
    "inteligencia-artificial": [
        "computer data center",
        "computer coding",
        "neural network",
        "computer chips",
        "robotics",
        "computer screen",
        "science lab",
    ],
}


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold(),
    )
    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def limpiar_html(texto):
    return re.sub(
        r"\s+",
        " ",
        html.unescape(
            re.sub(r"<[^>]*>", " ", texto or "")
        ),
    ).strip()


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
            respuesta.read(1_800_000).decode("utf-8")
        )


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

    host = (parsed.hostname or "").lower()

    if origen == "commons":
        return host == "upload.wikimedia.org"

    if origen == "pexels":
        return host == "videos.pexels.com"

    return False


def licencia_comercial(nombre):
    clave = normalizar(nombre).replace(" ", "")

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


def contiene_concepto(texto, concepto):
    palabras = normalizar(texto).split()
    objetivo = normalizar(concepto).split()

    if not objetivo:
        return False

    for i in range(
        len(palabras) - len(objetivo) + 1
    ):
        tramo = palabras[
            i:i + len(objetivo)
        ]

        if all(
            a == b or (
                len(a) >= 5
                and len(b) >= 5
                and a[:5] == b[:5]
            )
            for a, b in zip(tramo, objetivo)
        ):
            return True

    return False


def consulta_especifica(texto):
    opciones = [
        c for c in CATEGORIAS
        if contiene_concepto(texto, c[0])
    ]

    if not opciones:
        return None

    mejor = max(
        opciones,
        key=lambda c: len(c[0]),
    )

    return mejor[1], mejor[2]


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
            iter(pagina.get("imageinfo", [])),
            None,
        )

        if (
            not info
            or info.get("mime") not in (
                "video/webm",
                "video/ogg",
                "video/mpeg",
            )
        ):
            continue

        titulo = pagina.get("title", "")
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
            info.get("size", MAX_BYTES + 1)
        ) > MAX_BYTES:
            continue

        enlace = info.get("url", "")

        if not url_segura(
            enlace,
            "commons",
        ):
            continue

        meta = info.get(
            "extmetadata", {}
        )

        def campo(nombre):
            return limpiar_html(
                meta.get(
                    nombre, {}
                ).get("value", "")
            )

        licencia = campo("LicenseShortName")
        tipo = licencia_comercial(licencia)
        autor = campo("Artist")
        pagina_fuente = info.get(
            "descriptionurl", ""
        )
        licencia_url = campo("LicenseUrl")

        if not tipo:
            continue

        if tipo == "atribucion" and (
            not autor
            or not licencia_url
            or not pagina_fuente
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


def fuentes_pexels(consulta):
    clave = os.getenv(
        "PEXELS_API_KEY", ""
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
        "videos", []
    ):
        if float(
            video.get("duration") or 0
        ) < 4.2:
            continue

        archivos = sorted(
            (
                v
                for v in video.get(
                    "video_files", []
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
                int(v.get("height") or 0) - 720
            ),
        )

        if not archivos:
            continue

        autor = video.get("user") or {}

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


def descargar_video(asset, destino):
    url = asset["url_archivo"]
    origen = asset["origen"]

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

        with destino.open("wb") as salida:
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


def ejecutar(comando, max_espera=240):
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
        for p in datos.get("streams", [])
    )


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

    metadata = sondeo(original)

    if not tiene_video(metadata):
        raise ValueError(
            "El recurso no contiene vídeo"
        )

    if duracion_video(metadata) < (
        segundos + 0.08
    ):
        raise ValueError(
            "El vídeo es más corto que "
            "el fragmento requerido"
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


def programar_short(
    duracion,
    tema,
    formato,
):
    criterio = consulta_especifica(tema)

    if (
        not criterio
        or duracion < 10
    ):
        return []

    tamano = (
        (540, 240)
        if formato.startswith("clasico")
        else (540, 590)
    )

    y = (
        70
        if formato.startswith("clasico")
        else 120
    )

    segundos = min(
        3.8,
        max(
            2.5,
            duracion / 8,
        ),
    )

    pos = [
        max(
            1.2,
            duracion * 0.22,
        ),
        duracion * 0.63,
    ]

    if duracion > 48:
        pos.insert(
            1,
            duracion * 0.42,
        )

    resultado = []

    for inicio in pos:
        inicio = min(
            inicio,
            duracion - segundos - 0.4,
        )

        if (
            inicio > 0
            and all(
                abs(
                    inicio - e["inicio"]
                ) > segundos + 1
                for e in resultado
            )
        ):
            resultado.append({
                "inicio": round(
                    inicio, 2
                ),
                "duracion": round(
                    segundos, 2
                ),
                "busqueda": criterio[0],
                "terminos": criterio[1],
                "width": tamano[0],
                "height": tamano[1],
                "y": y,
                "seccion": "short",
            })

    return resultado


def programar_largo(
    timeline,
    tema,
):
    secciones = timeline.get(
        "secciones", []
    )

    if len(secciones) != 9:
        raise ValueError(
            "Faltan nueve secciones "
            "en timeline.json"
        )

    tema_id = str(
        tema.get("id", "")
    )

    consultas = CONSULTAS_LARGOS.get(
        tema_id, []
    )

    plan = []

    for capitulo in range(1, 8):
        seccion = secciones[capitulo]

        inicio = float(
            seccion["inicio_segundos"]
        )

        fin = float(
            seccion["fin_seccion_segundos"]
        )

        if fin - inicio < 9:
            continue

        if capitulo - 1 < len(consultas):
            busqueda = consultas[
                capitulo - 1
            ]
            terminos = (
                busqueda.split()[0],
            )

        else:
            criterio = consulta_especifica(
                str(
                    seccion.get("titulo", "")
                )
                + " "
                + tema.get("tema", "")
            )

            if not criterio:
                continue

            busqueda, terminos = criterio

        segundos = 4.5

        posicion = min(
            inicio + max(
                4,
                (fin - inicio) * 0.25,
            ),
            fin - segundos - 0.5,
        )

        if posicion <= inicio:
            continue

        plan.append({
            "inicio": round(
                posicion, 2
            ),
            "duracion": segundos,
            "busqueda": busqueda,
            "terminos": terminos,
            "width": 1280,
            "height": 720,
            "y": 0,
            "seccion": capitulo,
        })

    return plan


def lineas_creditos(items):
    resultado = []
    vistos = set()

    for clip in items:
        if clip["fuente"] in vistos:
            continue

        vistos.add(
            clip["fuente"]
        )

        autor = clip["autor"][:85]
        nombre = clip["titulo"][:90]

        if clip["origen"] == "pexels":
            linea = (
                f"Pexels — {autor}: "
                f"{clip['fuente']}"
            )

        else:
            linea = (
                f"Wikimedia Commons — {nombre}; "
                f"{autor}; {clip['licencia']} "
                f"({clip['licencia_url']}): "
                f"{clip['fuente']}"
            )

        resultado.append(
            linea
        )

    return resultado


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
        BASE / "videos_largos" / "trabajo"
    )

    return (
        carpeta / "documental.mp4",
        carpeta / "descripcion.txt",
        carpeta / "creditos_imagenes.txt",
        carpeta / "informe_clips_nebular.json",
    )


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

    filtro = ";".join(cadenas)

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

    viejo = sondeo(original)
    nuevo = sondeo(destino)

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
            "El resultado no conserva "
            "la resolución"
        )

    if destino.stat().st_size < 40_000:
        raise ValueError(
            "El MP4 resultante está vacío"
        )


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

    if os.getenv(
        "CANAL",
        "dato_nebular",
    ) != "dato_nebular":
        raise RuntimeError(
            "Solo Dato Nebular; "
            "Alerta Binaria no se modifica"
        )

    if not (
        shutil.which("ffmpeg")
        and shutil.which("ffprobe")
    ):
        raise RuntimeError(
            "Faltan FFmpeg o FFprobe"
        )

    video, descripcion, creditos, informe = (
        salida_videos(args.tipo)
    )

    if not (
        video.is_file()
        and descripcion.is_file()
    ):
        raise FileNotFoundError(
            "Faltan el MP4 original "
            "o su descripción"
        )

    if args.tipo == "short":
        tema = (
            BASE
            / "guiones"
            / "tema_actual.txt"
        ).read_text(
            encoding="utf-8"
        ).strip()

        config = json.loads(
            (
                BASE
                / "videos"
                / "formato_nebular.json"
            ).read_text(
                encoding="utf-8"
            )
        )

        formato = str(
            config.get(
                "formato",
                "cientifico",
            )
        )

        original = sondeo(video)
        duracion = duracion_video(original)

        plan = programar_short(
            duracion,
            tema,
            formato,
        )

        ancho, alto = 540, 960

    else:
        trabajo = (
            BASE
            / "videos_largos"
            / "trabajo"
        )

        tema_obj = json.loads(
            (
                trabajo / "tema.json"
            ).read_text(
                encoding="utf-8"
            )
        )

        tema = str(
            tema_obj.get("tema", "")
        )

        timeline = json.loads(
            (
                trabajo
                / "audio"
                / "timeline.json"
            ).read_text(
                encoding="utf-8"
            )
        )

        duracion = duracion_video(
            sondeo(video)
        )

        plan = programar_largo(
            timeline,
            tema_obj,
        )

        ancho, alto = 1280, 720

    registro = {
        "canal": "dato_nebular",
        "formato": args.tipo,
        "tema": tema,
        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "modo": "clips_opcionales_con_respaldo",
        "candidatos_planificados": len(plan),
        "clips_incorporados": 0,
        "clips": [],
        "avisos": [],
        "audio_narracion_original": True,
        "licencias_admitidas": (
            "CC0, dominio publico, "
            "CC BY con atribucion, "
            "Pexels License"
        ),
        "revision_visual_humana_recomendada": True,
    }

    informe.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    usados = set()
    seleccionados = []

    if not plan:
        registro["avisos"].append(
            "Tema sin correspondencia visual segura; "
            "no se han insertado clips"
        )

    try:
        with tempfile.TemporaryDirectory(
            prefix="broll_nebular_",
            dir=video.parent,
        ) as tmp:

            temporal = Path(tmp)

            for indice, ventana in enumerate(
                plan
            ):
                opciones = obtener_candidatos(
                    ventana["busqueda"],
                    ventana["terminos"],
                )

                elegido = None

                for opcion in opciones:
                    if opcion["fuente"] in usados:
                        continue

                    if not opcion[
                        "fuente"
                    ].startswith("https://"):
                        continue

                    try:
                        local = preparar_clip(
                            opcion,
                            temporal,
                            indice,
                            ventana["duracion"],
                            ventana["width"],
                            ventana["height"],
                        )

                        futuros = (
                            seleccionados
                            + [{
                                **ventana,
                                **opcion,
                                "archivo_local": local,
                            }]
                        )

                        nuevos_creditos = "\n".join(
                            lineas_creditos(
                                futuros
                            )
                        )

                        desc_original = (
                            descripcion.read_text(
                                encoding="utf-8"
                            ).strip()
                        )

                        texto_previsto = (
                            desc_original
                            + "\n\nClips utilizados:\n"
                            + nuevos_creditos
                        )

                        if len(
                            texto_previsto.encode(
                                "utf-8"
                            )
                        ) > MAX_DESC:
                            raise ValueError(
                                "No cabe la atribución legal "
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
                            str(error)[:200],
                            flush=True,
                        )

                if elegido:
                    usados.add(
                        elegido["fuente"]
                    )

                    seleccionados.append(
                        elegido
                    )

                else:
                    registro["avisos"].append(
                        f"Sin clip aceptable para "
                        f"{ventana['seccion']}: "
                        f"{ventana['busqueda']}"
                    )

            if seleccionados:
                temporal_mp4 = (
                    temporal / "resultado.mp4"
                )

                mezclar(
                    video,
                    seleccionados,
                    temporal_mp4,
                    ancho,
                    alto,
                )

                lineas = lineas_creditos(
                    seleccionados
                )

                texto_desc = (
                    descripcion.read_text(
                        encoding="utf-8"
                    ).rstrip()
                )

                desc_nueva = (
                    texto_desc
                    + "\n\nClips utilizados:\n"
                    + "\n".join(lineas)
                    + "\n"
                )

                if len(
                    desc_nueva.encode(
                        "utf-8"
                    )
                ) > MAX_DESC:
                    raise ValueError(
                        "Los créditos exceden "
                        "el límite de descripción"
                    )

                texto_creditos = (
                    creditos.read_text(
                        encoding="utf-8"
                    )
                    if creditos.is_file()
                    else ""
                )

                cred_nuevos = (
                    texto_creditos.rstrip()
                    + "\n\nCLIPS DE VÍDEO\n"
                    + "\n".join(lineas)
                    + "\n"
                )

                desc_tmp = (
                    descripcion.with_name(
                        descripcion.name + ".f14tmp"
                    )
                )

                cred_tmp = (
                    creditos.with_name(
                        creditos.name + ".f14tmp"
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

                os.replace(
                    desc_tmp,
                    descripcion,
                )

                os.replace(
                    cred_tmp,
                    creditos,
                )

                os.replace(
                    temporal_mp4,
                    video,
                )

                registro[
                    "clips_incorporados"
                ] = len(seleccionados)

                registro["clips"] = [
                    {
                        k: v
                        for k, v in clip.items()
                        if k not in (
                            "url_archivo",
                            "archivo_local",
                        )
                    }
                    for clip in seleccionados
                ]

    except (
        OSError,
        ValueError,
        RuntimeError,
        subprocess.TimeoutExpired,
    ) as error:
        registro["avisos"].append(
            "No se aplicaron los clips: "
            + str(error)[:450]
        )

        print(
            "Conservamos vídeo original "
            "por un error de B-roll:",
            error,
            flush=True,
        )

    informe.write_text(
        json.dumps(
            registro,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    print(
        "B-roll:",
        registro["clips_incorporados"],
        "clips; informe:",
        informe,
        flush=True,
    )


if __name__ == "__main__":
    main()
