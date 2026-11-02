"""
AB-21 — Motor visual inteligente de Alerta Binaria.

Selecciona escenas relacionadas con el tema principal.
Evita escenas con confianza temática insuficiente.
Reduce repeticiones y utiliza consejos diferentes.
Conserva narración, subtítulos, minijuego y privacidad.

Uso:
python insertar_visuales_alerta.py --canal alerta_binaria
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

from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps


# =====================================================
# CONFIGURACIÓN
# =====================================================

BASE = Path(__file__).resolve().parent

VIDEO = BASE / "videos/short.mp4"
GUION = BASE / "guiones/guion.txt"
TEMA = BASE / "guiones/tema_actual.txt"
DESC = BASE / "guiones/descripcion.txt"
CRED = BASE / "videos/creditos.txt"

INFORME = BASE / "videos/informe_visuales_alerta.json"

W = 480
H = 154
X = 30
Y = 70

UA = os.environ.get(
    "COMMONS_USER_AGENT",
    "AlertaBinaria/21.0 (educacion digital)"
)


# =====================================================
# CATEGORÍAS VISUALES
# =====================================================

# Cada categoría contiene:
#
# 0. Identificador
# 1. Título visible
# 2. Conceptos principales
# 3. Conceptos secundarios
# 4. Consejos para las tarjetas
# 5. Búsquedas de recursos externos

CATEGORIAS = [

    (
        "suplantacion",
        "POSIBLE SUPLANTACIÓN",

        "suplantacion|proveedores falsos|"
        "proveedor falso|identidad falsa|"
        "falso banco|se hacen pasar|"
        "imita|imitan|estafa|fraude|fraudulento",

        "urgente|comunicacion|comunicación|"
        "verifica la identidad|cuenta en riesgo|"
        "presion|presión|aplicacion oficial|"
        "aplicación oficial",

        (
            "DETECTA LA PRESIÓN",
            "VERIFICA LA FUENTE",
            "USA EL CANAL OFICIAL"
        ),

        "smartphone|mobile phone|phone"
    ),

    (
        "mensajes",
        "MENSAJE SOSPECHOSO",

        "smishing|sms|mensaje falso|"
        "mensaje urgente|mensaje fraudulento|"
        "mensaje de texto",

        "mensaje|notificacion|notificación|"
        "telefono|teléfono|cuenta en riesgo|enlace",

        (
            "LEE SIN PRISAS",
            "NO SIGAS EL ENLACE",
            "VERIFICA EN LA APP"
        ),

        "smartphone|mobile phone|message"
    ),

    (
        "phishing",
        "CORREO SOSPECHOSO",

        "phishing|correo falso|correo fraudulento|"
        "correo sospechoso|email falso",

        "correo|email|remitente|"
        "bandeja de entrada|enlace sospechoso",

        (
            "REVISA EL REMITENTE",
            "EVITA EL ENLACE",
            "ABRE LA WEB OFICIAL"
        ),

        "computer|laptop|email"
    ),

    (
        "verificacion",
        "CÓDIGO DE VERIFICACIÓN",

        "doble factor|dos factores|"
        "autenticacion|autenticación|"
        "2fa|mfa|app autenticadora|"
        "codigo de verificacion|"
        "codigos de verificacion|"
        "codigo de confirmacion|"
        "codigos de confirmacion|"
        "codigo temporal|codigos temporales|"
        "codigo de acceso|otp",

        "codigo|código|confirmacion|"
        "confirmación|verificacion|verificación",

        (
            "NO COMPARTAS CÓDIGOS",
            "COMPRUEBA QUIÉN LO PIDE",
            "ENTRA POR TU CUENTA"
        ),

        "smartphone|mobile phone|phone"
    ),

    (
        "password",
        "CLAVES SEGURAS",

        "contrasena|contraseña|contrasenas|"
        "contraseñas|password|gestor de claves|"
        "clave de acceso",

        "clave|credenciales|inicio de sesion|"
        "inicio de sesión|login",

        (
            "CLAVE ÚNICA",
            "USA UN GESTOR",
            "ACTIVA DOBLE FACTOR"
        ),

        "keyboard|laptop|computer"
    ),

    (
        "qr",
        "CÓDIGO QR",

        "codigo qr|código qr|quishing|"
        "qr fraudulento",

        "escanear|escaneo|escáner|qr",

        (
            "REVISA EL CÓDIGO",
            "MIRA LA URL",
            "PROTEGE TUS DATOS"
        ),

        "qr code|qrcode"
    ),

    (
        "wifi",
        "WIFI SEGURA",

        "wifi|wi fi|router|red inalambrica|"
        "red inalámbrica",

        "red publica|red pública|red abierta|"
        "conexion|conexión",

        (
            "COMPRUEBA LA RED",
            "REVISA EL ROUTER",
            "CUIDA LA CONEXIÓN"
        ),

        "router|wifi|wireless"
    ),

    (
        "malware",
        "ARCHIVO PELIGROSO",

        "malware|ransomware|troyano|"
        "virus informatico|virus informático|"
        "software malicioso",

        "descarga|archivo sospechoso|"
        "adjunto|programa",

        (
            "REVISA EL ARCHIVO",
            "NO LO EJECUTES",
            "ACTUALIZA EL SISTEMA"
        ),

        "computer|laptop|keyboard"
    ),

    (
        "backup",
        "COPIA DE SEGURIDAD",

        "backup|copia de seguridad|"
        "copias de seguridad|respaldo de datos",

        "respaldo|recuperar archivos|"
        "restaurar archivos",

        (
            "GUARDA UNA COPIA",
            "PROTEGE LA COPIA",
            "PRUEBA RESTAURARLA"
        ),

        "hard drive|storage|disk"
    ),

    (
        "privacidad",
        "PROTEGE TUS DATOS",

        "privacidad|datos personales|"
        "datos privados|rastreadores|"
        "permisos de apps",

        "datos|permisos|ubicacion|ubicación|"
        "informacion personal|información personal",

        (
            "REVISA PERMISOS",
            "LIMITA EL ACCESO",
            "PROTEGE TUS DATOS"
        ),

        "smartphone|laptop|computer"
    ),

    (
        "actualizaciones",
        "MANTENTE ACTUALIZADO",

        "actualizacion|actualización|"
        "actualizaciones|parche de seguridad|"
        "vulnerabilidad",

        "actualiza|actualizado|version|versión",

        (
            "REVISA VERSIONES",
            "INSTALA PARCHES",
            "REINICIA SI HACE FALTA"
        ),

        "laptop|computer|software"
    ),

    (
        "videollamadas",
        "VIDEOLLAMADAS",

        "videollamada|videoconferencia|"
        "reunion virtual|reunión virtual|"
        "zoom|teams",

        "microfono|micrófono|camara|cámara|"
        "sala virtual",

        (
            "REVISA EL ENLACE",
            "CONTROLA LA CÁMARA",
            "VERIFICA PERMISOS"
        ),

        "laptop|webcam|video conference"
    ),

    (
        "movil",
        "SEGURIDAD MÓVIL",

        "smartphone|telefono movil|"
        "teléfono móvil|aplicacion movil|"
        "aplicación móvil",

        "movil|móvil|telefono|teléfono|"
        "aplicacion|aplicación|app",

        (
            "REVISA LA APP",
            "ACTUALIZA EL MÓVIL",
            "CUIDA TUS DATOS"
        ),

        "smartphone|mobile phone|phone"
    )
]


GENERAL = (
    "general",
    "SEGURIDAD DIGITAL",
    "",
    "",
    (
        "IDENTIFICA LA SEÑAL",
        "VERIFICA LA FUENTE",
        "ACTÚA CON CALMA"
    ),
    ""
)


# =====================================================
# NORMALIZAR TEXTO
# =====================================================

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


def palabras_clave(cadena):

    return list(
        dict.fromkeys(
            normalizar(x)
            for x in cadena.split("|")
            if x.strip()
        )
    )


def coincide(texto, clave):

    return (
        " " + clave + " "
    ) in (
        " " + normalizar(texto) + " "
    )


# =====================================================
# AB-21 — PUNTUACIÓN TEMÁTICA
# =====================================================

def puntuar(texto):

    """
    Valora coincidencias completas.

    No permite que palabras genéricas,
    como app o móvil, dominen el tema.
    """

    t = normalizar(texto)

    puntuaciones = []

    for cat in CATEGORIAS:

        fuertes = palabras_clave(
            cat[2]
        )

        debiles = [
            k for k in palabras_clave(cat[3])
            if k not in fuertes
        ]

        encontrados = [
            k for k in fuertes
            if coincide(t, k)
        ]

        secundarios = [
            k for k in debiles
            if coincide(t, k)
        ]

        if not encontrados and not secundarios:
            continue

        puntos = sum(
            10.0 + 1.5 * min(
                4,
                len(k.split())
            )
            for k in encontrados
        )

        puntos += sum(
            0.9 + 0.6 * min(
                3,
                len(k.split())
            )
            for k in secundarios
        )

        if (
            cat[0] == "movil"
            and not encontrados
        ):
            puntos *= 0.25

        if (
            cat[0] == "verificacion"
            and not encontrados
        ):
            puntos *= 0.50

        if puntos > 0:
            puntuaciones.append(
                (round(puntos, 2), cat)
            )

    return sorted(
        puntuaciones,
        key=lambda par: -par[0]
    )


# =====================================================
# CRONOMETRAR FRASES
# =====================================================

def frases_cronometradas(texto, duracion):

    """
    Estima los momentos del guion
    mediante su longitud.

    No realiza alineación exacta
    palabra a palabra.
    """

    frases = [
        s.strip()

        for s in re.split(
            r"(?<=[.!?;:])\s+",
            " ".join(texto.split())
        )

        if s.strip()
    ]

    pesos = [
        max(
            1,
            sum(
                max(2, len(palabra))
                for palabra in s.split()
            )
        )

        for s in frases
    ]

    if not pesos:
        raise ValueError(
            "El guion está vacío"
        )

    total = sum(pesos)

    inicio = 0.0

    resultado = []

    for frase, peso in zip(
        frases,
        pesos
    ):

        fin = (
            inicio
            + duracion * peso / total
        )

        resultado.append(
            (inicio, fin, frase)
        )

        inicio = fin

    return resultado


# =====================================================
# AB-21 — PLANIFICACIÓN INTELIGENTE
# =====================================================

def planificar(guion, tema, duracion):

    """
    Selecciona escenas relacionadas
    con el tema principal.

    No utiliza escenas con confianza
    temática cero.

    Si solo existe una categoría principal,
    utiliza menos tarjetas y muestra
    consejos diferentes.
    """

    frases = frases_cronometradas(
        guion,
        duracion
    )

    prioridades_tema = [
        (p, c)
        for p, c in puntuar(tema)
        if p >= 8
    ]

    prioridades_guion = [
        (p, c)
        for p, c in puntuar(guion)
        if p >= 8
    ]

    if prioridades_tema:
        principal = prioridades_tema[0]

    elif prioridades_guion:
        principal = prioridades_guion[0]

    else:
        # Mejor no insertar una animación
        # que no tenga relación comprobable.

        return []

    categorias_tema = {
        cat[0]
        for _, cat in prioridades_tema
    }

    monotema = (
        len(categorias_tema) <= 1
    )

    # ======================================
    # DETERMINAR MOMENTOS
    # ======================================

    if duracion < 13:
        tiempos = [0.50]

    elif duracion < 20:
        tiempos = [0.32, 0.72]

    elif monotema:
        tiempos = [0.32, 0.71]

    elif duracion < 29:
        tiempos = [0.25, 0.53, 0.80]

    else:
        tiempos = [
            0.20,
            0.43,
            0.66,
            0.85
        ]

    usados = {}

    mensajes_usados = set()

    escenas = []

    # ======================================
    # SELECCIONAR ESCENAS
    # ======================================

    for indice, fraccion in enumerate(tiempos):

        instante = max(
            2.85,
            round(
                duracion * fraccion,
                3
            )
        )

        if instante >= duracion - 1.3:
            continue

        j = min(
            range(len(frases)),
            key=lambda k: abs(
                (
                    frases[k][0]
                    + frases[k][1]
                ) / 2 - instante
            )
        )

        frase = frases[j][2]

        contexto = " ".join(
            f[2]
            for f in frases[
                max(0, j-1):
                min(len(frases), j+2)
            ]
        )

        locales = puntuar(
            frase
        )

        ampliadas = puntuar(
            contexto
        )

        cat = principal[1]

        valor_principal = principal[0]

        origen = (
            "tema"
            if prioridades_tema
            else "guion"
        )

        confianza = round(
            valor_principal * 0.70,
            2
        )

        # ==================================
        # BUSCAR ALTERNATIVAS RELEVANTES
        # ==================================

        alternativas = []

        for p, c in locales:

            if p >= 10:
                alternativas.append(
                    (p, c, "frase")
                )

        for p, c in ampliadas:

            existentes = {
                a[1][0]
                for a in alternativas
            }

            if (
                p >= 14
                and c[0] not in existentes
            ):
                alternativas.append(
                    (p, c, "contexto")
                )

        # ==================================
        # PRIORIZAR TEMA PRINCIPAL
        # ==================================

        if alternativas:

            alternativas.sort(
                key=lambda x: -x[0]
            )

            opciones_con_peso = []

            for puntos, candidata, fuente in alternativas:

                if (
                    candidata[0]
                    == principal[1][0]
                ):
                    bono = (
                        valor_principal * 0.45
                    )

                else:
                    bono = 0.0

                penalizacion = (
                    usados.get(
                        candidata[0],
                        0
                    ) * 5.0
                )

                opciones_con_peso.append(
                    (
                        puntos
                        + bono
                        - penalizacion,

                        puntos,
                        candidata,
                        fuente
                    )
                )

            opciones_con_peso.sort(
                key=lambda x: -x[0]
            )

            ganador = opciones_con_peso[0]

            if (
                ganador[2][0]
                == principal[1][0]

                or ganador[1] >= 15
            ):

                cat = ganador[2]

                confianza = round(
                    ganador[1],
                    2
                )

                origen = ganador[3]

        # ==================================
        # RECHAZAR ESCENAS POCO FIABLES
        # ==================================

        if (
            cat == GENERAL
            or confianza < 5
        ):
            continue

        # ==================================
        # EVITAR REPETICIONES
        # ==================================

        apariciones = usados.get(
            cat[0],
            0
        )

        if apariciones >= 2:
            continue

        pasos = cat[4]

        alternativas_mensaje = [
            mensaje
            for mensaje in pasos

            if (
                cat[0],
                mensaje
            ) not in mensajes_usados
        ]

        if not alternativas_mensaje:
            continue

        mensaje = alternativas_mensaje[0]

        # ==================================
        # DURACIÓN DE LA ESCENA
        # ==================================

        if indice + 1 < len(tiempos):

            siguiente = (
                duracion
                * tiempos[indice + 1]
            )

        else:
            siguiente = (
                duracion - 0.25
            )

        longitud = min(
            3.6,
            siguiente - instante - 0.3,
            duracion - instante - 0.25
        )

        if longitud < 1.5:
            continue

        # ==================================
        # ELEGIR TIPO DE RECURSO
        # ==================================

        fotografiables = {
            "qr",
            "wifi",
            "backup",
            "videollamadas",
            "password",
            "malware"
        }

        preferencia = "animacion"

        if (
            cat[0] in fotografiables

            and confianza >= 12

            and len(escenas) % 2 == 1
        ):

            preferencia = "foto"

        # ==================================
        # REGISTRAR USO
        # ==================================

        usados[cat[0]] = (
            apariciones + 1
        )

        mensajes_usados.add(
            (
                cat[0],
                mensaje
            )
        )

        escenas.append(
            {
                "inicio": round(
                    instante,
                    3
                ),

                "duracion": round(
                    longitud,
                    3
                ),

                "categoria": cat,

                "indice": indice,

                "frase": frase[:220],

                "contexto": contexto[:450],

                "confianza": confianza,

                "coincidencia": origen,

                "mensaje": mensaje,

                "preferencia": preferencia
            }
        )

    return escenas


# =====================================================
# EJECUTAR COMANDOS
# =====================================================

def ejecutar(comando, timeout=210):

    proceso = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        timeout=timeout
    )

    if proceso.returncode:

        raise RuntimeError(
            (
                proceso.stderr
                or str(comando)
            )[-900:]
        )

    return proceso.stdout


# =====================================================
# INSPECCIONAR VÍDEO
# =====================================================

def duracion_video(ruta):

    datos = json.loads(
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
            30
        )
    )

    pistas = datos.get(
        "streams",
        []
    )

    tiene_video = any(
        p.get("codec_type") == "video"
        and (
            p.get("width"),
            p.get("height")
        ) == (540, 960)

        for p in pistas
    )

    tiene_audio = any(
        p.get("codec_type") == "audio"
        for p in pistas
    )

    if not tiene_video or not tiene_audio:
        raise ValueError(
            "El Short debe contener "
            "vídeo 540x960 y audio"
        )

    return float(
        datos["format"]["duration"]
    )


# =====================================================
# FUENTES
# =====================================================

def fuente(tamano):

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


# =====================================================
# DIVIDIR TEXTO EN LÍNEAS
# =====================================================

def lineas_dibujo(
    draw,
    texto,
    f,
    ancho
):

    lineas = []
    actual = ""

    for palabra in texto.split():

        nuevo = (
            actual + " " + palabra
        ).strip()

        medida = draw.textbbox(
            (0, 0),
            nuevo,
            font=f
        )[2]

        if (
            actual
            and medida > ancho
        ):

            lineas.append(
                actual
            )

            actual = palabra

        else:
            actual = nuevo

    if actual:
        lineas.append(actual)

    return lineas[:3]


# =====================================================
# AB-21 — DIBUJAR TARJETA
# =====================================================

def dibujar_escena(escena, progreso):

    """
    Tarjetas legibles y diferentes
    para cada consejo.
    """

    cat = escena["categoria"]

    i = escena["indice"]

    paletas = [
        ("#081A2F", "#32D9E8"),
        ("#0D2030", "#73F5C2"),
        ("#161D37", "#FBBF70"),
        ("#131F35", "#A7B5FE")
    ]

    paleta = paletas[
        i % len(paletas)
    ]

    img = Image.new(
        "RGB",
        (W, H),
        paleta[0]
    )

    d = ImageDraw.Draw(
        img
    )

    # ======================================
    # FONDO
    # ======================================

    d.rounded_rectangle(
        (
            3, 3,
            W-4, H-4
        ),
        radius=16,
        outline=paleta[1],
        width=2,
        fill=paleta[0]
    )

    # ======================================
    # TÍTULO DE CATEGORÍA
    # ======================================

    titulo = cat[1]

    f_titulo = fuente(17)

    while (
        d.textbbox(
            (0, 0),
            titulo,
            font=f_titulo
        )[2] > W-44

        and f_titulo.size > 12
    ):

        f_titulo = fuente(
            f_titulo.size - 1
        )

    d.text(
        (W//2, 23),
        titulo,
        anchor="mm",
        font=f_titulo,
        fill="#FFFFFF"
    )

    d.line(
        (30, 42, W-30, 42),
        fill=paleta[1],
        width=2
    )

    # ======================================
    # CONSEJO PRINCIPAL
    # ======================================

    texto = escena["mensaje"]

    tipografia = fuente(24)

    filas = []

    for tamano in range(
        24,
        14,
        -1
    ):

        tipografia = fuente(
            tamano
        )

        filas = lineas_dibujo(
            d,
            texto,
            tipografia,
            W-94
        )

        cabe = all(
            d.textbbox(
                (0, 0),
                fila,
                font=tipografia
            )[2] <= W-94

            for fila in filas
        )

        if (
            len(filas) <= 2
            and cabe
        ):
            break

    paso = (
        tipografia.size + 8
    )

    primer_y = (
        82
        - (len(filas)-1) * paso / 2
    )

    for n, fila in enumerate(filas):

        d.text(
            (
                W//2,
                round(
                    primer_y + n*paso
                )
            ),
            fila,
            anchor="mm",
            font=tipografia,
            fill="#FFFFFF"
        )

    # ======================================
    # BARRA DE PROGRESO
    # ======================================

    d.rounded_rectangle(
        (35, 132, W-35, 140),
        radius=4,
        fill="#213B50"
    )

    avance = max(
        0.0,
        min(1.0, progreso)
    )

    ancho_barra = max(
        1,
        int(
            (W-70) * avance
        )
    )

    d.rounded_rectangle(
        (
            35,
            132,
            35 + ancho_barra,
            140
        ),
        radius=4,
        fill=paleta[1]
    )

    return img


# =====================================================
# CREAR ANIMACIÓN
# =====================================================

def crear_animacion(escena, salida):

    fps = 12

    comando = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-loglevel",
        "error",

        "-f",
        "rawvideo",

        "-pixel_format",
        "rgb24",

        "-video_size",
        f"{W}x{H}",

        "-framerate",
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

        str(salida)
    ]

    proceso = subprocess.Popen(
        comando,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    try:

        total = math.ceil(
            escena["duracion"] * fps
        )

        for frame in range(total):

            imagen = dibujar_escena(
                escena,

                frame / max(
                    1,
                    total-1
                )
            )

            proceso.stdin.write(
                imagen.tobytes()
            )

        proceso.stdin.close()

        error = proceso.stderr.read().decode(
            "utf-8",
            "replace"
        )

        if proceso.wait(timeout=90):

            raise RuntimeError(
                "FFmpeg animación: "
                + error[-600:]
            )

    except Exception:

        if proceso.poll() is None:
            proceso.kill()

        proceso.wait()

        raise

    finally:

        proceso.stderr.close()


# =====================================================
# CONSULTAS WEB
# =====================================================

def web_json(url, headers=None):

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            **(headers or {})
        }
    )

    with urllib.request.urlopen(
        req,
        timeout=12
    ) as respuesta:

        return json.loads(
            respuesta.read(1_500_000)
        )


# =====================================================
# VALIDACIÓN DE LICENCIAS
# =====================================================

def licencia(tipo):

    t = re.sub(
        "[^a-z0-9]",
        "",
        tipo.casefold()
    )

    dominio = (
        "publicdomain",
        "pd",
        "pdold",
        "pdus",
        "pdusgov",
        "pdusgovnasa",
        "pdnasa",
        "pdself",
        "pdart",
        "pdukgov"
    )

    if (
        t.startswith("cc0")
        or t in dominio
    ):
        return "dominio"

    if (
        t.startswith("ccby")
        and all(
            x not in t
            for x in (
                "sa",
                "nc",
                "nd"
            )
        )
    ):
        return "atribucion"

    return None


def texto_html(valor):

    return html.unescape(
        re.sub(
            "<[^>]*>",
            " ",
            valor or ""
        )
    ).strip()


# =====================================================
# BUSCAR IMÁGENES EN WIKIMEDIA
# =====================================================

def buscar_commons(cat, usadas):

    query = cat[5].split("|")[0]

    parametros = {
        "action": "query",
        "generator": "search",
        "gsrsearch": (
            "filetype:bitmap "
            + query
        ),
        "gsrnamespace": 6,
        "gsrlimit": 20,
        "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata",
        "iiurlwidth": 800,
        "format": "json",
        "formatversion": 2
    }

    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode(parametros)
    )

    paginas = web_json(
        url
    ).get(
        "query",
        {}
    ).get(
        "pages",
        []
    )

    pistas = palabras_clave(
        cat[5]
    )

    for pagina in paginas:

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

        titulo = normalizar(
            pagina.get(
                "title",
                ""
            )
        )

        if not any(
            coincide(titulo, p)
            for p in pistas
        ):
            continue

        bloqueos = (
            "logo",
            "icon",
            "poster",
            "cartoon",
            "flag"
        )

        if any(
            coincide(titulo, p)
            for p in bloqueos
        ):
            continue

        meta = (
            info.get("extmetadata")
            or {}
        )

        def campo(nombre):

            return texto_html(
                (
                    meta.get(nombre)
                    or {}
                ).get(
                    "value",
                    ""
                )
            )

        tipo = campo(
            "LicenseShortName"
        )

        autor = campo(
            "Artist"
        )

        url_lic = campo(
            "LicenseUrl"
        )

        clase = licencia(
            tipo
        )

        origen = (
            info.get(
                "descriptionurl"
            )
            or ""
        )

        enlace = (
            info.get("thumburl")
            or info.get("url")
            or ""
        )

        if (
            not clase

            or origen in usadas

            or not origen.startswith(
                "https://commons.wikimedia.org/"
            )

            or not enlace.startswith(
                "https://upload.wikimedia.org/"
            )
        ):
            continue

        if (
            clase == "atribucion"

            and (
                not autor
                or not url_lic.startswith(
                    "https://"
                )
            )
        ):
            continue

        return {
            "origen": "commons",

            "titulo": pagina.get(
                "title",
                "Imagen"
            ),

            "autor": (
                autor
                or "Wikimedia Commons"
            ),

            "licencia": tipo,

            "licencia_url": url_lic,

            "fuente": origen,

            "url": enlace,

            "host": "upload.wikimedia.org"
        }

    return None


# =====================================================
# BUSCAR VÍDEOS EN PEXELS
# =====================================================

def buscar_pexels(cat, usadas):

    token = os.environ.get(
        "PEXELS_API_KEY",
        ""
    ).strip()

    if not token:
        return None

    consulta = cat[5].split("|")[0]

    url = (
        "https://api.pexels.com/v1/videos/search?"
        + urllib.parse.urlencode(
            {
                "query": consulta,
                "per_page": 8
            }
        )
    )

    datos = web_json(
        url,
        {
            "Authorization": token
        }
    )

    for video in datos.get(
        "videos",
        []
    ):

        origen = video.get(
            "url",
            ""
        )

        if (
            origen in usadas
            or not origen.startswith(
                "https://www.pexels.com/video/"
            )
        ):
            continue

        archivos = [
            v

            for v in video.get(
                "video_files",
                []
            )

            if (
                v.get("file_type")
                == "video/mp4"

                and str(
                    v.get("link", "")
                ).startswith(
                    "https://videos.pexels.com/"
                )

                and 360 <= int(
                    v.get("height")
                    or 0
                ) <= 1080
            )
        ]

        if not archivos:
            continue

        seleccionado = min(
            archivos,

            key=lambda f: abs(
                int(f["height"]) - 720
            )
        )

        return {
            "origen": "pexels",

            "titulo": cat[1],

            "autor": (
                (
                    video.get("user")
                    or {}
                ).get("name")
                or "Pexels"
            ),

            "licencia": "Pexels License",

            "licencia_url": (
                "https://www.pexels.com/license/"
            ),

            "fuente": origen,

            "url": seleccionado["link"],

            "host": "videos.pexels.com"
        }

    return None


# =====================================================
# DESCARGAR RECURSOS
# =====================================================

def descargar(
    asset,
    ruta,
    maximo=14_000_000
):

    url = asset["url"]

    host = urllib.parse.urlsplit(
        url
    )

    if (
        host.scheme != "https"

        or host.hostname != asset["host"]
    ):
        raise ValueError(
            "Dominio de descarga no autorizado"
        )

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA
        }
    )

    with urllib.request.urlopen(
        req,
        timeout=25
    ) as respuesta:

        final = urllib.parse.urlsplit(
            respuesta.geturl()
        )

        if (
            final.scheme != "https"

            or final.hostname != asset["host"]
        ):
            raise ValueError(
                "Redirección no autorizada"
            )

        total = 0

        with ruta.open("wb") as fichero:

            while True:

                bloque = respuesta.read(
                    262144
                )

                if not bloque:
                    break

                total += len(bloque)

                if total > maximo:
                    raise ValueError(
                        "Archivo externo demasiado grande"
                    )

                fichero.write(bloque)

    if total < 2000:
        raise ValueError(
            "Archivo externo incompleto"
        )


# =====================================================
# PREPARAR FOTOGRAFÍA
# =====================================================

def preparar_foto(
    asset,
    salida,
    carpeta,
    duracion
):

    bruto = (
        carpeta / "recurso_foto.bin"
    )

    jpg = (
        carpeta / "recurso_foto.jpg"
    )

    descargar(
        asset,
        bruto,
        8_000_000
    )

    with Image.open(
        io.BytesIO(
            bruto.read_bytes()
        )
    ) as imagen:

        if (
            imagen.format not in (
                "JPEG",
                "PNG"
            )

            or min(imagen.size) < 260
        ):

            raise ValueError(
                "Foto no válida"
            )

        imagen = ImageOps.exif_transpose(
            imagen
        )

        imagen = ImageOps.fit(
            imagen.convert("RGB"),
            (W, H),
            Image.Resampling.LANCZOS
        )

        imagen.save(
            jpg,
            quality=90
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
            str(duracion),

            "-vf",
            "format=yuv420p",

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-pix_fmt",
            "yuv420p",

            str(salida)
        ],
        120
    )


# =====================================================
# PREPARAR CLIP
# =====================================================

def preparar_clip(
    asset,
    salida,
    carpeta,
    duracion
):

    bruto = (
        carpeta / "recurso_video.mp4"
    )

    descargar(
        asset,
        bruto,
        14_000_000
    )

    filtro = (
        f"fps=24,"
        f"scale={W}:{H}:"
        f"force_original_aspect_ratio=increase,"
        f"crop={W}:{H},"
        f"setsar=1,"
        f"format=yuv420p"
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
            str(duracion),

            "-vf",
            filtro,

            "-an",

            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-pix_fmt",
            "yuv420p",

            str(salida)
        ],
        180
    )

    info = json.loads(
        ejecutar(
            [
                "ffprobe",
                "-v",
                "error",

                "-show_entries",
                "format=duration",

                "-of",
                "json",

                str(salida)
            ],
            30
        )
    )

    duracion_real = float(
        info.get(
            "format",
            {}
        ).get(
            "duration"
        )
        or 0
    )

    if duracion_real < duracion - 0.35:

        raise ValueError(
            "Clip descargado demasiado corto"
        )


# =====================================================
# CRÉDITOS
# =====================================================

def linea_credito(asset):

    if asset["origen"] == "pexels":

        return (
            f"Pexels — {asset['autor']}: "
            f"{asset['fuente']}"
        )

    partes = [
        asset.get(
            k,
            ""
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

    return (
        "Wikimedia Commons: "
        + " — ".join(partes)
    )


# =====================================================
# ACTUALIZAR CRÉDITOS
# =====================================================

def actualizar_creditos(
    descripcion,
    previos,
    recursos
):

    previos = previos.strip()

    if normalizar(previos).startswith(
        "sin imagenes externas"
    ):
        previos = ""

    fuentes_previas = re.findall(
        r"(?m)^Fuente:\s*(https://\S+)",
        previos
    )

    if (
        previos

        and not fuentes_previas

        and not previos.startswith(
            (
                "Pexels — ",
                "Wikimedia Commons: "
            )
        )
    ):

        raise ValueError(
            "Créditos previos con formato desconocido"
        )

    nuevos = [
        linea_credito(recurso)

        for recurso in recursos

        if recurso
    ]

    nuevos = list(
        dict.fromkeys(nuevos)
    )

    conjunto = "\n".join(
        x for x in (
            previos,
            *nuevos
        )
        if x
    ).strip()

    pendientes = []

    for bloque in re.split(
        r"(?m)(?=^Archivo:\s*)",
        previos
    ):

        if not bloque.lstrip().startswith(
            "Archivo:"
        ):
            continue

        datos = {}

        for linea in bloque.splitlines():

            clave, separador, valor = (
                linea.partition(":")
            )

            if separador:

                datos[
                    clave.strip().casefold()
                ] = valor.strip()

        origen = datos.get(
            "fuente",
            ""
        )

        if (
            origen
            and origen not in descripcion
        ):

            pendientes.append(
                f"Archivo: {datos.get('archivo', 'Imagen')} | "
                f"Autor: {datos.get('autor') or 'Wikimedia Commons'} | "
                f"Licencia: {datos.get('licencia', '')} | "
                f"Licencia URL: {datos.get('licencia url', '')} | "
                f"Fuente: {origen}"
            )

    for recurso in recursos:

        if (
            recurso
            and recurso["fuente"] not in descripcion
        ):

            pendientes.append(
                linea_credito(recurso)
            )

    pendientes = list(
        dict.fromkeys(pendientes)
    )

    nueva_desc = descripcion.rstrip()

    if pendientes:

        nueva_desc += (
            "\n\nCréditos de imágenes y clips:\n"
            + "\n".join(pendientes)
        )

    if len(nueva_desc) > 4800:

        raise ValueError(
            "La descripción no admite tantos créditos"
        )

    return (
        nueva_desc + "\n",

        (
            conjunto
            or "Sin imágenes externas."
        ) + "\n"
    )


# =====================================================
# MONTAR ESCENAS EN EL SHORT
# =====================================================

def montar(
    original,
    escenas,
    resultado,
    duracion
):

    comando = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-loglevel",
        "error",

        "-i",
        str(original)
    ]

    for escena in escenas:

        comando += [
            "-i",
            str(escena["archivo"])
        ]

    filtros = []

    previo = "[0:v]"

    for n, escena in enumerate(
        escenas,
        1
    ):

        ini = escena["inicio"]

        fin = (
            escena["inicio"]
            + escena["duracion"]
        )

        # Ocultar la imagen anterior
        # únicamente detrás de la tarjeta.

        filtros.append(
            f"{previo}"
            f"drawbox=x=0:y=55:w=540:h=260:"
            f"color=0x081726@1.0:t=fill:"
            f"enable='between(t,{ini:.3f},{fin:.3f})'"
            f"[b{n}]"
        )

        filtros.append(
            f"[{n}:v]"
            f"setpts=PTS-STARTPTS+{ini:.3f}/TB"
            f"[r{n}]"
        )

        filtros.append(
            f"[b{n}][r{n}]"
            f"overlay=x={X}:y={Y}:"
            f"enable='between(t,{ini:.3f},{fin:.3f})':"
            f"eof_action=pass:"
            f"repeatlast=0"
            f"[v{n}]"
        )

        previo = f"[v{n}]"

    ejecutar(
        comando + [
            "-filter_complex",
            ";".join(filtros),

            "-map",
            previo,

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
            f"{duracion:.3f}",

            "-movflags",
            "+faststart",

            str(resultado)
        ],
        420
    )

    nueva_duracion = duracion_video(
        resultado
    )

    if abs(
        nueva_duracion - duracion
    ) > 0.5:

        raise RuntimeError(
            "La duración cambió al montar las escenas"
        )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        required=True,
        choices=[
            "alerta_binaria"
        ]
    )

    args = parser.parse_args()

    # ======================================
    # PROTEGER LOS DEMÁS CANALES
    # ======================================

    if os.getenv(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise RuntimeError(
            "El motor visual solo funciona "
            "con Alerta Binaria"
        )

    # ======================================
    # COMPROBAR ARCHIVOS
    # ======================================

    for fichero in (
        VIDEO,
        GUION,
        DESC
    ):

        if not fichero.is_file():

            raise FileNotFoundError(
                f"Falta {fichero.relative_to(BASE)}"
            )

    # ======================================
    # LEER ARCHIVOS
    # ======================================

    texto = GUION.read_text(
        encoding="utf-8"
    ).strip()

    tema = (
        TEMA.read_text(
            encoding="utf-8"
        ).strip()

        if TEMA.is_file()

        else ""
    )

    descripcion = DESC.read_text(
        encoding="utf-8"
    ).strip()

    previos = (
        CRED.read_text(
            encoding="utf-8"
        )

        if CRED.is_file()

        else ""
    )

    if not texto or not descripcion:

        raise ValueError(
            "Guion o descripción vacíos"
        )

    # ======================================
    # DURACIÓN ORIGINAL
    # ======================================

    duracion = duracion_video(
        VIDEO
    )

    if not 8 <= duracion <= 180:

        raise ValueError(
            "Duración del Short no admitida"
        )

    # ======================================
    # AB-21 — PLANIFICAR ESCENAS
    # ======================================

    plan = planificar(
        texto,
        tema,
        duracion
    )

    # ======================================
    # PREPARAR INFORME
    # ======================================

    informe = {
        "canal": "alerta_binaria",

        "fase": "AB-21",

        "duracion": round(
            duracion,
            2
        ),

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "escenas": [],

        "clips": 0,

        "fotos": 0,

        "animaciones": 0,

        "avisos": [],

        "subtitulos_y_minijuego": "conservados",

        "sincronizacion": "estimada_por_guion",

        "zona_recursos": "x30..510,y70..224"
    }

    if not plan:

        informe["avisos"].append(
            "Sin coincidencias suficientes: "
            "no se insertan tarjetas genéricas"
        )

    # ======================================
    # RECURSOS YA UTILIZADOS
    # ======================================

    usadas = set(
        re.findall(
            r"https://(?:commons\.wikimedia\.org|"
            r"www\.pexels\.com)/[^\s]+",
            previos
        )
    )

    # ======================================
    # GENERAR ESCENAS
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="ab21_",
        dir=VIDEO.parent
    ) as temporal:

        carpeta = Path(
            temporal
        )

        escenas = []

        recursos = []

        for n, escena in enumerate(plan):

            archivo = (
                carpeta / f"escena_{n}.mp4"
            )

            preferencia = escena[
                "preferencia"
            ]

            recurso = None

            # ==================================
            # RECURSOS EXTERNOS
            # ==================================

            if (
                preferencia in (
                    "foto",
                    "clip"
                )

                and escena["categoria"] != GENERAL

                and os.getenv(
                    "AB_SIN_EXTERNOS"
                ) != "1"
            ):

                try:

                    if preferencia == "foto":

                        recurso = buscar_commons(
                            escena["categoria"],
                            usadas
                        )

                        if recurso:

                            preparar_foto(
                                recurso,
                                archivo,
                                carpeta,
                                escena["duracion"]
                            )

                    else:

                        recurso = buscar_pexels(
                            escena["categoria"],
                            usadas
                        )

                        if recurso:

                            preparar_clip(
                                recurso,
                                archivo,
                                carpeta,
                                escena["duracion"]
                            )

                except Exception as error:

                    informe["avisos"].append(
                        "Recurso externo descartado: "
                        + str(error)[:150]
                    )

                    recurso = None

            # ==================================
            # ANIMACIÓN DE RESPALDO
            # ==================================

            if recurso:
                tipo = preferencia

            else:
                tipo = "animacion"

                crear_animacion(
                    escena,
                    archivo
                )

            # ==================================
            # REGISTRAR RECURSO
            # ==================================

            if recurso:

                usadas.add(
                    recurso["fuente"]
                )

            contador = {
                "clip": "clips",
                "foto": "fotos",
                "animacion": "animaciones"
            }

            informe[
                contador[tipo]
            ] += 1

            escenas.append(
                {
                    **escena,
                    "archivo": archivo
                }
            )

            recursos.append(
                recurso
            )

            # ==================================
            # REGISTRAR ESCENA EN INFORME
            # ==================================

            informe["escenas"].append(
                {
                    "inicio": escena["inicio"],

                    "duracion": escena["duracion"],

                    "tipo": tipo,

                    "concepto": escena[
                        "categoria"
                    ][0],

                    "frase": escena["frase"],

                    "coincidencia": escena[
                        "coincidencia"
                    ],

                    "mensaje": escena["mensaje"],

                    "confianza": escena["confianza"],

                    "fuente": (
                        recurso["fuente"]

                        if recurso

                        else "generado_localmente"
                    )
                }
            )

        # ======================================
        # ACTUALIZAR CRÉDITOS
        # ======================================

        (
            nueva_desc,
            nuevos_creditos
        ) = actualizar_creditos(
            descripcion,
            previos,
            recursos
        )

        # ======================================
        # MONTAR VÍDEO
        # ======================================

        if escenas:

            resultado = (
                carpeta / "short_con_visuales.mp4"
            )

            montar(
                VIDEO,
                escenas,
                resultado,
                duracion
            )

            os.replace(
                resultado,
                VIDEO
            )

        # ======================================
        # GUARDAR DESCRIPCIÓN Y CRÉDITOS
        # ======================================

        DESC.write_text(
            nueva_desc,
            encoding="utf-8"
        )

        CRED.write_text(
            nuevos_creditos,
            encoding="utf-8"
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        f"AB-21: {informe['clips']} clips, "
        f"{informe['fotos']} fotos, "
        f"{informe['animaciones']} animaciones. "
        "Audio y minijuego conservados.",
        flush=True
    )


if __name__ == "__main__":
    main()
