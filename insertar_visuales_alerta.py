"""
AB-26 — Motor visual inteligente de Alerta Binaria.

Mejoras:
- Excluye la despedida promocional del análisis.
- Reconoce chats y mensajes de desconocidos.
- Prioriza el tema principal del vídeo.
- Evita escenas genéricas sin evidencia.
- Utiliza consejos diferentes en escenas repetidas.
- Conserva el audio y el minijuego.
- Mantiene el informe compatible con AB-8.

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
    "AlertaBinaria/26.0 (educacion digital)"
)


# =====================================================
# CATEGORÍAS VISUALES
# =====================================================

# Formato:
# ID, título, términos principales,
# términos secundarios, consejos y búsquedas.

CATEGORIAS = [

    (
        "chats_desconocidos",
        "CHAT CON DESCONOCIDOS",

        "chat con desconocidos|"
        "chats con desconocidos|"
        "chats de desconocidos|"
        "chat de desconocidos|"
        "conversaciones con desconocidos|"
        "mensaje de desconocido|"
        "mensajes de desconocidos|"
        "te escribe un desconocido|"
        "hablar con desconocidos|"
        "personas que no conoces|"
        "perfiles desconocidos",

        "chat|chats|conversacion|conversaciones|"
        "desconocido|desconocidos|desconocida|"
        "desconocidas|no conoces|"
        "perfil desconocido|quien te escribe",

        (
            "REVISA QUIÉN TE ESCRIBE",
            "NO COMPARTAS DATOS",
            "BLOQUEA SI INSISTE"
        ),

        ""
    ),

    (
        "verificacion",
        "CÓDIGO DE VERIFICACIÓN",

        "codigo de verificacion|"
        "codigos de verificacion|"
        "codigo de confirmacion|"
        "codigos de confirmacion|"
        "codigo temporal|codigos temporales|"
        "codigo de acceso|doble factor|"
        "dos factores|2fa|mfa|"
        "app autenticadora|autenticacion|otp",

        "codigo|codigos|verificacion|"
        "confirmacion|inicio de sesion",

        (
            "NO COMPARTAS CÓDIGOS",
            "REVISA QUIÉN LO PIDE",
            "ENTRA POR TU CUENTA"
        ),

        "smartphone|mobile phone"
    ),

    (
        "qr",
        "CÓDIGO QR",

        "codigo qr|codigos qr|"
        "quishing|qr fraudulento",

        "qr|escanear|escaneo",

        (
            "REVISA EL CÓDIGO",
            "MIRA LA URL",
            "NO FACILITES DATOS"
        ),

        "qr code|qrcode"
    ),

    (
        "phishing",
        "CORREO SOSPECHOSO",

        "phishing|correo falso|"
        "correo fraudulento|"
        "correo sospechoso|"
        "email falso|email fraudulento",

        "correo|email|remitente|"
        "bandeja de entrada",

        (
            "REVISA EL REMITENTE",
            "EVITA EL ENLACE",
            "ABRE LA WEB OFICIAL"
        ),

        "laptop|computer"
    ),

    (
        "sms",
        "MENSAJE SOSPECHOSO",

        "smishing|sms falso|"
        "sms fraudulento|"
        "mensaje de texto fraudulento|"
        "mensaje falso|mensaje fraudulento",

        "sms|mensaje de texto|"
        "notificacion de sms",

        (
            "REVISA EL MENSAJE",
            "NO SIGAS EL ENLACE",
            "VERIFICA POR TU CUENTA"
        ),

        "smartphone|mobile phone"
    ),

    (
        "suplantacion",
        "POSIBLE SUPLANTACIÓN",

        "suplantacion|proveedor falso|"
        "proveedores falsos|identidad falsa|"
        "se hacen pasar|haciendose pasar|"
        "robo de identidad|falso banco|"
        "vishing|estafa|fraude",

        "presion|urgente|suplantar|"
        "verifica la identidad",

        (
            "DESCONFÍA DE LAS PRISAS",
            "VERIFICA LA FUENTE",
            "USA EL CANAL OFICIAL"
        ),

        "smartphone|mobile phone"
    ),

    (
        "password",
        "CLAVES SEGURAS",

        "contrasena|contrasenas|"
        "password|passwords|"
        "gestor de claves|clave de acceso|"
        "passkey|credenciales",

        "clave|claves|inicio de sesion",

        (
            "USA UNA CLAVE ÚNICA",
            "ELIGE UN GESTOR",
            "ACTIVA DOBLE FACTOR"
        ),

        "keyboard|laptop"
    ),

    (
        "wifi",
        "WIFI SEGURA",

        "wifi|wi fi|router|"
        "red inalambrica|red publica",

        "conexion inalambrica|"
        "punto de acceso",

        (
            "COMPRUEBA LA RED",
            "REVISA EL ROUTER",
            "PROTEGE TUS DATOS"
        ),

        "router|wireless"
    ),

    (
        "malware",
        "ARCHIVO SOSPECHOSO",

        "malware|ransomware|troyano|"
        "virus informatico|software malicioso",

        "descarga sospechosa|"
        "archivo adjunto|software desconocido",

        (
            "REVISA EL ARCHIVO",
            "NO LO EJECUTES",
            "ACTUALIZA EL EQUIPO"
        ),

        "computer|laptop"
    ),

    (
        "backup",
        "COPIA DE SEGURIDAD",

        "backup|copia de seguridad|"
        "copias de seguridad|respaldo de datos",

        "restaurar datos|respaldo|"
        "recuperar archivos",

        (
            "GUARDA UNA COPIA",
            "PROTEGE EL RESPALDO",
            "PRUEBA RESTAURARLA"
        ),

        "hard drive|storage"
    ),

    (
        "privacidad",
        "PROTEGE TUS DATOS",

        "privacidad|datos personales|"
        "permisos de apps|datos privados|"
        "informacion personal|rastreadores",

        "permisos|datos|ubicacion",

        (
            "REVISA PERMISOS",
            "LIMITA EL ACCESO",
            "PROTEGE TUS DATOS"
        ),

        ""
    ),

    (
        "actualizaciones",
        "MANTENTE ACTUALIZADO",

        "actualizacion|actualizaciones|"
        "parche de seguridad|vulnerabilidad",

        "actualiza|instala parches|version",

        (
            "REVISA VERSIONES",
            "INSTALA PARCHES",
            "ACTUALIZA EL EQUIPO"
        ),

        "laptop|computer"
    ),

    (
        "videollamadas",
        "VIDEOLLAMADAS",

        "videollamada|videoconferencia|"
        "reunion virtual|reuniones virtuales|"
        "zoom|teams",

        "webcam|microfono|camara",

        (
            "REVISA EL ENLACE",
            "CONTROLA LA CÁMARA",
            "VERIFICA PERMISOS"
        ),

        "laptop|webcam"
    ),

    (
        "movil",
        "SEGURIDAD MÓVIL",

        "smartphone|telefono movil|"
        "aplicacion movil|seguridad del movil",

        "movil|telefono|aplicacion|app",

        (
            "REVISA LA APP",
            "ACTUALIZA EL MÓVIL",
            "CUIDA TUS DATOS"
        ),

        "smartphone|mobile phone"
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
# AB-26 — DESPEDIDAS AUTOMÁTICAS
# =====================================================

CIERRES_CANAL = (

    "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital.",

    "Sigue a Alerta Binaria para proteger mejor tu privacidad.",

    "Descubre más consejos de ciberseguridad en Alerta Binaria.",
)


# =====================================================
# ELIMINAR CIERRE PROMOCIONAL DEL ANÁLISIS
# =====================================================

def quitar_cierre(guion):

    texto = guion.strip()

    for cierre in CIERRES_CANAL:

        if texto.casefold().endswith(
            cierre.casefold()
        ):

            cuerpo = texto[
                :-len(cierre)
            ].strip()

            if cuerpo:
                return cuerpo, cierre

    return texto, ""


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


# =====================================================
# OBTENER PALABRAS CLAVE
# =====================================================

def palabras_clave(cadena):

    return list(
        dict.fromkeys(
            normalizar(x)
            for x in cadena.split("|")
            if x.strip()
        )
    )


# =====================================================
# COMPROBAR COINCIDENCIA
# =====================================================

def coincide(texto, clave):

    return (
        " " + clave + " "
    ) in (
        " " + normalizar(texto) + " "
    )


# =====================================================
# AB-26 — PUNTUACIÓN TEMÁTICA
# =====================================================

def puntuar(texto):

    limpio = normalizar(texto)

    resultados = []

    for cat in CATEGORIAS:

        fuertes = [
            k
            for k in palabras_clave(cat[2])
            if coincide(limpio, k)
        ]

        debiles = [
            k
            for k in palabras_clave(cat[3])
            if coincide(limpio, k)
        ]

        # Las palabras genéricas por sí solas
        # no permiten seleccionar una escena.

        if not fuertes:
            continue

        puntos = sum(
            10.0 + 1.5 * min(
                4,
                len(k.split())
            )
            for k in fuertes
        )

        puntos += sum(
            0.8 + 0.25 * len(k.split())
            for k in debiles
        )

        resultados.append(
            (
                round(puntos, 2),
                cat
            )
        )

    return sorted(
        resultados,
        key=lambda e: -e[0]
    )


# =====================================================
# ESTIMAR TIEMPOS DE LAS FRASES
# =====================================================

def frases_cronometradas(texto, duracion):

    frases = [
        s.strip()

        for s in re.split(
            r"(?<=[.!?;:])\s+",
            " ".join(texto.split())
        )

        if s.strip()
    ]

    if not frases:
        raise ValueError(
            "La narración está vacía"
        )

    pesos = [
        max(
            1,
            sum(
                max(2, len(p))
                for p in s.split()
            )
        )
        for s in frases
    ]

    suma = sum(pesos)

    resultado = []
    inicio = 0.0

    for frase, peso in zip(
        frases,
        pesos
    ):

        fin = (
            inicio
            + duracion * peso / suma
        )

        resultado.append(
            (
                inicio,
                fin,
                frase
            )
        )

        inicio = fin

    return resultado


# =====================================================
# AB-26 — PLANIFICAR ESCENAS
# =====================================================

def planificar(guion, tema, duracion):

    # ======================================
    # QUITAR DESPEDIDA PROMOCIONAL
    # ======================================

    cuerpo, cierre = quitar_cierre(
        guion
    )

    if not cuerpo:
        return []

    # El cierre sigue ocupando tiempo en el audio,
    # pero ya no influye en la elección de escenas.

    peso_cuerpo = sum(
        max(2, len(p))
        for p in cuerpo.split()
    )

    peso_total = sum(
        max(2, len(p))
        for p in guion.split()
    )

    duracion_cuerpo = (
        duracion
        * peso_cuerpo
        / max(1, peso_total)
    )

    duracion_cuerpo = min(
        duracion,
        max(
            2.0,
            duracion_cuerpo
        )
    )

    frases = frases_cronometradas(
        cuerpo,
        duracion_cuerpo
    )

    # ======================================
    # CATEGORÍAS DEL TEMA
    # ======================================

    tema_cats = [
        (p, cat)
        for p, cat in puntuar(tema)
        if p >= 10
    ]

    # ======================================
    # CATEGORÍAS DEL CUERPO
    # ======================================

    cuerpo_cats = [
        (p, cat)
        for p, cat in puntuar(cuerpo)
        if p >= 10
    ]

    # ======================================
    # PRIORIZAR TEMA
    # ======================================

    if tema_cats:

        principal = tema_cats[0]
        origen_principal = "tema"

    elif cuerpo_cats:

        principal = cuerpo_cats[0]
        origen_principal = "narracion"

    else:

        # No inventar una categoría genérica
        # cuando no hay coincidencias fiables.

        return []

    # ======================================
    # DETERMINAR NÚMERO DE ESCENAS
    # ======================================

    monotema = (
        len(tema_cats) <= 1
    )

    if duracion_cuerpo < 12:

        proporciones = [0.43]

    elif monotema:

        proporciones = [
            0.32,
            0.70
        ]

    elif duracion_cuerpo < 29:

        proporciones = [
            0.25,
            0.53,
            0.78
        ]

    else:

        proporciones = [
            0.20,
            0.42,
            0.65,
            0.83
        ]

    usados = {}
    consejos_usados = set()

    escenas = []

    # ======================================
    # ANALIZAR CADA MOMENTO
    # ======================================

    for indice, fraccion in enumerate(
        proporciones
    ):

        inicio = max(
            2.85,
            duracion_cuerpo * fraccion
        )

        if inicio >= duracion_cuerpo - 1.7:
            continue

        def centro(f):
            return (
                f[0] + f[1]
            ) / 2

        j = min(
            range(len(frases)),
            key=lambda k: abs(
                centro(frases[k])
                - inicio
            )
        )

        frase = frases[j][2]

        contexto = " ".join(
            f[2]
            for f in frases[
                max(0, j - 1):
                min(len(frases), j + 2)
            ]
        )

        cat = principal[1]

        confianza = principal[0]

        origen = origen_principal

        # ==================================
        # CATEGORÍAS ALTERNATIVAS
        # ==================================

        # Solo se permite cambiar de categoría
        # si también está presente en el tema.

        if len(tema_cats) > 1:

            candidatos = []

            for puntos_locales, candidata in puntuar(
                contexto
            ):

                puntos_tema = next(
                    (
                        p
                        for p, c in tema_cats
                        if c[0] == candidata[0]
                    ),
                    0
                )

                if (
                    puntos_tema
                    and puntos_locales >= 10
                ):

                    penalizacion = (
                        5
                        * usados.get(
                            candidata[0],
                            0
                        )
                    )

                    candidatos.append(
                        (
                            puntos_tema * 0.6
                            + puntos_locales
                            - penalizacion,

                            puntos_tema,

                            candidata
                        )
                    )

            if candidatos:

                _, confianza, cat = max(
                    candidatos,
                    key=lambda e: e[0]
                )

                origen = "tema_y_contexto"

        # ==================================
        # RECHAZAR ESCENAS DÉBILES
        # ==================================

        if (
            confianza < 8
            or usados.get(
                cat[0],
                0
            ) >= 2
        ):
            continue

        # ==================================
        # EVITAR CONSEJOS REPETIDOS
        # ==================================

        opciones = [
            x
            for x in cat[4]
            if (
                cat[0],
                x
            ) not in consejos_usados
        ]

        if not opciones:
            continue

        # ==================================
        # DURACIÓN DE CADA ESCENA
        # ==================================

        if indice + 1 < len(proporciones):

            siguiente = (
                duracion_cuerpo
                * proporciones[indice + 1]
            )

        else:

            siguiente = (
                duracion_cuerpo - 0.25
            )

        longitud = min(
            3.6,
            siguiente - inicio - 0.3,
            duracion_cuerpo - inicio - 0.25
        )

        if longitud < 1.5:
            continue

        mensaje = opciones[0]

        # ==================================
        # REGISTRAR USOS
        # ==================================

        usados[cat[0]] = (
            usados.get(cat[0], 0) + 1
        )

        consejos_usados.add(
            (
                cat[0],
                mensaje
            )
        )

        # ==================================
        # ELEGIR RECURSO VISUAL
        # ==================================

        fotografiables = {
            "qr",
            "wifi",
            "backup",
            "videollamadas",
            "malware",
            "password"
        }

        if (
            cat[0] in fotografiables
            and confianza >= 12
            and len(escenas) % 2 == 1
        ):
            preferencia = "foto"

        else:
            preferencia = "animacion"

        escenas.append(
            {
                "inicio": round(
                    inicio,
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

                "confianza": round(
                    confianza,
                    2
                ),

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
            "El Short necesita vídeo "
            "540x960 y audio"
        )

    return float(
        datos["format"]["duration"]
    )


# =====================================================
# FUENTES DE TEXTO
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
# DIBUJAR TARJETA VISUAL
# =====================================================

def dibujar_escena(escena, progreso):

    cat = escena["categoria"]

    indice = escena["indice"]

    paletas = [
        ("#081A2F", "#32D9E8"),
        ("#0D2030", "#73F5C2"),
        ("#161D37", "#FBBF70"),
        ("#131F35", "#A7B5FE")
    ]

    paleta = paletas[
        indice % len(paletas)
    ]

    img = Image.new(
        "RGB",
        (W, H),
        paleta[0]
    )

    d = ImageDraw.Draw(
        img
    )

    d.rounded_rectangle(
        (
            3, 3,
            W - 4, H - 4
        ),
        radius=16,
        outline=paleta[1],
        width=2,
        fill=paleta[0]
    )

    # ======================================
    # TÍTULO
    # ======================================

    titulo = cat[1]

    f_titulo = fuente(18)

    while (
        d.textbbox(
            (0, 0),
            titulo,
            font=f_titulo
        )[2] > W - 44

        and f_titulo.size > 12
    ):

        f_titulo = fuente(
            f_titulo.size - 1
        )

    d.text(
        (W // 2, 22),
        titulo,
        anchor="mm",
        font=f_titulo,
        fill="#FFFFFF"
    )

    d.line(
        (28, 41, W - 28, 41),
        fill=paleta[1],
        width=2
    )

    # ======================================
    # CONSEJO PRINCIPAL
    # ======================================

    mensaje = escena["mensaje"]

    for tam in range(
        24,
        13,
        -1
    ):

        f = fuente(tam)

        filas = lineas_dibujo(
            d,
            mensaje,
            f,
            W - 90
        )

        cabe = all(
            d.textbbox(
                (0, 0),
                s,
                font=f
            )[2] <= W - 90

            for s in filas
        )

        if (
            len(filas) <= 2
            and cabe
        ):
            break

    paso = tam + 8

    centro = 83

    for n, fila in enumerate(filas):

        d.text(
            (
                W // 2,
                round(
                    centro
                    + (
                        n - (len(filas) - 1) / 2
                    ) * paso
                )
            ),
            fila,
            anchor="mm",
            font=f,
            fill="#FFFFFF"
        )

    # ======================================
    # BARRA ANIMADA
    # ======================================

    d.rounded_rectangle(
        (
            35, 131,
            W - 35, 139
        ),
        radius=4,
        fill="#243A51"
    )

    avance = min(
        1,
        max(0, progreso)
    )

    d.rounded_rectangle(
        (
            35,
            131,
            35 + max(
                1,
                int(
                    (W - 70) * avance
                )
            ),
            139
        ),
        radius=4,
        fill=paleta[1]
    )

    return img


# =====================================================
# GENERAR ANIMACIÓN LOCAL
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

            img = dibujar_escena(
                escena,

                frame / max(
                    1,
                    total - 1
                )
            )

            proceso.stdin.write(
                img.tobytes()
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
# PETICIONES WEB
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
            respuesta.read(
                1_500_000
            )
        )


# =====================================================
# COMPROBAR LICENCIAS
# =====================================================

def licencia(tipo):

    t = re.sub(
        "[^a-z0-9]",
        "",
        tipo.casefold()
    )

    dominios = (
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
        or t in dominios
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


# =====================================================
# LIMPIAR METADATOS HTML
# =====================================================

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
        + urllib.parse.urlencode(
            parametros
        )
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

        fuente_origen = (
            info.get("descriptionurl")
            or ""
        )

        enlace = (
            info.get("thumburl")
            or info.get("url")
            or ""
        )

        if (
            not clase
            or fuente_origen in usadas
            or not fuente_origen.startswith(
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

            "fuente": fuente_origen,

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
                v.get("file_type") == "video/mp4"
                and str(
                    v.get(
                        "link",
                        ""
                    )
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

        with ruta.open(
            "wb"
        ) as fichero:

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

                fichero.write(
                    bloque
                )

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
# CRÉDITOS DE RECURSOS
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
        x
        for x in (
            previos,
            *nuevos
        )
        if x
    ).strip()

    pendientes = []

    # ======================================
    # RESPETAR CRÉDITOS ANTERIORES
    # ======================================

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

        fuente_origen = datos.get(
            "fuente",
            ""
        )

        if (
            fuente_origen
            and fuente_origen not in descripcion
        ):

            pendientes.append(
                f"Archivo: {datos.get('archivo', 'Imagen')} | "
                f"Autor: {datos.get('autor') or 'Wikimedia Commons'} | "
                f"Licencia: {datos.get('licencia', '')} | "
                f"Licencia URL: {datos.get('licencia url', '')} | "
                f"Fuente: {fuente_origen}"
            )

    # ======================================
    # AÑADIR RECURSOS NUEVOS
    # ======================================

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

        inicio = escena["inicio"]

        fin = (
            escena["inicio"]
            + escena["duracion"]
        )

        # Oculta únicamente el fondo
        # situado detrás de la tarjeta.

        filtros.append(
            f"{previo}"
            f"drawbox=x=0:y=55:w=540:h=260:"
            f"color=0x081726@1.0:t=fill:"
            f"enable='between(t,{inicio:.3f},{fin:.3f})'"
            f"[b{n}]"
        )

        filtros.append(
            f"[{n}:v]"
            f"setpts=PTS-STARTPTS+{inicio:.3f}/TB"
            f"[r{n}]"
        )

        filtros.append(
            f"[b{n}][r{n}]"
            f"overlay=x={X}:y={Y}:"
            f"enable='between(t,{inicio:.3f},{fin:.3f})':"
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

    if abs(
        duracion_video(resultado)
        - duracion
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
        choices=["alerta_binaria"]
    )

    args = parser.parse_args()

    # ======================================
    # PROTEGER OTROS CANALES
    # ======================================

    if os.getenv(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise RuntimeError(
            "Este motor visual solo funciona "
            "con Alerta Binaria"
        )

    # ======================================
    # ARCHIVOS OBLIGATORIOS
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
    # COMPROBAR DURACIÓN
    # ======================================

    duracion = duracion_video(
        VIDEO
    )

    if not 8 <= duracion <= 180:

        raise ValueError(
            "Duración del Short no admitida"
        )

    # ======================================
    # AB-26: EXCLUIR DESPEDIDA
    # ======================================

    cuerpo, cierre = quitar_cierre(
        texto
    )

    plan = planificar(
        texto,
        tema,
        duracion
    )

    # ======================================
    # CREAR INFORME
    # ======================================

    informe = {
        "canal": "alerta_binaria",

        "fase": "AB-26",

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

        "subtitulos_y_minijuego": (
            "conservados"
        ),

        "sincronizacion": (
            "estimada_por_guion"
        ),

        "zona_recursos": (
            "x30..510,y70..224"
        ),

        "cierre_promocional_excluido": (
            bool(cierre)
        ),

        "palabras_narracion": len(
            cuerpo.split()
        ),

        "palabras_cierre": len(
            cierre.split()
        )
    }

    if not plan:

        informe["avisos"].append(
            "Sin evidencias temáticas suficientes: "
            "no se insertaron tarjetas."
        )

    # ======================================
    # IDENTIFICAR RECURSOS USADOS
    # ======================================

    usadas = set(
        re.findall(
            r"https://(?:commons\.wikimedia\.org|"
            r"www\.pexels\.com)/[^\s]+",
            previos
        )
    )

    # ======================================
    # CREAR ESCENAS
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="ab26_",
        dir=VIDEO.parent
    ) as temporal:

        carpeta = Path(
            temporal
        )

        escenas = []
        recursos = []

        for n, escena in enumerate(
            plan
        ):

            archivo = (
                carpeta / f"escena_{n}.mp4"
            )

            preferencia = escena[
                "preferencia"
            ]

            recurso = None

            # ==================================
            # RECURSOS EXTERNOS OPCIONALES
            # ==================================

            if (
                preferencia in (
                    "foto",
                    "clip"
                )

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

            if recurso:

                usadas.add(
                    recurso["fuente"]
                )

            # ==================================
            # ACTUALIZAR CONTADORES
            # ==================================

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

                    "concepto": (
                        escena["categoria"][0]
                    ),

                    "frase": escena["frase"],

                    "coincidencia": (
                        escena["coincidencia"]
                    ),

                    "mensaje": escena["mensaje"],

                    "confianza": (
                        escena["confianza"]
                    ),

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

        nueva_desc, nuevos_creditos = (
            actualizar_creditos(
                descripcion,
                previos,
                recursos
            )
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
    # GUARDAR INFORME VISUAL
    # ======================================

    INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    # ======================================
    # MOSTRAR RESULTADO
    # ======================================

    print(
        f"AB-26: "
        f"{informe['clips']} clips, "
        f"{informe['fotos']} fotos, "
        f"{informe['animaciones']} animaciones. "
        f"Cierre promocional excluido: {bool(cierre)}. "
        "Audio y minijuego conservados.",
        flush=True
    )


if __name__ == "__main__":
    main()
