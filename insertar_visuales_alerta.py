"""AB-14: escenas visuales contextuales de Alerta Binaria.
Uso: python insertar_visuales_alerta.py --canal alerta_binaria
Conserva voz, subtítulos, minijuego y privacidad; no publica.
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


BASE = Path(__file__).resolve().parent

VIDEO = BASE / 'videos/short.mp4'
GUION = BASE / 'guiones/guion.txt'
TEMA = BASE / 'guiones/tema_actual.txt'
DESC = BASE / 'guiones/descripcion.txt'
CRED = BASE / 'videos/creditos.txt'
INFORME = BASE / 'videos/informe_visuales_alerta.json'

W, H, X, Y = 480, 154, 30, 70

UA = os.environ.get(
    'COMMONS_USER_AGENT',
    'AlertaBinaria/14.0 (educacion digital)'
)


# ==========================================
# CATEGORIAS VISUALES
# ==========================================

CATEGORIAS = [
    (
        'suplantacion',
        'POSIBLE SUPLANTACIÓN',
        'suplantacion|proveedores falsos|proveedor falso|identidad falsa|falso banco|se hacen pasar|imita|imitan|estafa|fraude|fraudulento',
        'urgente|comunicacion|comunicación|verifica la identidad|cuenta en riesgo|presion|presión|aplicacion oficial|aplicación oficial',
        (
            'DETECTA LA PRESIÓN',
            'VERIFICA LA FUENTE',
            'USA EL CANAL OFICIAL'
        ),
        'smartphone|mobile phone|phone'
    ),

    (
        'mensajes',
        'MENSAJE SOSPECHOSO',
        'smishing|sms|mensaje falso|mensaje urgente|mensaje fraudulento|mensaje de texto',
        'mensaje|notificacion|notificación|telefono|teléfono|cuenta en riesgo|enlace',
        (
            'LEE SIN PRISAS',
            'NO SIGAS EL ENLACE',
            'VERIFICA EN LA APP'
        ),
        'smartphone|mobile phone|message'
    ),

    (
        'phishing',
        'CORREO SOSPECHOSO',
        'phishing|correo falso|correo fraudulento|correo sospechoso|email falso',
        'correo|email|remitente|bandeja de entrada|enlace sospechoso',
        (
            'REVISA EL REMITENTE',
            'EVITA EL ENLACE',
            'ABRE LA WEB OFICIAL'
        ),
        'computer|laptop|email'
    ),

    (
        'verificacion',
        'CÓDIGO DE VERIFICACIÓN',
        'doble factor|dos factores|autenticacion|autenticación|2fa|mfa|app autenticadora',
        'codigo de verificacion|códigos de verificación|codigo|código',
        (
            'NO COMPARTAS CÓDIGOS',
            'VERIFICA EL ACCESO',
            'USA DOBLE FACTOR'
        ),
        'smartphone|mobile phone|phone'
    ),

    (
        'password',
        'CLAVES SEGURAS',
        'contrasena|contraseña|contrasenas|contraseñas|password|gestor de claves|clave de acceso',
        'clave|credenciales|inicio de sesion|inicio de sesión|login',
        (
            'CLAVE ÚNICA',
            'USA UN GESTOR',
            'ACTIVA DOBLE FACTOR'
        ),
        'keyboard|laptop|computer'
    ),

    (
        'qr',
        'CÓDIGO QR',
        'codigo qr|código qr|quishing|qr fraudulento',
        'escanear|escaneo|escáner|qr',
        (
            'REVISA EL CÓDIGO',
            'MIRA LA URL',
            'PROTEGE TUS DATOS'
        ),
        'qr code|qrcode'
    ),

    (
        'wifi',
        'WIFI SEGURA',
        'wifi|wi fi|router|red inalambrica|red inalámbrica',
        'red publica|red pública|red abierta|conexion|conexión',
        (
            'COMPRUEBA LA RED',
            'REVISA EL ROUTER',
            'CUIDA LA CONEXIÓN'
        ),
        'router|wifi|wireless'
    ),

    (
        'malware',
        'ARCHIVO PELIGROSO',
        'malware|ransomware|troyano|virus informatico|virus informático|software malicioso',
        'descarga|archivo sospechoso|adjunto|programa',
        (
            'REVISA EL ARCHIVO',
            'NO LO EJECUTES',
            'ACTUALIZA EL SISTEMA'
        ),
        'computer|laptop|keyboard'
    ),

    (
        'backup',
        'COPIA DE SEGURIDAD',
        'backup|copia de seguridad|copias de seguridad|respaldo de datos',
        'respaldo|recuperar archivos|restaurar archivos',
        (
            'GUARDA UNA COPIA',
            'PROTEGE LA COPIA',
            'PRUEBA RESTAURARLA'
        ),
        'hard drive|storage|disk'
    ),

    (
        'privacidad',
        'PROTEGE TUS DATOS',
        'privacidad|datos personales|datos privados|rastreadores|permisos de apps',
        'datos|permisos|ubicacion|ubicación|informacion personal|información personal',
        (
            'REVISA PERMISOS',
            'LIMITA EL ACCESO',
            'PROTEGE TUS DATOS'
        ),
        'smartphone|laptop|computer'
    ),

    (
        'actualizaciones',
        'MANTENTE ACTUALIZADO',
        'actualizacion|actualización|actualizaciones|parche de seguridad|vulnerabilidad',
        'actualiza|actualizado|version|versión',
        (
            'REVISA VERSIONES',
            'INSTALA PARCHES',
            'REINICIA SI HACE FALTA'
        ),
        'laptop|computer|software'
    ),

    (
        'videollamadas',
        'VIDEOLLAMADAS',
        'videollamada|videoconferencia|reunion virtual|reunión virtual|zoom|teams',
        'microfono|micrófono|camara|cámara|sala virtual',
        (
            'REVISA EL ENLACE',
            'CONTROLA LA CÁMARA',
            'VERIFICA PERMISOS'
        ),
        'laptop|webcam|video conference'
    ),

    (
        'movil',
        'SEGURIDAD MÓVIL',
        'smartphone|telefono movil|teléfono móvil|aplicacion movil|aplicación móvil',
        'movil|móvil|telefono|teléfono|aplicacion|aplicación|app',
        (
            'REVISA LA APP',
            'ACTUALIZA EL MÓVIL',
            'CUIDA TUS DATOS'
        ),
        'smartphone|mobile phone|phone'
    )
]


GENERAL = (
    'general',
    'SEGURIDAD DIGITAL',
    '',
    '',
    (
        'IDENTIFICA LA SEÑAL',
        'VERIFICA LA FUENTE',
        'ACTÚA CON CALMA'
    ),
    ''
)


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize(
        'NFD',
        str(texto).casefold()
    )

    texto = ''.join(
        c for c in texto
        if unicodedata.category(c) != 'Mn'
    )

    return re.sub(
        r'[^a-z0-9]+',
        ' ',
        texto
    ).strip()


def palabras_clave(cadena):

    return list(
        dict.fromkeys(
            normalizar(x)
            for x in cadena.split('|')
            if x.strip()
        )
    )


def coincide(texto, clave):

    return (
        ' ' + clave + ' '
    ) in (
        ' ' + normalizar(texto) + ' '
    )


# ==========================================
# PUNTUAR CONCEPTOS
# ==========================================

def puntuar(texto):

    t = normalizar(texto)

    resultados = []

    for cat in CATEGORIAS:

        fuertes = palabras_clave(
            cat[2]
        )

        debiles = [
            k
            for k in palabras_clave(cat[3])
            if k not in fuertes
        ]

        puntos = sum(
            8 + 2 * min(3, len(k.split()))
            for k in fuertes
            if coincide(t, k)
        )

        puntos += sum(
            1.4 + 1.1 * min(3, len(k.split()))
            for k in debiles
            if coincide(t, k)
        )

        if (
            cat[0] == 'suplantacion'
            and coincide(t, 'proveedores falsos')
        ):
            puntos += 9

        # Una recomendación aislada sobre
        # códigos no convierte todo el
        # vídeo en una explicación sobre 2FA.

        if (
            cat[0] == 'verificacion'
            and not any(
                coincide(t, k)
                for k in (
                    '2fa',
                    'mfa',
                    'doble factor',
                    'dos factores',
                    'autenticacion'
                )
            )
        ):
            puntos *= 0.48

        # Evitar que la palabra "app"
        # domine la selección de escenas.

        if (
            cat[0] == 'movil'
            and not any(
                coincide(t, k)
                for k in (
                    'smartphone',
                    'telefono movil',
                    'aplicacion movil'
                )
            )
        ):
            puntos *= 0.65

        if puntos > 0:
            resultados.append(
                (puntos, cat)
            )

    return sorted(
        resultados,
        key=lambda x: -x[0]
    )


# ==========================================
# CALCULAR TIEMPOS APROXIMADOS
# ==========================================

def frases_cronometradas(texto, duracion):

    frases = [
        s.strip()
        for s in re.split(
            r'(?<=[.!?;:])\s+',
            ' '.join(texto.split())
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
            'El guion está vacío'
        )

    total = sum(pesos)

    inicio = 0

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


# ==========================================
# PLANIFICAR ESCENAS
# ==========================================

def planificar(guion, tema, duracion):

    frases = frases_cronometradas(
        guion,
        duracion
    )

    tiempos = (
        [0.28]
        if duracion < 13
        else [0.30, 0.70]
        if duracion < 20
        else [0.25, 0.53, 0.80]
        if duracion < 29
        else [0.20, 0.43, 0.66, 0.85]
    )

    general = puntuar(
        guion + ' ' + tema
    )

    general_cat = (
        general[0][1]
        if general
        else GENERAL
    )

    utilizados = {}

    escenas = []

    for i, fraccion in enumerate(tiempos):

        instante = max(
            2.85,
            duracion * fraccion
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

        contexto = ' '.join(
            item[2]
            for item in frases[
                max(0, j-1):
                min(len(frases), j+2)
            ]
        )

        opciones = puntuar(
            contexto
        )

        cat = (
            opciones[0][1]
            if opciones
            else general_cat
        )

        confianza = (
            opciones[0][0]
            if opciones
            else 0
        )

        # Si la categoría ya se ha usado,
        # buscar otra que también esté
        # relacionada con la narración.

        if utilizados.get(cat[0], 0):

            for puntos, alternativa in opciones[1:]:

                if (
                    utilizados.get(
                        alternativa[0],
                        0
                    ) == 0

                    and puntos >= confianza * 0.52
                ):

                    cat = alternativa

                    confianza = puntos

                    break

        utilizados[cat[0]] = (
            utilizados.get(cat[0], 0) + 1
        )

        siguiente = (
            duracion * tiempos[i+1]
            if i+1 < len(tiempos)
            else duracion - 0.25
        )

        longitud = min(
            3.6,
            siguiente - instante - 0.3,
            duracion - instante - 0.25
        )

        if longitud < 1.5:
            continue

        # Alternar animaciones, fotos y clips
        # solo cuando hay coincidencia
        # temática suficiente.

        preferencia = (
            'animacion',
            'foto',
            'clip',
            'animacion'
        )[i % 4]

        if (
            confianza < 7
            or cat == GENERAL
        ):
            preferencia = 'animacion'

        escenas.append({
            'inicio': round(instante, 3),
            'duracion': round(longitud, 3),
            'categoria': cat,
            'indice': i,
            'frase': frase[:220],
            'contexto': contexto[:450],
            'confianza': round(confianza, 2),
            'preferencia': preferencia
        })

    return escenas


# ==========================================
# EJECUTAR COMANDOS
# ==========================================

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


# ==========================================
# COMPROBAR VIDEO
# ==========================================

def duracion_video(ruta):

    datos = json.loads(
        ejecutar(
            [
                'ffprobe',
                '-v',
                'error',
                '-show_entries',
                'format=duration:stream=codec_type,width,height',
                '-of',
                'json',
                str(ruta)
            ],
            30
        )
    )

    pistas = datos.get(
        'streams',
        []
    )

    video_correcto = any(
        p.get('codec_type') == 'video'
        and (
            p.get('width'),
            p.get('height')
        ) == (540, 960)

        for p in pistas
    )

    audio_correcto = any(
        p.get('codec_type') == 'audio'
        for p in pistas
    )

    if not video_correcto or not audio_correcto:

        raise ValueError(
            'El Short debe contener '
            'vídeo 540x960 y audio'
        )

    return float(
        datos['format']['duration']
    )


# ==========================================
# FUENTES
# ==========================================

def fuente(tamano):

    rutas = (
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf'
    )

    for ruta in rutas:

        if Path(ruta).is_file():

            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# ==========================================
# AJUSTAR TEXTO
# ==========================================

def lineas_dibujo(
    draw,
    texto,
    f,
    ancho
):

    lineas = []

    actual = ''

    for palabra in texto.split():

        nuevo = (
            actual + ' ' + palabra
        ).strip()

        if (
            actual
            and draw.textbbox(
                (0, 0),
                nuevo,
                font=f
            )[2] > ancho
        ):

            lineas.append(actual)

            actual = palabra

        else:

            actual = nuevo

    if actual:

        lineas.append(actual)

    return lineas[:3]


# ==========================================
# DIBUJAR ANIMACIONES
# ==========================================

def dibujar_escena(escena, progreso):

    cat = escena['categoria']

    i = escena['indice']

    paletas = [
        ('#081A2F', '#32D9E8'),
        ('#0D2030', '#73F5C2'),
        ('#161D37', '#FBBF70'),
        ('#131F35', '#A7B5FE')
    ]

    paleta = paletas[
        i % len(paletas)
    ]

    img = Image.new(
        'RGB',
        (W, H),
        paleta[0]
    )

    d = ImageDraw.Draw(img)

    d.rounded_rectangle(
        (3, 3, W-4, H-4),
        radius=16,
        outline=paleta[1],
        width=2,
        fill=paleta[0]
    )

    d.text(
        (W//2, 22),
        cat[1],
        anchor='mm',
        font=fuente(18),
        fill='#FFFFFF'
    )

    activo = min(
        2,
        int(
            min(0.999, progreso) * 3
        )
    )

    pasos = cat[4]

    for paso, texto in enumerate(pasos):

        x = 13 + paso * 156

        destacado = (
            paso == activo
        )

        d.rounded_rectangle(
            (
                x,
                43,
                x+144,
                118
            ),
            radius=12,
            fill=(
                '#174456'
                if destacado
                else '#142F47'
            ),
            outline=(
                paleta[1]
                if destacado
                else '#35556A'
            ),
            width=(
                3 if destacado else 1
            )
        )

        d.ellipse(
            (
                x+61,
                46,
                x+83,
                68
            ),
            fill=(
                paleta[1]
                if destacado
                else '#314B60'
            )
        )

        d.text(
            (x+72, 57),
            str(paso+1),
            anchor='mm',
            font=fuente(12),
            fill='#071622'
        )

        lineas = lineas_dibujo(
            d,
            texto,
            fuente(12),
            128
        )

        for k, linea in enumerate(lineas):

            d.text(
                (x+72, 82+k*14),
                linea,
                anchor='mm',
                font=fuente(12),
                fill='#FFFFFF'
            )

    # Barra de progreso.

    d.rounded_rectangle(
        (35, 131, W-35, 139),
        radius=4,
        fill='#243A51'
    )

    d.rounded_rectangle(
        (
            35,
            131,
            35 + int(
                (W-70) * min(1, progreso)
            ),
            139
        ),
        radius=4,
        fill=paleta[1]
    )

    return img


# ==========================================
# GENERAR ANIMACION MP4
# ==========================================

def crear_animacion(escena, salida):

    fps = 12

    comando = [
        'ffmpeg',
        '-nostdin',
        '-y',
        '-loglevel',
        'error',
        '-f',
        'rawvideo',
        '-pixel_format',
        'rgb24',
        '-video_size',
        f'{W}x{H}',
        '-framerate',
        str(fps),
        '-i',
        '-',
        '-an',
        '-c:v',
        'libx264',
        '-preset',
        'veryfast',
        '-crf',
        '24',
        '-pix_fmt',
        'yuv420p',
        str(salida)
    ]

    proceso = subprocess.Popen(
        comando,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    try:

        total = math.ceil(
            escena['duracion'] * fps
        )

        for frame in range(total):

            img = dibujar_escena(
                escena,
                frame / max(1, total-1)
            )

            proceso.stdin.write(
                img.tobytes()
            )

        proceso.stdin.close()

        err = proceso.stderr.read().decode(
            'utf-8',
            'replace'
        )

        if proceso.wait(timeout=90):

            raise RuntimeError(
                'FFmpeg animación: '
                + err[-600:]
            )

    except Exception:

        if proceso.poll() is None:

            proceso.kill()

        proceso.wait()

        raise

    finally:

        proceso.stderr.close()


# ==========================================
# CONSULTAR API
# ==========================================

def web_json(url, headers=None):

    cabeceras = {
        'User-Agent': UA
    }

    cabeceras.update(
        headers or {}
    )

    req = urllib.request.Request(
        url,
        headers=cabeceras
    )

    with urllib.request.urlopen(
        req,
        timeout=12
    ) as respuesta:

        return json.loads(
            respuesta.read(1_500_000)
        )


# ==========================================
# VALIDAR LICENCIA
# ==========================================

def licencia(tipo):

    t = re.sub(
        '[^a-z0-9]',
        '',
        tipo.casefold()
    )

    dominio_publico = (
        'publicdomain',
        'pd',
        'pdold',
        'pdus',
        'pdusgov',
        'pdusgovnasa',
        'pdnasa',
        'pdself',
        'pdart',
        'pdukgov'
    )

    if (
        t.startswith('cc0')
        or t in dominio_publico
    ):

        return 'dominio'

    if (
        t.startswith('ccby')
        and all(
            x not in t
            for x in (
                'sa',
                'nc',
                'nd'
            )
        )
    ):

        return 'atribucion'

    return None


# ==========================================
# LIMPIAR METADATOS
# ==========================================

def texto_html(valor):

    return html.unescape(
        re.sub(
            '<[^>]*>',
            ' ',
            valor or ''
        )
    ).strip()


# ==========================================
# BUSCAR FOTOGRAFIAS WIKIMEDIA
# ==========================================

def buscar_commons(cat, usadas):

    query = cat[5].split('|')[0]

    parametros = {
        'action': 'query',
        'generator': 'search',
        'gsrsearch': 'filetype:bitmap ' + query,
        'gsrnamespace': 6,
        'gsrlimit': 20,
        'prop': 'imageinfo',
        'iiprop': 'url|mime|extmetadata',
        'iiurlwidth': 800,
        'format': 'json',
        'formatversion': 2
    }

    url = (
        'https://commons.wikimedia.org/w/api.php?'
        + urllib.parse.urlencode(parametros)
    )

    paginas = web_json(url).get(
        'query',
        {}
    ).get(
        'pages',
        []
    )

    pistas = palabras_clave(
        cat[5]
    )

    for pagina in paginas:

        info = next(
            iter(
                pagina.get(
                    'imageinfo',
                    []
                )
            ),
            None
        )

        if not info:
            continue

        if info.get('mime') not in (
            'image/jpeg',
            'image/png'
        ):
            continue

        titulo = normalizar(
            pagina.get('title', '')
        )

        if not any(
            coincide(titulo, p)
            for p in pistas
        ):
            continue

        if any(
            coincide(titulo, p)
            for p in (
                'logo',
                'icon',
                'poster',
                'cartoon',
                'flag'
            )
        ):
            continue

        meta = (
            info.get('extmetadata')
            or {}
        )

        def campo(nombre):

            return texto_html(
                (
                    meta.get(nombre)
                    or {}
                ).get('value', '')
            )

        tipo = campo(
            'LicenseShortName'
        )

        autor = campo(
            'Artist'
        )

        url_lic = campo(
            'LicenseUrl'
        )

        clase = licencia(
            tipo
        )

        fuente = (
            info.get('descriptionurl')
            or ''
        )

        enlace = (
            info.get('thumburl')
            or info.get('url')
            or ''
        )

        if not clase:
            continue

        if fuente in usadas:
            continue

        if not fuente.startswith(
            'https://commons.wikimedia.org/'
        ):
            continue

        if not enlace.startswith(
            'https://upload.wikimedia.org/'
        ):
            continue

        if (
            clase == 'atribucion'
            and (
                not autor
                or not url_lic.startswith(
                    'https://'
                )
            )
        ):
            continue

        return {
            'origen': 'commons',
            'titulo': pagina.get(
                'title',
                'Imagen'
            ),
            'autor': (
                autor
                or 'Wikimedia Commons'
            ),
            'licencia': tipo,
            'licencia_url': url_lic,
            'fuente': fuente,
            'url': enlace,
            'host': 'upload.wikimedia.org'
        }

    return None


# ==========================================
# BUSCAR CLIPS PEXELS
# ==========================================

def buscar_pexels(cat, usadas):

    token = os.environ.get(
        'PEXELS_API_KEY',
        ''
    ).strip()

    if not token:
        return None

    consulta = cat[5].split('|')[0]

    url = (
        'https://api.pexels.com/v1/videos/search?'
        + urllib.parse.urlencode({
            'query': consulta,
            'per_page': 8
        })
    )

    datos = web_json(
        url,
        {'Authorization': token}
    )

    for video in datos.get(
        'videos',
        []
    ):

        origen = video.get(
            'url',
            ''
        )

        if origen in usadas:
            continue

        if not origen.startswith(
            'https://www.pexels.com/video/'
        ):
            continue

        archivos = [
            v
            for v in video.get(
                'video_files',
                []
            )
            if (
                v.get('file_type') == 'video/mp4'
                and str(
                    v.get('link', '')
                ).startswith(
                    'https://videos.pexels.com/'
                )
                and 360 <= int(
                    v.get('height')
                    or 0
                ) <= 1080
            )
        ]

        if not archivos:
            continue

        seleccionado = min(
            archivos,
            key=lambda f: abs(
                int(f['height']) - 720
            )
        )

        return {
            'origen': 'pexels',
            'titulo': cat[1],
            'autor': (
                (
                    video.get('user')
                    or {}
                ).get('name')
                or 'Pexels'
            ),
            'licencia': 'Pexels License',
            'licencia_url': 'https://www.pexels.com/license/',
            'fuente': origen,
            'url': seleccionado['link'],
            'host': 'videos.pexels.com'
        }

    return None


# ==========================================
# DESCARGAR RECURSO
# ==========================================

def descargar(
    asset,
    ruta,
    maximo=14_000_000
):

    url = asset['url']

    host = urllib.parse.urlsplit(
        url
    )

    if (
        host.scheme != 'https'
        or host.hostname != asset['host']
    ):
        raise ValueError(
            'Dominio de descarga no autorizado'
        )

    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': UA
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
            final.scheme != 'https'
            or final.hostname != asset['host']
        ):

            raise ValueError(
                'Redirección no autorizada'
            )

        total = 0

        with ruta.open('wb') as fichero:

            while True:

                bloque = respuesta.read(
                    262144
                )

                if not bloque:
                    break

                total += len(
                    bloque
                )

                if total > maximo:

                    raise ValueError(
                        'Archivo externo demasiado grande'
                    )

                fichero.write(
                    bloque
                )

    if total < 2000:

        raise ValueError(
            'Archivo externo incompleto'
        )


# ==========================================
# PREPARAR FOTOGRAFIA
# ==========================================

def preparar_foto(
    asset,
    salida,
    carpeta,
    duracion
):

    bruto = (
        carpeta / 'recurso_foto.bin'
    )

    jpg = (
        carpeta / 'recurso_foto.jpg'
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
                'JPEG',
                'PNG'
            )
            or min(imagen.size) < 260
        ):

            raise ValueError(
                'Foto no válida'
            )

        imagen = ImageOps.exif_transpose(
            imagen
        )

        imagen = ImageOps.fit(
            imagen.convert('RGB'),
            (W, H),
            Image.Resampling.LANCZOS
        )

        imagen.save(
            jpg,
            quality=90
        )

    ejecutar(
        [
            'ffmpeg',
            '-nostdin',
            '-y',
            '-loglevel',
            'error',
            '-loop',
            '1',
            '-framerate',
            '24',
            '-i',
            str(jpg),
            '-t',
            str(duracion),
            '-vf',
            'format=yuv420p',
            '-an',
            '-c:v',
            'libx264',
            '-preset',
            'veryfast',
            '-pix_fmt',
            'yuv420p',
            str(salida)
        ],
        120
    )


# ==========================================
# PREPARAR CLIP
# ==========================================

def preparar_clip(
    asset,
    salida,
    carpeta,
    duracion
):

    bruto = (
        carpeta / 'recurso_video.mp4'
    )

    descargar(
        asset,
        bruto,
        14_000_000
    )

    filtro = (
        f'fps=24,'
        f'scale={W}:{H}:'
        'force_original_aspect_ratio=increase,'
        f'crop={W}:{H},'
        'setsar=1,format=yuv420p'
    )

    ejecutar(
        [
            'ffmpeg',
            '-nostdin',
            '-y',
            '-loglevel',
            'error',
            '-i',
            str(bruto),
            '-t',
            str(duracion),
            '-vf',
            filtro,
            '-an',
            '-c:v',
            'libx264',
            '-preset',
            'veryfast',
            '-pix_fmt',
            'yuv420p',
            str(salida)
        ],
        180
    )

    info = json.loads(
        ejecutar(
            [
                'ffprobe',
                '-v',
                'error',
                '-show_entries',
                'format=duration',
                '-of',
                'json',
                str(salida)
            ],
            30
        )
    )

    duracion_clip = float(
        info.get(
            'format',
            {}
        ).get(
            'duration'
        ) or 0
    )

    if duracion_clip < duracion - 0.35:

        raise ValueError(
            'Clip descargado demasiado corto'
        )


# ==========================================
# FORMATO DE CREDITOS
# ==========================================

def linea_credito(asset):

    if asset['origen'] == 'pexels':

        return (
            f"Pexels — {asset['autor']}: "
            f"{asset['fuente']}"
        )

    claves = (
        'titulo',
        'autor',
        'licencia',
        'licencia_url',
        'fuente'
    )

    partes = [
        asset.get(
            clave,
            ''
        ).replace(
            ' — ',
            ' - '
        ).replace(
            '\n',
            ' '
        )
        for clave in claves
    ]

    return (
        'Wikimedia Commons: '
        + ' — '.join(partes)
    )


# ==========================================
# ACTUALIZAR CREDITOS
# ==========================================

def actualizar_creditos(
    descripcion,
    previos,
    recursos
):

    previos = previos.strip()

    if normalizar(previos).startswith(
        'sin imagenes externas'
    ):

        previos = ''

    # Respetar el formato de créditos
    # del generador original.

    fuentes_previas = re.findall(
        r'(?m)^Fuente:\s*(https://\S+)',
        previos
    )

    if (
        previos
        and not fuentes_previas
        and not previos.startswith(
            (
                'Pexels — ',
                'Wikimedia Commons: '
            )
        )
    ):

        raise ValueError(
            'Créditos previos con formato desconocido'
        )

    nuevos = [
        linea_credito(recurso)
        for recurso in recursos
        if recurso
    ]

    nuevos = list(
        dict.fromkeys(nuevos)
    )

    conjunto = '\n'.join(
        x
        for x in (
            previos,
            *nuevos
        )
        if x
    ).strip()

    pendientes = []

    # Conservar autor y licencia de las
    # imágenes que ya había seleccionado
    # generar_video.py.

    bloques = re.split(
        r'(?m)(?=^Archivo:\s*)',
        previos
    )

    for bloque in bloques:

        if not bloque.lstrip().startswith(
            'Archivo:'
        ):
            continue

        datos = {}

        for linea in bloque.splitlines():

            clave, separador, valor = (
                linea.partition(':')
            )

            if separador:

                datos[
                    clave.strip().casefold()
                ] = valor.strip()

        fuente = datos.get(
            'fuente',
            ''
        )

        if (
            fuente
            and fuente not in descripcion
        ):

            pendientes.append(
                f"Archivo: "
                f"{datos.get('archivo', 'Imagen')} | "
                f"Autor: "
                f"{datos.get('autor') or 'Wikimedia Commons'} | "
                f"Licencia: "
                f"{datos.get('licencia', '')} | "
                f"Licencia URL: "
                f"{datos.get('licencia url', '')} | "
                f"Fuente: {fuente}"
            )

    # Añadir créditos de recursos nuevos.

    for recurso in recursos:

        if (
            recurso
            and recurso['fuente'] not in descripcion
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
            '\n\nCréditos de imágenes y clips:\n'
            + '\n'.join(pendientes)
        )

    if len(nueva_desc) > 4800:

        raise ValueError(
            'La descripción no admite tantos créditos'
        )

    nuevos_creditos = (
        conjunto
        or 'Sin imágenes externas.'
    )

    return (
        nueva_desc + '\n',
        nuevos_creditos + '\n'
    )


# ==========================================
# MONTAR ESCENAS
# ==========================================

def montar(
    original,
    escenas,
    resultado,
    duracion
):

    comando = [
        'ffmpeg',
        '-nostdin',
        '-y',
        '-loglevel',
        'error',
        '-i',
        str(original)
    ]

    for escena in escenas:

        comando += [
            '-i',
            str(
                escena['archivo']
            )
        ]

    filtros = []

    previo = '[0:v]'

    for n, e in enumerate(
        escenas,
        1
    ):

        ini = e['inicio']

        fin = (
            e['inicio']
            + e['duracion']
        )

        # Ocultar el título original detrás
        # de cada tarjeta visual.
        #
        # El minijuego empieza en y=480.
        # La zona tapada termina en y=315.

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

        previo = (
            f'[v{n}]'
        )

    ejecutar(
        comando + [
            '-filter_complex',
            ';'.join(filtros),
            '-map',
            previo,
            '-map',
            '0:a:0',
            '-c:v',
            'libx264',
            '-preset',
            'veryfast',
            '-crf',
            '23',
            '-pix_fmt',
            'yuv420p',
            '-c:a',
            'copy',
            '-t',
            f'{duracion:.3f}',
            '-movflags',
            '+faststart',
            str(resultado)
        ],
        420
    )

    if abs(
        duracion_video(resultado)
        - duracion
    ) > 0.5:

        raise RuntimeError(
            'La duración cambió '
            'al montar las escenas'
        )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        '--canal',
        required=True,
        choices=['alerta_binaria']
    )

    args = parser.parse_args()

    if os.getenv(
        'CANAL',
        'alerta_binaria'
    ) != args.canal:

        raise RuntimeError(
            'El motor visual solo funciona '
            'con Alerta Binaria'
        )

    # ======================================
    # ARCHIVOS NECESARIOS
    # ======================================

    for fichero in (
        VIDEO,
        GUION,
        DESC
    ):

        if not fichero.is_file():

            raise FileNotFoundError(
                f'Falta {fichero.relative_to(BASE)}'
            )

    texto = GUION.read_text(
        encoding='utf-8'
    ).strip()

    tema = (
        TEMA.read_text(
            encoding='utf-8'
        ).strip()
        if TEMA.is_file()
        else ''
    )

    descripcion = DESC.read_text(
        encoding='utf-8'
    ).strip()

    previos = (
        CRED.read_text(
            encoding='utf-8'
        )
        if CRED.is_file()
        else ''
    )

    if not texto or not descripcion:

        raise ValueError(
            'Guion o descripción vacíos'
        )

    duracion = duracion_video(
        VIDEO
    )

    if not 8 <= duracion <= 180:

        raise ValueError(
            'Duración del Short no admitida'
        )

    # ======================================
    # PLANIFICAR
    # ======================================

    plan = planificar(
        texto,
        tema,
        duracion
    )

    informe = {
        'canal': 'alerta_binaria',
        'fase': 'AB-14',
        'duracion': round(duracion, 2),
        'fecha_utc': datetime.now(
            timezone.utc
        ).isoformat(),
        'escenas': [],
        'clips': 0,
        'fotos': 0,
        'animaciones': 0,
        'avisos': [],
        'subtitulos_y_minijuego': 'conservados',
        'sincronizacion': 'estimada_por_guion',
        'zona_recursos': 'x30..510,y70..224'
    }

    usadas = set(
        re.findall(
            r'https://(?:commons\.wikimedia\.org|www\.pexels\.com)/[^\s]+',
            previos
        )
    )

    # ======================================
    # PREPARAR ESCENAS
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix='ab14_',
        dir=VIDEO.parent
    ) as temporal:

        carpeta = Path(
            temporal
        )

        escenas = []

        recursos = []

        for n, escena in enumerate(plan):

            archivo = (
                carpeta / f'escena_{n}.mp4'
            )

            preferencia = escena[
                'preferencia'
            ]

            recurso = None

            # ==================================
            # BUSCAR RECURSOS EXTERNOS
            # ==================================

            if (
                preferencia in (
                    'foto',
                    'clip'
                )
                and escena['categoria'] != GENERAL
                and os.getenv(
                    'AB_SIN_EXTERNOS'
                ) != '1'
            ):

                try:

                    if preferencia == 'foto':

                        recurso = buscar_commons(
                            escena['categoria'],
                            usadas
                        )

                        if recurso:

                            preparar_foto(
                                recurso,
                                archivo,
                                carpeta,
                                escena['duracion']
                            )

                    else:

                        recurso = buscar_pexels(
                            escena['categoria'],
                            usadas
                        )

                        if recurso:

                            preparar_clip(
                                recurso,
                                archivo,
                                carpeta,
                                escena['duracion']
                            )

                except Exception as error:

                    informe['avisos'].append(
                        'Recurso externo descartado: '
                        + str(error)[:150]
                    )

                    recurso = None

            # ==================================
            # ANIMACIONES DE RESPALDO
            # ==================================

            tipo = (
                preferencia
                if recurso
                else 'animacion'
            )

            if not recurso:

                crear_animacion(
                    escena,
                    archivo
                )

            else:

                usadas.add(
                    recurso['fuente']
                )

            campo = {
                'clip': 'clips',
                'foto': 'fotos',
                'animacion': 'animaciones'
            }[tipo]

            informe[campo] += 1

            escenas.append({
                **escena,
                'archivo': archivo
            })

            recursos.append(
                recurso
            )

            # ==================================
            # INFORME DE LA ESCENA
            # ==================================

            informe['escenas'].append({
                'inicio': escena['inicio'],
                'duracion': escena['duracion'],
                'tipo': tipo,
                'concepto': escena['categoria'][0],
                'frase': escena['frase'],
                'coincidencia': 'contexto',
                'confianza': escena['confianza'],
                'fuente': (
                    recurso['fuente']
                    if recurso
                    else 'generado_localmente'
                )
            })

        # ======================================
        # ACTUALIZAR CREDITOS
        # ======================================

        nueva_desc, nuevos_creditos = (
            actualizar_creditos(
                descripcion,
                previos,
                recursos
            )
        )

        # ======================================
        # MONTAR VIDEO FINAL
        # ======================================

        if escenas:

            resultado = (
                carpeta
                / 'short_con_visuales.mp4'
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

        DESC.write_text(
            nueva_desc,
            encoding='utf-8'
        )

        CRED.write_text(
            nuevos_creditos,
            encoding='utf-8'
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + '\n',
        encoding='utf-8'
    )

    print(
        f"AB-14: {informe['clips']} clips, "
        f"{informe['fotos']} fotos, "
        f"{informe['animaciones']} animaciones. "
        "Audio y minijuego conservados.",
        flush=True
    )


if __name__ == '__main__':
    main()
