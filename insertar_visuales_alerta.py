"""
ALERTA BINARIA — FASE AB-2

Motor visual independiente de ciberseguridad.

Funciones:
- Reconocer conceptos del guion.
- Buscar fotografías en Wikimedia Commons.
- Buscar clips en Pexels y Wikimedia Commons.
- Generar animaciones explicativas.
- Mantener el minijuego y los subtítulos.
- Conservar el audio original.
- Comprobar la duración y resolución.
- Registrar recursos utilizados.
- Conservar las atribuciones anteriores.

No publica vídeos.
No modifica Dato Nebular.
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

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps


# =====================================================
# CONFIGURACIÓN
# =====================================================

ROOT = Path(__file__).resolve().parent

VIDEO = ROOT / "videos/short.mp4"
SCRIPT = ROOT / "guiones/guion.txt"
DESCRIPTION = ROOT / "guiones/descripcion.txt"
CREDITS = ROOT / "videos/creditos.txt"
REPORT = ROOT / "videos/informe_visuales_alerta.json"

W = 480
H = 154

X = 30
Y = 70

AGENT = os.getenv(
    "COMMONS_USER_AGENT",
    "AlertaBinaria/2.0 (educacion digital; Wikimedia Commons)"
)


# =====================================================
# CATEGORÍAS DE CIBERSEGURIDAD
# =====================================================

TOPICS = [

    (
        "phishing",
        (
            "phishing",
            "correo falso",
            "correo fraudulento",
            "correo sospechoso"
        ),
        "email phishing computer",
        (
            "email",
            "phishing",
            "mail"
        ),
        "checking email laptop",
        (
            "CORREO",
            "REVISA EL REMITENTE",
            "NO PULSES ENLACES"
        )
    ),

    (
        "sms",
        (
            "smishing",
            "sms",
            "mensaje de texto",
            "mensaje falso",
            "paqueteria"
        ),
        "smartphone text message",
        (
            "phone",
            "sms",
            "message"
        ),
        "text message mobile phone",
        (
            "MENSAJE",
            "VERIFICA POR OTRO CANAL",
            "NO COMPARTAS CÓDIGOS"
        )
    ),

    (
        "qr",
        (
            "codigo qr",
            "quishing",
            "qr fraudulento",
            "escanear qr"
        ),
        "qr code smartphone",
        (
            "qr code",
            "qrcode"
        ),
        "scanning qr code phone",
        (
            "CÓDIGO QR",
            "REVISA EL DESTINO",
            "NO INTRODUZCAS DATOS"
        )
    ),

    (
        "2fa",
        (
            "doble factor",
            "dos factores",
            "2fa",
            "mfa",
            "codigo de verificacion",
            "autenticacion"
        ),
        "two factor authentication phone",
        (
            "authentication",
            "authenticator",
            "phone"
        ),
        "two factor authentication smartphone",
        (
            "ACCESO",
            "SEGUNDO FACTOR",
            "NO COMPARTAS CÓDIGOS"
        )
    ),

    (
        "password",
        (
            "contrasena",
            "gestor de contrasenas",
            "password",
            "clave de acceso"
        ),
        "password login computer",
        (
            "password",
            "login",
            "keyboard"
        ),
        "typing password computer",
        (
            "CONTRASEÑA",
            "UTILIZA CLAVES ÚNICAS",
            "ACTIVA SEGUNDO FACTOR"
        )
    ),

    (
        "wifi",
        (
            "wifi",
            "wi fi",
            "router",
            "red publica",
            "red inalambrica"
        ),
        "wifi router wireless",
        (
            "wifi",
            "router",
            "wireless"
        ),
        "wifi router laptop",
        (
            "RED WIFI",
            "COMPRUEBA LA RED",
            "ACTUALIZA EL ROUTER"
        )
    ),

    (
        "malware",
        (
            "ransomware",
            "malware",
            "virus informatico",
            "troyano",
            "software malicioso"
        ),
        "computer cybersecurity malware",
        (
            "malware",
            "computer",
            "security"
        ),
        "computer cybersecurity",
        (
            "ARCHIVOS",
            "DETECTA SEÑALES",
            "GUARDA COPIAS SEGURAS"
        )
    ),

    (
        "fraud",
        (
            "estafa",
            "fraude",
            "suplantacion",
            "ingenieria social",
            "falso banco",
            "llamada sospechosa",
            "vishing"
        ),
        "online fraud smartphone",
        (
            "phone",
            "fraud",
            "computer"
        ),
        "phone call smartphone",
        (
            "CONTACTO",
            "COMPRUEBA IDENTIDAD",
            "USA CANALES OFICIALES"
        )
    ),

    (
        "backup",
        (
            "copia de seguridad",
            "backup",
            "respaldos"
        ),
        "external hard drive backup",
        (
            "hard drive",
            "backup",
            "storage"
        ),
        "external hard drive laptop",
        (
            "ARCHIVOS",
            "CREA COPIA DE SEGURIDAD",
            "PRUEBA RESTAURACIÓN"
        )
    ),

    (
        "privacy",
        (
            "privacidad",
            "permisos",
            "datos personales",
            "rastreadores",
            "ubicacion"
        ),
        "smartphone privacy settings",
        (
            "privacy",
            "smartphone",
            "settings"
        ),
        "mobile phone settings",
        (
            "DATOS",
            "REVISA LOS PERMISOS",
            "LIMITA EL ACCESO"
        )
    ),

    (
        "update",
        (
            "actualizacion",
            "actualizar",
            "parche de seguridad",
            "vulnerabilidad"
        ),
        "computer software update",
        (
            "update",
            "laptop",
            "computer"
        ),
        "software update laptop",
        (
            "SISTEMA",
            "INSTALA ACTUALIZACIONES",
            "REINICIA SI SE REQUIERE"
        )
    ),

    (
        "call",
        (
            "videollamada",
            "videoconferencia",
            "reunion virtual",
            "zoom",
            "teams"
        ),
        "video conferencing laptop",
        (
            "conference",
            "webcam",
            "video call"
        ),
        "video conference laptop",
        (
            "REUNIÓN",
            "COMPRUEBA INVITACIONES",
            "CONTROLA TUS PERMISOS"
        )
    ),

    (
        "mobile",
        (
            "movil",
            "telefono",
            "smartphone",
            "aplicacion",
            "app"
        ),
        "smartphone security",
        (
            "smartphone",
            "mobile phone"
        ),
        "using smartphone",
        (
            "TELÉFONO",
            "REVISA EL ORIGEN",
            "PROTEGE TU ACCESO"
        )
    ),
]


# =====================================================
# NORMALIZAR TEXTO
# =====================================================

def norm(value):

    value = unicodedata.normalize(
        "NFD",
        str(value).lower()
    )

    value = "".join(
        c
        for c in value
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        value
    ).strip()


def match(text, term):

    return (
        " " + norm(term) + " "
        in " " + norm(text) + " "
    )


# =====================================================
# IDENTIFICAR CATEGORÍA
# =====================================================

def category(text):

    found = [
        (len(term), item)

        for item in TOPICS

        for term in item[1]

        if match(text, term)
    ]

    return (
        max(
            found,
            key=lambda it: it[0]
        )[1]

        if found

        else TOPICS[-1]
    )


# =====================================================
# TIPOGRAFÍA
# =====================================================

def font(size):

    for path in (

        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",

        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",

    ):

        if Path(path).is_file():

            return ImageFont.truetype(
                path,
                size
            )

    return ImageFont.load_default()


# =====================================================
# EJECUTAR FFMPEG
# =====================================================

def command(args, timeout=120):

    proc = subprocess.run(
        args,
        capture_output=True,
        text=True,
        timeout=timeout
    )

    if proc.returncode:

        raise RuntimeError(
            "FFmpeg/ffprobe: "
            + proc.stderr[-600:]
        )

    return proc.stdout


# =====================================================
# COMPROBAR MP4
# =====================================================

def probe(path):

    data = json.loads(
        command(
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

                str(path)
            ],
            30
        )
    )

    streams = data.get(
        "streams",
        []
    )

    if not any(
        s.get("codec_type") == "audio"
        for s in streams
    ):

        raise ValueError(
            "Falta audio"
        )

    if not any(
        s.get("codec_type") == "video"

        and s.get("width") == 540

        and s.get("height") == 960

        for s in streams
    ):

        raise ValueError(
            "Se esperaba vídeo 540x960"
        )

    return float(
        data["format"]["duration"]
    )


# =====================================================
# CONSULTAR API
# =====================================================

def get_json(url, headers=None):

    req = urllib.request.Request(
        url,

        headers={
            "User-Agent": AGENT,
            **(headers or {})
        }
    )

    with urllib.request.urlopen(
        req,
        timeout=9
    ) as resp:

        return json.loads(
            resp.read(1_500_000)
        )


# =====================================================
# DESCARGAR ARCHIVO SEGURO
# =====================================================

def save_download(
    url,
    dest,
    hosts,
    cap=18_000_000
):

    parsed = urllib.parse.urlsplit(
        url
    )

    if (
        parsed.scheme != "https"
        or parsed.hostname not in hosts
    ):

        raise ValueError(
            "Dominio de descarga no autorizado"
        )

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": AGENT
        }
    )

    with urllib.request.urlopen(
        req,
        timeout=22
    ) as resp:

        final = urllib.parse.urlsplit(
            resp.geturl()
        )

        if (
            final.scheme != "https"
            or final.hostname not in hosts
        ):

            raise ValueError(
                "Redirección no autorizada"
            )

        with dest.open("wb") as out:

            count = 0

            while True:

                chunk = resp.read(
                    262144
                )

                if not chunk:
                    break

                count += len(
                    chunk
                )

                if count > cap:

                    raise ValueError(
                        "Archivo demasiado grande"
                    )

                out.write(
                    chunk
                )

    if dest.stat().st_size < 3000:

        raise ValueError(
            "Descarga incompleta"
        )


# =====================================================
# RECONOCER LICENCIAS
# =====================================================

def credit_license(short):

    key = norm(short).replace(
        " ",
        ""
    )

    if (
        key.startswith("cc0")
        or key.startswith("publicdomain")
        or key.startswith("pd")
    ):

        return "dominio_publico"

    if (
        key.startswith("ccby")
        and not any(
            x in key
            for x in ("nc", "nd", "sa")
        )
    ):

        return "atribucion"

    return None


def clean_html(value):

    return re.sub(
        r"\s+",
        " ",
        html.unescape(
            re.sub(
                r"<[^>]+>",
                " ",
                value or ""
            )
        )
    ).strip()


# =====================================================
# WIKIMEDIA COMMONS
# =====================================================

def commons(topic, kind):

    query = topic[2]

    params = {
        "action": "query",

        "generator": "search",

        "gsrnamespace": 6,

        "gsrsearch": (
            f"filetype:"
            f"{'video' if kind == 'video' else 'bitmap'} "
            f"{query}"
        ),

        "gsrlimit": 18,

        "prop": "imageinfo",

        "iiprop": "url|mime|size|extmetadata",

        "format": "json",

        "formatversion": 2,
    }

    if kind == "photo":

        params["iiurlwidth"] = 900

    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode(params)
    )

    data = get_json(
        url
    )

    for page in data.get(
        "query",
        {}
    ).get(
        "pages",
        []
    ):

        info = next(
            iter(
                page.get(
                    "imageinfo",
                    []
                )
            ),
            {}
        )

        mime = info.get(
            "mime"
        )

        if (
            kind == "photo"
            and mime not in (
                "image/jpeg",
                "image/png"
            )
        ):

            continue

        if (
            kind == "video"
            and mime not in (
                "video/webm",
                "video/mp4",
                "video/ogg"
            )
        ):

            continue

        title = page.get(
            "title",
            ""
        )

        name = norm(
            title
        )

        if any(
            word in name

            for word in (
                "logo",
                "icon",
                "poster",
                "flag",
                "screenshot",
                "cartoon"
            )
        ):

            continue

        if not any(
            match(name, word)
            for word in topic[3]
        ):

            continue

        meta = info.get(
            "extmetadata",
            {}
        )

        def field(key):

            return clean_html(
                meta.get(
                    key,
                    {}
                ).get(
                    "value",
                    ""
                )
            )

        license_name = field(
            "LicenseShortName"
        )

        license_kind = credit_license(
            license_name
        )

        if not license_kind:
            continue

        author = field(
            "Artist"
        )

        license_url = field(
            "LicenseUrl"
        )

        if (
            license_kind == "atribucion"
            and (
                not author
                or not license_url.startswith(
                    "https://"
                )
            )
        ):

            continue

        source = info.get(
            "descriptionurl",
            ""
        )

        if kind == "video":

            file_url = info.get(
                "url",
                ""
            )

        else:

            file_url = (
                info.get("thumburl")
                or info.get("url", "")
            )

        if not source.startswith(
            "https://commons.wikimedia.org/"
        ):

            continue

        if not file_url.startswith(
            "https://upload.wikimedia.org/"
        ):

            continue

        if (
            kind == "video"
            and int(
                info.get("size") or 99_999_999
            ) > 18_000_000
        ):

            continue

        return {
            "origen": "commons",

            "titulo": title,

            "autor": (
                author
                or "Wikimedia Commons"
            ),

            "licencia": license_name,

            "licencia_url": license_url,

            "fuente": source,

            "url": file_url,

            "hosts": {
                "upload.wikimedia.org"
            },
        }

    return None


# =====================================================
# PEXELS
# =====================================================

def pexels(topic):

    key = os.getenv(
        "PEXELS_API_KEY",
        ""
    ).strip()

    if not key:
        return None

    params = urllib.parse.urlencode({
        "query": topic[4],

        "per_page": 6
    })

    data = get_json(
        (
            "https://api.pexels.com/v1/videos/search?"
            + params
        ),

        {
            "Authorization": key
        }
    )

    for vid in data.get(
        "videos",
        []
    ):

        if not (
            4 <= float(
                vid.get("duration") or 0
            ) <= 180
        ):

            continue

        files = [
            f

            for f in vid.get(
                "video_files",
                []
            )

            if (
                f.get("file_type") == "video/mp4"

                and 360 <= int(
                    f.get("height") or 0
                ) <= 1080

                and str(
                    f.get("link", "")
                ).startswith(
                    "https://videos.pexels.com/"
                )
            )
        ]

        if not files:
            continue

        chosen = min(
            files,

            key=lambda f: abs(
                int(
                    f.get("height", 0)
                ) - 720
            )
        )

        source = vid.get(
            "url",
            ""
        )

        if not source.startswith(
            "https://www.pexels.com/video/"
        ):

            continue

        return {
            "origen": "pexels",

            "titulo": topic[0],

            "autor": (
                vid.get("user") or {}
            ).get(
                "name",
                "Pexels"
            ),

            "licencia": "Pexels License",

            "licencia_url": (
                "https://www.pexels.com/license/"
            ),

            "fuente": source,

            "url": chosen["link"],

            "hosts": {
                "videos.pexels.com"
            }
        }

    return None


# =====================================================
# AJUSTAR TEXTO
# =====================================================

def wrap(
    text,
    draw,
    face,
    max_width,
    max_lines=2
):

    rows = []
    row = ""

    for word in text.split():

        trial = (
            row + " " + word
        ).strip()

        if (
            row
            and draw.textbbox(
                (0, 0),
                trial,
                font=face
            )[2] > max_width
        ):

            rows.append(
                row
            )

            row = word

        else:

            row = trial

    if row:

        rows.append(
            row
        )

    return rows[:max_lines]


# =====================================================
# DIBUJAR ANIMACIÓN
# =====================================================

def draw_illustration(
    topic,
    idx,
    phase
):

    pic = Image.new(
        "RGB",
        (W, H),
        (7, 20, 39)
    )

    d = ImageDraw.Draw(
        pic
    )

    d.rounded_rectangle(
        (
            5,
            5,
            W - 6,
            H - 6
        ),

        radius=19,

        fill=(12, 36, 57),

        outline=(62, 198, 215),

        width=2
    )

    d.text(
        (
            W // 2,
            28
        ),

        topic[0].replace(
            "_",
            " "
        ).upper(),

        font=font(21),

        fill="white",

        anchor="mm"
    )

    step = min(
        2,
        int(phase * 3)
    )

    for i, label in enumerate(
        topic[5]
    ):

        left = (
            26 + 155 * i
        )

        right = (
            left + 136
        )

        active = (
            i == step
        )

        d.rounded_rectangle(
            (
                left,
                47,
                right,
                108
            ),

            radius=12,

            fill=(
                (26, 83, 94)
                if active
                else (22, 52, 69)
            ),

            outline=(
                (255, 193, 110)
                if active
                else (93, 159, 184)
            ),

            width=(
                3
                if active
                else 1
            )
        )

        for j, line in enumerate(
            wrap(
                label,
                d,
                font(12),
                124,
                3
            )
        ):

            d.text(
                (
                    (left + right) // 2,
                    71 + j * 14
                ),

                line,

                font=font(12),

                anchor="mm",

                fill="white"
            )

    d.text(
        (
            W // 2,
            129
        ),

        "ESQUEMA EDUCATIVO · NO ES UNA CAPTURA REAL",

        font=font(11),

        fill=(150, 222, 230),

        anchor="mm"
    )

    d.rounded_rectangle(
        (
            28,
            145,
            int(
                28
                + 424 * max(
                    0,
                    min(1, phase)
                )
            ),
            149
        ),

        radius=2,

        fill=(255, 193, 110)
    )

    return pic


# =====================================================
# GENERAR MP4 ANIMADO
# =====================================================

def make_diagram(
    topic,
    path,
    duration
):

    fps = 12

    proc = subprocess.Popen(
        [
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
            str(fps),

            "-i",
            "-",

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "24",

            "-pix_fmt",
            "yuv420p",

            str(path)
        ],

        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    try:

        frames = max(
            1,
            math.ceil(
                duration * fps
            )
        )

        for n in range(frames):

            imagen = draw_illustration(
                topic,
                n,
                n / max(
                    1,
                    frames - 1
                )
            )

            proc.stdin.write(
                imagen.tobytes()
            )

        proc.stdin.close()

        err = proc.stderr.read().decode(
            "utf-8",
            "replace"
        )

        if proc.wait(timeout=45) != 0:

            raise RuntimeError(
                err[-300:]
            )

    except Exception:

        if proc.poll() is None:
            proc.kill()

        proc.wait()

        raise

    finally:

        proc.stderr.close()


# =====================================================
# PREPARAR FOTOGRAFÍA
# =====================================================

def make_photo(
    asset,
    path,
    temp,
    duration
):

    raw = (
        temp / "foto_descargada.bin"
    )

    save_download(
        asset["url"],
        raw,
        asset["hosts"],
        8_000_000
    )

    with Image.open(
        io.BytesIO(
            raw.read_bytes()
        )
    ) as im:

        im = ImageOps.exif_transpose(
            im
        )

        if (
            min(im.size) < 240
            or im.width * im.height > 24_000_000
        ):

            raise ValueError(
                "Fotografía de resolución "
                "insuficiente o excesiva"
            )

        photo = ImageOps.fit(
            im.convert("RGB"),
            (W, H),
            Image.Resampling.LANCZOS
        )

    jpg = (
        temp / "foto.jpg"
    )

    photo.save(
        jpg,
        quality=88
    )

    command(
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
            f"{duration:.3f}",

            "-vf",
            (
                "zoompan="
                "z='min(zoom+0.0005,1.04)':"
                f"d=1:s={W}x{H}:fps=24,"
                "format=yuv420p"
            ),

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "24",

            str(path)
        ],
        120
    )


# =====================================================
# PREPARAR CLIP
# =====================================================

def make_clip(
    asset,
    path,
    temp,
    duration
):

    raw = (
        temp / "clip_descargado.bin"
    )

    save_download(
        asset["url"],
        raw,
        asset["hosts"]
    )

    command(
        [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-loglevel",
            "error",

            "-i",
            str(raw),

            "-t",
            f"{duration:.3f}",

            "-vf",
            (
                f"fps=24,"
                f"scale={W}:{H}:"
                "force_original_aspect_ratio=increase,"
                f"crop={W}:{H},"
                "setsar=1,"
                "format=yuv420p"
            ),

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "24",

            str(path)
        ],
        120
    )

    if path.stat().st_size < 2500:

        raise ValueError(
            "Clip vacío"
        )


# =====================================================
# PLANIFICAR ESCENAS
# =====================================================

def visual_plan(
    script,
    duration
):

    sentences = [
        s.strip()

        for s in re.split(
            r"(?<=[.!?;:])\s+",

            re.sub(
                r"\s+",
                " ",
                script
            )
        )

        if s.strip()
    ]

    if not sentences:

        raise ValueError(
            "El guion está vacío"
        )

    length = min(
        3,
        max(
            1,
            int(duration / 7)
        )
    )

    result = []

    for n in range(length):

        t = (
            n * duration / length
        )

        snippet = sentences[
            min(
                len(sentences) - 1,

                int(
                    n
                    * len(sentences)
                    / length
                )
            )
        ]

        cat = category(
            snippet
            + " "
            + (
                script
                if n == 0
                else ""
            )
        )

        result.append({
            "inicio": round(t, 3),

            "duracion": round(
                min(
                    3.6,
                    duration - t - 0.2
                ),
                3
            ),

            "tema": cat,

            "fragmento": snippet[:150],

            "modo": (
                "animacion"
                if n == 0

                else (
                    "clip"
                    if n == 1
                    else "foto"
                )
            )
        })

    return result


# =====================================================
# CRÉDITOS DE IMÁGENES
# =====================================================

def add_credits(
    original_description,
    original_credits,
    assets
):

    blocks = []

    prior = original_credits.strip()

    # ======================================
    # CRÉDITOS DEL MONTADOR ORIGINAL
    # ======================================

    if (
        prior
        and not prior.casefold().startswith(
            "sin imágenes externas"
        )
    ):

        entries = re.split(
            r"(?m)(?=^Archivo:\s*)",
            prior
        )

        for entry in entries:

            if not entry.strip():
                continue

            fields = {}

            for line in entry.splitlines():

                key, colon, value = (
                    line.partition(":")
                )

                if colon:

                    fields[
                        key.strip().lower()
                    ] = value.strip()

            license_name = fields.get(
                "licencia",
                ""
            )

            source = fields.get(
                "fuente",
                ""
            )

            author = fields.get(
                "autor",
                ""
            )

            license_link = fields.get(
                "licencia url",
                ""
            )

            if (
                not license_name
                or not source.startswith(
                    "https://commons.wikimedia.org/"
                )
            ):

                raise ValueError(
                    "Una imagen del montaje original "
                    "carece de fuente o licencia"
                )

            code = norm(
                license_name
            ).replace(
                " ",
                ""
            )

            if (
                code.startswith("ccby")
                and (
                    not author
                    or not license_link.startswith(
                        "https://"
                    )
                )
            ):

                raise ValueError(
                    "Faltan datos de atribución "
                    "de una imagen Creative Commons"
                )

            if source not in original_description:

                blocks.append(
                    " | ".join(
                        (
                            fields.get(
                                "archivo",
                                "Imagen"
                            ),

                            author or "No indicado",

                            license_name,

                            license_link,

                            source
                        )
                    )
                )

    # ======================================
    # CRÉDITOS DE LOS NUEVOS RECURSOS
    # ======================================

    for asset in assets:

        if (
            not asset
            or asset["fuente"] in original_description
        ):

            continue

        if asset["origen"] == "pexels":

            line = (
                f"Pexels — {asset['autor']}: "
                f"{asset['fuente']}"
            )

        else:

            parts = [
                str(
                    asset.get(
                        k,
                        ""
                    )
                ).replace(
                    " — ",
                    " - "
                ).replace(
                    "\n",
                    " "
                )

                for k in (
                    "titulo",
                    "autor",
                    "licencia",
                    "licencia_url",
                    "fuente"
                )
            ]

            line = (
                "Wikimedia Commons: "
                + " — ".join(parts)
            )

        blocks.append(
            line
        )

    # ======================================
    # DESCRIPCIÓN FINAL
    # ======================================

    full_description = (
        original_description

        + (
            "\n\nCréditos de imágenes y clips:\n"
            + "\n".join(blocks)

            if blocks

            else ""
        )
    )

    if len(full_description) > 4800:

        raise ValueError(
            "Los créditos no caben "
            "en la descripción de YouTube"
        )

    # ======================================
    # ARCHIVO DE CRÉDITOS
    # ======================================

    new_lines = []

    for asset in assets:

        if not asset:
            continue

        if asset["origen"] == "pexels":

            new_lines.append(
                f"Pexels — {asset['autor']}: "
                f"{asset['fuente']}"
            )

        else:

            new_lines.append(
                "Wikimedia Commons: "

                + " — ".join(
                    str(
                        asset.get(
                            k,
                            ""
                        )
                    ).replace(
                        " — ",
                        " - "
                    )

                    for k in (
                        "titulo",
                        "autor",
                        "licencia",
                        "licencia_url",
                        "fuente"
                    )
                )
            )

    if (
        new_lines
        and prior.casefold().startswith(
            "sin imágenes externas"
        )
    ):

        prior = ""

    full_credits = (
        prior

        + (
            "\n"
            if prior and new_lines
            else ""
        )

        + "\n".join(new_lines)
    )

    return (
        full_description,
        full_credits
    )


# =====================================================
# COMBINAR VÍDEOS
# =====================================================

def composite(
    original,
    media,
    output,
    duration
):

    args = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-loglevel",
        "error",

        "-i",
        str(original)
    ]

    for segment in media:

        args.extend([
            "-i",
            str(
                segment["archivo"]
            )
        ])

    filters = []

    prev = "[0:v]"

    for n, segment in enumerate(
        media,
        1
    ):

        start = segment[
            "inicio"
        ]

        end = (
            start
            + segment["duracion"]
        )

        filters.append(
            f"[{n}:v]"
            f"setpts=PTS-STARTPTS+{start:.3f}/TB"
            f"[p{n}]"
        )

        filters.append(
            f"{prev}[p{n}]"
            f"overlay=x={X}:y={Y}:"
            f"enable='between(t,{start:.3f},{end:.3f})':"
            "eof_action=pass:"
            "repeatlast=0"
            f"[v{n}]"
        )

        prev = (
            f"[v{n}]"
        )

    args += [
        "-filter_complex",
        ";".join(filters),

        "-map",
        prev,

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

        "-t",
        f"{duration:.3f}",

        "-movflags",
        "+faststart",

        str(output)
    ]

    command(
        args,
        360
    )

    if abs(
        probe(output)
        - duration
    ) > 0.5:

        raise RuntimeError(
            "Cambió la duración del Short"
        )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=["alerta_binaria"],
        required=True
    )

    opts = parser.parse_args()

    # ======================================
    # VERIFICAR CANAL
    # ======================================

    if os.getenv(
        "CANAL",
        "alerta_binaria"
    ) != opts.canal:

        raise RuntimeError(
            "Canal distinto de Alerta Binaria"
        )

    # ======================================
    # COMPROBAR ARCHIVOS
    # ======================================

    if not all(
        ruta.is_file()

        for ruta in (
            VIDEO,
            SCRIPT,
            DESCRIPTION
        )
    ):

        raise FileNotFoundError(
            "Faltan Short, guion o descripción"
        )

    duration = probe(
        VIDEO
    )

    if not 8 <= duration <= 180:

        raise ValueError(
            "Duración del vídeo fuera de rango"
        )

    description = DESCRIPTION.read_text(
        encoding="utf-8"
    ).strip()

    script = SCRIPT.read_text(
        encoding="utf-8"
    ).strip()

    orig_credits = (
        CREDITS.read_text(
            encoding="utf-8"
        )

        if CREDITS.exists()

        else ""
    )

    # ======================================
    # INFORME VISUAL
    # ======================================

    report = {
        "canal": "alerta_binaria",

        "duracion": round(
            duration,
            2
        ),

        "escenas": [],

        "clips": 0,

        "fotos": 0,

        "animaciones": 0,

        "avisos": [],

        "subtitulos_y_minijuego": "conservados",

        "sincronizacion": "estimada"
    }

    plan = visual_plan(
        script,
        duration
    )

    REPORT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # PREPARAR RECURSOS
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="alerta_visuales_",
        dir=VIDEO.parent
    ) as tmp:

        root = Path(
            tmp
        )

        media = []
        assets = []
        used_sources = set()

        for i, segment in enumerate(
            plan
        ):

            topic = segment[
                "tema"
            ]

            mode = segment[
                "modo"
            ]

            output = (
                root / f"escena_{i}.mp4"
            )

            asset = None

            try:

                # ==========================
                # BUSCAR CLIP
                # ==========================

                if mode == "clip":

                    try:

                        asset = (
                            pexels(topic)
                            or commons(
                                topic,
                                "video"
                            )
                        )

                    except (
                        OSError,
                        ValueError,
                        TimeoutError
                    ) as exc:

                        report["avisos"].append(
                            "Clip externo no disponible: "
                            + str(exc)[:100]
                        )

                    if (
                        asset
                        and asset["fuente"] not in used_sources
                    ):

                        make_clip(
                            asset,
                            output,
                            root,
                            segment["duracion"]
                        )

                    else:

                        asset = None

                # ==========================
                # BUSCAR FOTOGRAFÍA
                # ==========================

                elif mode == "foto":

                    try:

                        asset = commons(
                            topic,
                            "photo"
                        )

                    except (
                        OSError,
                        ValueError,
                        TimeoutError
                    ) as exc:

                        report["avisos"].append(
                            "Fotografía no disponible: "
                            + str(exc)[:100]
                        )

                    if (
                        asset
                        and asset["fuente"] not in used_sources
                    ):

                        make_photo(
                            asset,
                            output,
                            root,
                            segment["duracion"]
                        )

                    else:

                        asset = None

                # ==========================
                # ANIMACIÓN DE RESPALDO
                # ==========================

                if asset is None:

                    make_diagram(
                        topic,
                        output,
                        segment["duracion"]
                    )

                    mode = "animacion"

            except (
                OSError,
                ValueError,
                RuntimeError,
                subprocess.TimeoutExpired
            ) as exc:

                report["avisos"].append(
                    "Recurso descartado: "
                    + str(exc)[:150]
                )

                asset = None
                mode = "animacion"

                make_diagram(
                    topic,
                    output,
                    segment["duracion"]
                )

            # ==================================
            # REGISTRAR RECURSO
            # ==================================

            if asset:

                used_sources.add(
                    asset["fuente"]
                )

            media.append({
                **segment,
                "archivo": output
            })

            assets.append(
                asset
            )

            report[
                {
                    "clip": "clips",
                    "foto": "fotos",
                    "animacion": "animaciones"
                }[mode]
            ] += 1

            report["escenas"].append({
                "inicio": segment["inicio"],

                "duracion": segment["duracion"],

                "tipo": mode,

                "concepto": topic[0],

                "fuente": (
                    asset["fuente"]
                    if asset
                    else "generado_localmente"
                )
            })

        # ==================================
        # PREPARAR CRÉDITOS
        # ==================================

        (
            new_description,
            new_credits
        ) = add_credits(
            description,
            orig_credits,
            assets
        )

        # ==================================
        # MONTAR VÍDEO FINAL
        # ==================================

        output = (
            root / "short_visual.mp4"
        )

        composite(
            VIDEO,
            media,
            output,
            duration
        )

        # ==================================
        # GUARDAR RESULTADOS
        # ==================================

        os.replace(
            output,
            VIDEO
        )

        DESCRIPTION.write_text(
            new_description.rstrip() + "\n",
            encoding="utf-8"
        )

        CREDITS.write_text(
            new_credits.rstrip() + "\n",
            encoding="utf-8"
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    REPORT.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        f"Alerta Binaria: "
        f"{report['clips']} clips, "
        f"{report['fotos']} fotos, "
        f"{report['animaciones']} esquemas. "
        "Minijuego preservado.",
        flush=True
    )


if __name__ == "__main__":
    main()
