# AB-34.3 — Generador completo de títulos y miniaturas.
# Alerta Binaria: títulos ligados al tema.
# Dato Nebular: flujo de generación conservado.

import argparse
import random
import re
import shutil
import subprocess
import unicodedata
import json

from pathlib import Path
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont


RAIZ = Path(__file__).resolve().parent

TEMA = RAIZ / 'guiones/tema_actual.txt'
GUION = RAIZ / 'guiones/guion.txt'
TITULO = RAIZ / 'guiones/titulo.txt'
MINIATURA = RAIZ / 'videos/miniatura.jpg'

ANCHO, ALTO = (1080, 1920)

FUENTES = [
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
]


CANALES = {
    'dato_nebular': {
        'nombre': 'DATO NEBULAR',
        'enfoque': 'divulgación científica',
        'estilo': 'espacio',
        'colores': [
            ((7, 14, 40), (15, 74, 125)),
            ((28, 9, 53), (110, 25, 104)),
            ((4, 39, 49), (7, 112, 116)),
            ((38, 12, 31), (142, 39, 58))
        ],
        'acento': (255, 221, 75, 255),
        'respaldo': 'La ciencia detrás de ',
        'miniatura_respaldo': 'DATO INCREÍBLE'
    },

    'alerta_binaria': {
        'nombre': 'ALERTA BINARIA',
        'enfoque': 'ciberseguridad y protección digital',
        'estilo': 'digital',
        'colores': [
            ((3, 13, 20), (4, 54, 54)),
            ((5, 12, 29), (10, 49, 64)),
            ((10, 13, 25), (20, 52, 48))
        ],
        'acento': (74, 255, 161, 255),
        'respaldo': 'Alerta digital: ',
        'miniatura_respaldo': 'ALERTA DIGITAL'
    }
}


# =====================================================
# FUNCIONES GENERALES
# =====================================================

def limpiar(texto):
    return re.sub(r'\s+', ' ', texto).strip()


def normalizar(texto):
    texto = unicodedata.normalize(
        'NFD',
        texto.casefold()
    )

    return ''.join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != 'Mn'
    )


def fuente(tamano):
    for ruta in FUENTES:
        if Path(ruta).is_file():
            return ImageFont.truetype(ruta, tamano)

    return ImageFont.load_default()


def buscar_modelo():
    candidatos = [
        RAIZ / 'modelo.gguf',
        RAIZ / 'modelos/modelo.gguf',
        RAIZ / 'models/modelo.gguf'
    ]

    for ruta in candidatos:
        if ruta.is_file():
            return ruta

    for carpeta in [
        RAIZ / 'modelos',
        RAIZ / 'models',
        RAIZ
    ]:
        if carpeta.is_dir():
            modelos = sorted(carpeta.glob('*.gguf'))

            if modelos:
                return modelos[0]

    return None


def buscar_llama():
    candidatos = [
        RAIZ / 'llama.cpp/build/bin/llama-cli',
        RAIZ / 'llama.cpp/build/bin/llama-completion'
    ]

    for ruta in candidatos:
        if ruta.is_file():
            return str(ruta.resolve())

    for nombre in [
        'llama-cli',
        'llama-completion'
    ]:
        encontrado = shutil.which(nombre)

        if encontrado:
            return encontrado

    return None


# =====================================================
# DATO NEBULAR — VALIDACIÓN DE TÍTULOS
# =====================================================

def validar_titulo(titulo, tema):
    titulo = limpiar(titulo).strip('"“”')

    if not 12 <= len(titulo) <= 65:
        return False

    if not re.search(
        '[a-záéíóúñ]',
        titulo,
        re.IGNORECASE
    ):
        return False

    texto = normalizar(titulo)

    prohibidos = [
        'eres un experto',
        'tu tarea es',
        'instrucciones',
        'tema obligatorio',
        'titulo_final',
        'guion:',
        'prompt',
        'llama.cpp',
        'youtube short',
        'dato nebular',
        'alerta binaria',
        'como modelo',
        'no incluyas',
        'devuelve',
        'genera un',
        'loading',
        'error',
        'reglas obligatorias',
        'texto generado',
        'respuesta:',
        'aqui tienes'
    ]

    if any(frase in texto for frase in prohibidos):
        return False

    if any(
        simbolo in titulo
        for simbolo in ['<', '>', '{', '}', '#', '*']
    ):
        return False

    if titulo.endswith(':'):
        return False

    if re.search(
        r'\b(100%|garantizado|infalible)\b',
        texto,
        re.IGNORECASE
    ):
        return False

    return True


PALABRAS_GENERICAS = {
    'como', 'porque', 'que', 'cual',
    'cuando', 'donde', 'por',
    'funciona', 'funcionan',
    'estudia', 'estudian',
    'forma', 'forman',
    'tiene', 'tienen',
    'puede', 'pueden',
    'hace', 'hacen',
    'sorprendente', 'sorprendentes',
    'los', 'las', 'del', 'para',
    'una', 'unos', 'unas', 'con',
    'sobre', 'desde', 'entre',
    'esto', 'esta', 'este', 'estan',
    'cada', 'mismo', 'misma',
    'ciencia', 'cientifico',
    'cientifica', 'increible',
    'dato', 'datos', 'realmente',
    'sabemos', 'saber', 'secreto',
    'secretos', 'descubre', 'todo',
    'todos', 'todas', 'mas',
    'muy', 'tan'
}


def palabras_clave(texto):
    tokens = re.findall(
        r'[a-z0-9]+',
        normalizar(texto)
    )

    siglas = {
        'sol', 'adn', 'arn', 'gps', 'dns'
    }

    return {
        token
        for token in tokens
        if (
            len(token) >= 4
            or token in siglas
        )
        and token not in PALABRAS_GENERICAS
    }


def mismo_asunto(titulo, tema):
    asunto = palabras_clave(tema)
    titulo_palabras = palabras_clave(titulo)

    if not asunto:
        return True

    for a in asunto:
        for b in titulo_palabras:
            if (
                a == b
                or (
                    len(a) >= 6
                    and len(b) >= 6
                    and a[:5] == b[:5]
                )
            ):
                return True

    return False


def titulo_respaldo_nebular(tema):
    tema = limpiar(tema).strip('¿?¡! .')
    normalizado = normalizar(tema)

    if normalizado.startswith('por que '):
        return '¿Por qué ' + tema[8:] + '?'

    if normalizado.startswith('como '):
        return '¿Cómo ' + tema[5:] + '?'

    if normalizado.startswith('que '):
        return '¿Qué ' + tema[4:] + '?'

    if normalizado.startswith('cual '):
        return '¿Cuál ' + tema[5:] + '?'

    if tema:
        return tema[0].upper() + tema[1:]

    return 'Curiosidad científica'


def validar_titulo_nebular(titulo, tema):
    titulo = limpiar(titulo).strip('"“”')

    if not validar_titulo(titulo, tema):
        return False

    if '...' in titulo or '…' in titulo:
        return False

    if titulo.count('?') > 1:
        return False

    if titulo.count('!') > 1:
        return False

    if titulo.startswith('¿') != titulo.endswith('?'):
        return False

    if titulo.startswith('¡') != titulo.endswith('!'):
        return False

    texto = normalizar(titulo)

    publicidad = [
        'no vas a creer',
        'nadie te cuenta',
        'te dejara sin palabras',
        'la verdad oculta',
        'impactante verdad',
        'garantizado',
        'infalible',
        'no creerás',
        '100%'
    ]

    if any(frase in texto for frase in publicidad):
        return False

    errores = [
        r'\b(?:funciona|estudia|forma|produce|tiene)\s+(?:los|las|unos|unas)\b',
        r'\b(?:funcionan|estudian|forman|producen|tienen)\s+(?:el|la|un|una)\b',
        r'\bse\s+(?:estudia|forma|produce)\s+(?:los|las)\b',
        r'\bse\s+(?:estudian|forman|producen)\s+(?:el|la)\b',
        r'\bque tiene de sorprendente (?:los|las)\b',
        r'\bque tienen de sorprendente (?:el|la)\b'
    ]

    for patron in errores:
        if re.search(patron, texto):
            return False

    return mismo_asunto(titulo, tema)


# =====================================================
# DATO NEBULAR — GENERACIÓN DEL TÍTULO
# =====================================================

def generar_titulo_dato_nebular(tema, guion):
    respaldo = titulo_respaldo_nebular(tema)

    modelo = buscar_modelo()
    ejecutable = buscar_llama()

    if modelo is None or ejecutable is None:
        print(
            'AVISO: IA no disponible. '
            'Título de respaldo:',
            respaldo
        )
        return respaldo

    prompt = f"""/no_think
Eres un editor profesional de divulgación científica en español.

Crea UN título de YouTube Shorts para este contenido.

TEMA: {tema}

GUION:
{guion[:1500]}

REQUISITOS:
- Entre 25 y 60 caracteres preferentemente; máximo 65.
- Debe representar algo que se explica realmente en el guion.
- Debe mencionar al menos un concepto importante del tema original.
- Despierta curiosidad de manera específica, sin exagerar ni mentir.
- Usa español de España, gramática correcta y signos ¿? si es pregunta.
- No inventes cifras ni prometas información ausente del guion.
- Evita frases genéricas, puntos suspensivos y títulos incompletos.
- No incluyas hashtags, emojis, indicaciones ni el nombre del canal.
- No copies el prompt ni añadas explicaciones.

Devuelve exclusivamente una línea así:
TITULO_FINAL: Tu título aquí
"""

    try:
        comando = [
            ejecutable,
            '-m',
            str(modelo.resolve()),
            '-p',
            prompt,
            '-n',
            '110',
            '-c',
            '4096',
            '--temp',
            '0.30',
            '--no-display-prompt',
            '--simple-io',
            '--no-show-timings'
        ]

        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            timeout=240,
            check=False
        )

        if resultado.returncode != 0:
            raise RuntimeError(
                resultado.stderr[-1000:]
            )

        texto = re.sub(
            '<think>.*?</think>',
            '',
            resultado.stdout,
            flags=re.DOTALL | re.IGNORECASE
        )

        if re.search(
            '</?think>',
            texto,
            re.IGNORECASE
        ):
            raise ValueError(
                'Qwen3 devolvió razonamiento incompleto'
            )

        coincidencias = re.findall(
            r'(?im)^\s*TITULO_FINAL\s*:\s*(.+?)\s*$',
            texto
        )

        if len(coincidencias) != 1:
            raise ValueError(
                'No se ha identificado un único título'
            )

        titulo = limpiar(
            coincidencias[0]
        ).strip('"“”')

        if not validar_titulo_nebular(titulo, tema):
            raise ValueError(
                'Título rechazado por los controles de calidad'
            )

        print(
            'Título de Dato Nebular generado con IA:',
            titulo
        )

        return titulo

    except Exception as error:
        print(
            'AVISO: Título de IA rechazado:',
            error
        )
        print(
            'Usando título de respaldo:',
            respaldo
        )
        return respaldo


# =====================================================
# DATO NEBULAR — TEXTO DE LA MINIATURA
# =====================================================

def generar_texto_miniatura(tema, config):
    palabras = limpiar(tema).split()

    ignorar = {
        'por', 'que', 'qué', 'como',
        'cómo', 'funcionan', 'funciona',
        'se', 'forman', 'forma',
        'los', 'las', 'el', 'la',
        'un', 'una', 'de', 'del',
        'en', 'es', 'son', 'para',
        'con', 'tu', 'tus', 'y',
        'o', 'al'
    }

    relevantes = [
        palabra
        for palabra in palabras
        if palabra.lower().strip('¿?¡!.,')
        not in ignorar
    ]

    texto = ' '.join(relevantes[:5])

    if not texto:
        texto = config['miniatura_respaldo']

    return texto.upper().strip('¿?¡!., ')


def ajustar_lineas(
    texto,
    dibujo,
    tipografia,
    max_ancho
):
    palabras = texto.split()
    lineas = []
    actual = ''

    for palabra in palabras:
        prueba = (actual + ' ' + palabra).strip()

        caja = dibujo.textbbox(
            (0, 0),
            prueba,
            font=tipografia
        )

        if caja[2] - caja[0] <= max_ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra

    if actual:
        lineas.append(actual)

    return lineas


# =====================================================
# DATO NEBULAR — FONDO Y DECORACIÓN
# =====================================================

def dibujar_degradado(dibujo, color1, color2):
    for y in range(ALTO):
        t = y / (ALTO - 1)

        color = tuple(
            int(
                color1[i] * (1 - t)
                + color2[i] * t
            )
            for i in range(3)
        )

        dibujo.line(
            (0, y, ANCHO, y),
            fill=color,
            width=1
        )


def decorar_espacio(dibujo):
    for _ in range(130):
        x = random.randint(0, ANCHO - 1)
        y = random.randint(0, ALTO - 1)
        radio = random.randint(1, 4)

        dibujo.ellipse(
            (
                x - radio,
                y - radio,
                x + radio,
                y + radio
            ),
            fill=(
                255,
                255,
                255,
                random.randint(60, 180)
            )
        )

    dibujo.ellipse(
        (450, 300, 1150, 1000),
        fill=(35, 143, 215, 120),
        outline=(100, 220, 255, 220),
        width=15
    )

    dibujo.ellipse(
        (570, 430, 1030, 890),
        fill=(8, 20, 55, 190),
        outline=(255, 205, 65, 230),
        width=18
    )


def decorar_digital(dibujo):
    verde = (74, 255, 161, 105)
    verde_suave = (74, 255, 161, 40)

    for x in range(0, ANCHO, 90):
        dibujo.line(
            (x, 0, x, ALTO),
            fill=verde_suave,
            width=2
        )

    for y in range(0, ALTO, 90):
        dibujo.line(
            (0, y, ANCHO, y),
            fill=verde_suave,
            width=2
        )

    for _ in range(32):
        x = random.randint(40, 1030)
        y = random.randint(80, 900)
        largo = random.randint(50, 190)
        direccion = random.choice([-1, 1])

        final_x = max(
            20,
            min(1060, x + direccion * largo)
        )

        dibujo.line(
            [(x, y), (final_x, y)],
            fill=verde,
            width=4
        )

        dibujo.ellipse(
            (
                final_x - 7,
                y - 7,
                final_x + 7,
                y + 7
            ),
            fill=(74, 255, 161, 180)
        )

    escudo = [
        (540, 250),
        (790, 350),
        (765, 610),
        (540, 800),
        (315, 610),
        (290, 350)
    ]

    dibujo.polygon(
        escudo,
        fill=(7, 50, 46, 130)
    )

    dibujo.line(
        escudo + [escudo[0]],
        fill=(74, 255, 161, 190),
        width=14,
        joint='curve'
    )

    dibujo.arc(
        (455, 375, 625, 570),
        start=180,
        end=360,
        fill=(74, 255, 161, 210),
        width=18
    )

    dibujo.rounded_rectangle(
        (435, 465, 645, 655),
        radius=24,
        fill=(10, 95, 74, 220),
        outline=(74, 255, 161, 230),
        width=10
    )

    dibujo.ellipse(
        (525, 530, 555, 560),
        fill=(220, 255, 235, 255)
    )

    dibujo.line(
        (540, 550, 540, 595),
        fill=(220, 255, 235, 255),
        width=12
    )


def crear_miniatura(texto, config):
    color1, color2 = random.choice(
        config['colores']
    )

    imagen = Image.new(
        'RGB',
        (ANCHO, ALTO)
    )

    dibujo = ImageDraw.Draw(
        imagen,
        'RGBA'
    )

    dibujar_degradado(
        dibujo,
        color1,
        color2
    )

    if config['estilo'] == 'espacio':
        decorar_espacio(dibujo)
    else:
        decorar_digital(dibujo)

    dibujo.rounded_rectangle(
        (45, 980, 1035, 1500),
        radius=45,
        fill=(0, 0, 0, 190)
    )

    tamano = 115

    while tamano >= 40:
        tipografia = fuente(tamano)

        lineas = ajustar_lineas(
            texto,
            dibujo,
            tipografia,
            860
        )

        if len(lineas) <= 4:
            break

        tamano -= 5

    altura_linea = tamano + 22
    altura_total = len(lineas) * altura_linea

    y = 1240 - altura_total // 2

    for linea in lineas:
        caja = dibujo.textbbox(
            (0, 0),
            linea,
            font=tipografia
        )

        ancho_texto = caja[2] - caja[0]
        x = (ANCHO - ancho_texto) // 2

        dibujo.text(
            (x, y),
            linea,
            font=tipografia,
            fill=(255, 255, 255, 255),
            stroke_width=7,
            stroke_fill=(0, 0, 0, 255)
        )

        y += altura_linea

    dibujo.rounded_rectangle(
        (90, 1640, 990, 1790),
        radius=35,
        fill=(0, 0, 0, 190)
    )

    nombre = config['nombre']
    tamano_nombre = 65
    tipografia_nombre = fuente(tamano_nombre)

    while tamano_nombre > 30:
        caja = dibujo.textbbox(
            (0, 0),
            nombre,
            font=tipografia_nombre
        )

        if caja[2] - caja[0] <= 830:
            break

        tamano_nombre -= 3
        tipografia_nombre = fuente(tamano_nombre)

    caja = dibujo.textbbox(
        (0, 0),
        nombre,
        font=tipografia_nombre
    )

    x = (
        ANCHO - (caja[2] - caja[0])
    ) // 2

    dibujo.text(
        (x, 1680),
        nombre,
        font=tipografia_nombre,
        fill=config['acento']
    )

    MINIATURA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    imagen.save(
        MINIATURA,
        format='JPEG',
        quality=92,
        optimize=True
    )


# =====================================================
# AB-34.3 — IDENTIFICAR TEMAS ESPECÍFICOS
# =====================================================

def ab_texto(texto):
    return re.sub(
        r'[^a-z0-9]+',
        ' ',
        normalizar(texto)
    ).strip()


def ab_tiene(texto, patron):
    return bool(re.search(patron, texto))


def ab_clasificar(tema):
    t = ab_texto(tema)

    llamada = ab_tiene(
        t,
        r'\b(?:llamad\w*|vishing|llama\w*|por telefono|telefonica)\b'
    )

    clave = ab_tiene(
        t,
        r'\b(?:contrasen\w*|claves?|password\w*|credenciales)\b'
    )

    banco = ab_tiene(
        t,
        r'\b(?:banco\w*|bancari\w*|entidad financiera)\b'
    )

    empleo = ab_tiene(
        t,
        r'\b(?:empleo|trabajo|oferta laboral|entrevista)\b'
    )

    whatsapp = ab_tiene(t, r'\bwhatsapp\b')
    sms = ab_tiene(t, r'\b(?:sms|smishing|mensaje de texto)\b')
    enlace = ab_tiene(t, r'\b(?:enlaces?|links?|url|web sospechosa)\b')
    suplantacion = ab_tiene(t, r'\b(?:suplant\w*|fals\w*|fraud\w*)\b')
    tienda = ab_tiene(t, r'\b(?:tiendas?|comercio\w*|compra\w*)\b')
    chats = ab_tiene(t, r'\b(?:chats?|conversacion\w*|mensajeria|desconocid\w*)\b')

    if llamada and clave:
        return 'llamada_claves'

    if llamada and ab_tiene(
        t,
        r'\b(?:voz clonada|clonacion de voz|deepfake|imitacion de voz)\b'
    ):
        return 'llamada_voz'

    if (
        ab_tiene(t, r'\b(?:roban|robado|robo|sustraido)\b')
        and ab_tiene(t, r'\b(?:telefono|movil|smartphone)\b')
    ):
        return 'movil_robado'

    if llamada and banco:
        return 'llamada_banco'

    if empleo and whatsapp:
        return 'empleo_whatsapp'

    if sms and banco:
        return 'sms_banco'

    if whatsapp and (chats or suplantacion):
        return 'chats_whatsapp'

    if llamada:
        return 'llamadas'

    if ab_tiene(t, r'\b(?:tarjetas?|pases?) de embarque\b'):
        return 'embarque'

    if ab_tiene(t, r'\b(?:qr|quishing)\b'):
        return 'qr'

    if ab_tiene(t, r'\b(?:copias? de seguridad|backup|respaldo)\b'):
        return 'copias'

    if ab_tiene(t, r'\b(?:paqueteria|paquetes?|envio de paquete)\b'):
        return 'paqueteria'

    if tienda:
        return 'tiendas'

    if empleo:
        return 'empleo'

    if sms:
        return 'sms'

    if ab_tiene(t, r'\b(?:correo|email|phishing|e mail)\b'):
        return 'correo'

    if chats or whatsapp:
        return 'chats'

    if ab_tiene(t, r'\b(?:wifi|wi fi|router|red publica)\b'):
        return 'wifi'

    if ab_tiene(t, r'\b(?:malware|ransomware|virus|troyano)\b'):
        return 'malware'

    if clave:
        return 'contrasenas'

    if ab_tiene(
        t,
        r'\b(?:instagram|tiktok|facebook|redes sociales|perfil falso)\b'
    ):
        return 'redes'

    if enlace:
        return 'enlace'

    if ab_tiene(t, r'\b(?:datos personales|privacidad|permisos)\b'):
        return 'privacidad'

    return 'tema_especifico'


# =====================================================
# AB-34.3 — TÍTULOS Y MENSAJES
# =====================================================

def ab_reglas(tema):
    t = ab_texto(tema)
    categoria = ab_clasificar(tema)

    reglas = {
        'llamada_claves': (
            '¿Te piden tu contraseña por teléfono? Qué hacer',
            'TE PIDEN TU CLAVE',
            'POR TELÉFONO',
            'telefono'
        ),
        'llamada_voz': (
            'Cómo reconocer una llamada con voz clonada',
            '¿VOZ CLONADA?',
            'VERIFICA POR OTRO CANAL',
            'telefono'
        ),
        'movil_robado': (
            'Qué hacer si te roban el teléfono móvil',
            '¿TE ROBAN EL MÓVIL?',
            'PROTEGE TUS CUENTAS',
            'telefono'
        ),
        'llamada_banco': (
            '¿Te llama tu banco? Cómo comprobar si es auténtico',
            '¿TE LLAMA TU BANCO?',
            'VERIFICA SU IDENTIDAD',
            'telefono'
        ),
        'empleo_whatsapp': (
            '¿Trabajo por WhatsApp? Cómo detectar una oferta sospechosa',
            'EMPLEO POR WHATSAPP',
            'REVISA LA OFERTA',
            'mensaje'
        ),
        'sms_banco': (
            '¿SMS de tu banco? Cómo reconocer mensajes sospechosos',
            '¿SMS DE TU BANCO?',
            'COMPRUEBA EL ORIGEN',
            'mensaje'
        ),
        'chats_whatsapp': (
            'Cómo reconocer mensajes sospechosos en WhatsApp',
            'WHATSAPP',
            '¿MENSAJE SOSPECHOSO?',
            'mensaje'
        ),
        'llamadas': (
            'Cómo reconocer una llamada sospechosa y qué hacer',
            'LLAMADA SOSPECHOSA',
            'VERIFICA EL ORIGEN',
            'telefono'
        ),
        'embarque': (
            'Cómo proteger los datos de tu tarjeta de embarque',
            'TARJETA DE EMBARQUE',
            'CUIDA TUS DATOS',
            'billete'
        ),
        'qr': (
            'Cómo reconocer un código QR sospechoso',
            'CÓDIGO QR',
            'REVISA EL DESTINO',
            'qr'
        ),
        'copias': (
            'Cómo proteger y comprobar tus copias de seguridad',
            'COPIAS DE SEGURIDAD',
            '¿ESTÁN PROTEGIDAS?',
            'copia'
        ),
        'paqueteria': (
            'Cómo detectar mensajes sospechosos de paquetería',
            '¿UN PAQUETE PENDIENTE?',
            'COMPRUEBA EL AVISO',
            'paquete'
        ),
        'tiendas': (
            'Cómo detectar una tienda online sospechosa',
            'TIENDA ONLINE',
            '¿ES DE CONFIANZA?',
            'tienda'
        ),
        'empleo': (
            'Cómo reconocer una oferta de empleo sospechosa',
            'OFERTA DE TRABAJO',
            'REVISA LAS SEÑALES',
            'mensaje'
        ),
        'sms': (
            'Cómo detectar mensajes SMS sospechosos',
            'SMS SOSPECHOSO',
            'NO TE PRECIPITES',
            'mensaje'
        ),
        'correo': (
            'Cómo reconocer un correo electrónico sospechoso',
            'CORREO SOSPECHOSO',
            'COMPRUEBA EL REMITENTE',
            'mensaje'
        ),
        'chats': (
            'Cómo reconocer riesgos en chats con desconocidos',
            'CHAT CON DESCONOCIDOS',
            'REVISA QUIÉN ESCRIBE',
            'mensaje'
        ),
        'wifi': (
            'Cómo revisar la seguridad de una red wifi',
            'CONEXIÓN WIFI',
            'COMPRUEBA LA RED',
            'wifi'
        ),
        'malware': (
            'Cómo reconocer los riesgos del software malicioso',
            'SOFTWARE MALICIOSO',
            'REVISA LAS SEÑALES',
            'escudo'
        ),
        'contrasenas': (
            'Cómo proteger tus contraseñas frente a accesos indebidos',
            'PROTEGE TUS CLAVES',
            'EVITA ACCESOS AJENOS',
            'candado'
        ),
        'redes': (
            'Cómo detectar riesgos de seguridad en redes sociales',
            'REDES SOCIALES',
            'REVISA TU SEGURIDAD',
            'mensaje'
        ),
        'enlace': (
            'Cómo comprobar si un enlace es sospechoso',
            '¿ENLACE SOSPECHOSO?',
            'REVISA LA DIRECCIÓN',
            'enlace'
        ),
        'privacidad': (
            'Cómo proteger tu privacidad y tus datos personales',
            'TUS DATOS PERSONALES',
            'REVISA TU PRIVACIDAD',
            'candado'
        )
    }

    titulo, principal, apoyo, icono = reglas.get(
        categoria,
        (None, None, None, 'escudo')
    )

    if categoria == 'llamada_claves':
        if ab_tiene(
            t,
            r'\b(?:compart\w*|revel\w*|facilit\w*|dar)\b'
        ):
            titulo = (
                '¿Te piden una contraseña por teléfono? '
                'No la reveles'
            )
            apoyo = 'NO COMPARTAS LA CLAVE'

    elif categoria == 'tiendas':
        if ab_tiene(
            t,
            r'\b(?:pagaste|pagado|compraste|compra realizada)\b'
        ):
            titulo = (
                'Qué hacer si compraste en una '
                'tienda online sospechosa'
            )
            principal = '¿COMPRA SOSPECHOSA?'
            apoyo = 'REVISA EL PAGO'

        elif ab_tiene(
            t,
            r'\b(?:suplant\w*|clonad\w*)\b'
        ):
            titulo = (
                'Cómo identificar tiendas online '
                'que suplantan a otras'
            )
            principal = 'TIENDA SUPLANTADA'
            apoyo = 'COMPRUEBA LA WEB'

    elif categoria == 'copias':
        if ab_tiene(
            t,
            r'\b(?:fotos?|fotografias?|imagenes?)\b'
        ):
            titulo = (
                'Cómo proteger las copias '
                'de seguridad de tus fotos'
            )
            principal = 'COPIAS DE TUS FOTOS'
            apoyo = '¿ESTÁN PROTEGIDAS?'

    elif categoria == 'paqueteria':
        if ab_tiene(
            t,
            r'\b(?:sms|smishing)\b'
        ):
            titulo = (
                '¿SMS de paquetería? '
                'Cómo comprobar si es real'
            )
            principal = '¿SMS DE PAQUETERÍA?'
            apoyo = 'REVISA EL AVISO'

    elif categoria == 'empleo':
        if ab_tiene(
            t,
            r'\b(?:pago|pagar|dinero)\b'
        ):
            titulo = (
                '¿Te piden dinero por una oferta de empleo?'
            )
            principal = '¿PAGAR POR EMPLEO?'
            apoyo = 'SEÑAL DE ALERTA'

    # Conservar las preguntas "Qué hacer" y "Por qué".
    if (
        t.startswith('que hacer')
        or t.startswith('por que')
    ) and categoria not in (
        'llamada_claves',
        'empleo_whatsapp',
        'sms_banco',
        'llamada_banco',
        'movil_robado'
    ):
        titulo = limpiar(tema).strip()

    # Si la categoría no está prevista, conservar el tema.
    if categoria == 'tema_especifico':
        titulo = limpiar(tema).strip(' .¿?¡!')

        if titulo:
            if normalizar(titulo).startswith('como '):
                titulo = 'Cómo ' + titulo[5:]

            elif normalizar(titulo).startswith('que '):
                titulo = 'Qué ' + titulo[4:]

            elif normalizar(titulo).startswith('por que '):
                titulo = 'Por qué ' + titulo[8:]

            titulo = titulo[0].upper() + titulo[1:]

        else:
            raise ValueError(
                'AB-34.3: tema vacío'
            )

        principal = limpiar(tema).strip(
            '¿?¡! .'
        ).upper()

        principal = re.sub(
            r'^(?:CÓMO|COMO|QUÉ|QUE|POR QUÉ|POR QUE|'
            r'SEÑALES DE|CONSEJOS PARA|CONSEJOS SOBRE)\s+',
            '',
            principal
        )

        apoyo = ''

        # AB-78: no convertir un título descriptivo en una portada
        # ilegible o en una frase cortada (muestra del 23/11/2026).
        if ab_tiene(t, r'\\b(?:asistencia|soporte)\\s+tecnica\\b') and ab_tiene(
            t, r'\\b(?:llamada|telefono|telefonica)\\b'
        ):
            principal = '¿SOPORTE FALSO?'
            apoyo = 'NO DES ACCESO REMOTO'
            icono = 'telefono'

    if not 15 <= len(titulo) <= 100:
        if len(tema) <= 100:
            titulo = limpiar(tema)
        else:
            raise ValueError(
                'AB-34.3: el tema supera 100 caracteres '
                'y requiere un título revisado.'
            )

    if not principal.strip():
        raise ValueError(
            'AB-34.3: falta el concepto de la portada'
        )

    return {
        'categoria': categoria,
        'titulo': titulo,
        'principal': principal,
        'apoyo': apoyo,
        'icono': icono,
        'criterio': (
            'regla_tematica'
            if categoria != 'tema_especifico'
            else 'tema_literal'
        )
    }


# =====================================================
# AB-34.3 — AJUSTAR EL TEXTO
# =====================================================

def ab_fuente(tamano):
    return fuente(tamano)


def ab_centrar_texto(
    dibujo,
    texto,
    y,
    tipografia,
    color,
    ancho=980,
    sombra=0
):
    caja = dibujo.textbbox(
        (0, 0),
        texto,
        font=tipografia
    )

    dx = caja[2] - caja[0]
    x = (ANCHO - dx) / 2

    if dx > ancho:
        raise ValueError(
            'El texto no cabe en el área asignada'
        )

    if sombra:
        dibujo.text(
            (x + 3, y + 5),
            texto,
            font=tipografia,
            fill=(0, 0, 0, 180),
            stroke_width=sombra,
            stroke_fill=(0, 0, 0, 180)
        )

    dibujo.text(
        (x, y),
        texto,
        font=tipografia,
        fill=color
    )


def ab_ajustar_texto(
    dibujo,
    texto,
    max_ancho,
    max_lineas,
    alto_maximo,
    max_tamano=110,
    min_tamano=33
):
    for tamano in range(
        max_tamano,
        min_tamano - 1,
        -2
    ):
        tipo = ab_fuente(tamano)

        lineas = ajustar_lineas(
            texto,
            dibujo,
            tipo,
            max_ancho
        )

        paso = int(tamano * 1.22)

        ancho_real = max(
            (
                dibujo.textbbox(
                    (0, 0),
                    ln,
                    font=tipo
                )[2]
                for ln in lineas
            ),
            default=0
        )

        if (
            len(lineas) <= max_lineas
            and len(lineas) * paso <= alto_maximo
            and ancho_real <= max_ancho
        ):
            return tipo, lineas, paso

    raise ValueError(
        'AB-34.3: el texto de la miniatura '
        'no cabe sin recortarse.'
    )


# =====================================================
# AB-34.3 — ICONOS VECTORIALES
# =====================================================

def ab_icono(d, tipo):
    turquesa = (84, 236, 209, 255)
    blanco = (228, 254, 253, 255)
    amarillo = (255, 213, 110, 255)
    oscuro = (7, 28, 45, 255)

    # ======================================
    # TELÉFONO / MENSAJES / ENLACES
    # ======================================

    if tipo in ('telefono', 'mensaje', 'enlace'):
        d.rounded_rectangle(
            (390, 330, 690, 815),
            radius=58,
            fill=(10, 65, 79, 255),
            outline=turquesa,
            width=17
        )

        d.rounded_rectangle(
            (425, 410, 655, 713),
            radius=22,
            fill=(7, 29, 48, 255),
            outline=(48, 125, 134, 255),
            width=3
        )

        d.rounded_rectangle(
            (490, 363, 590, 378),
            radius=7,
            fill=turquesa
        )

        d.ellipse(
            (517, 744, 563, 790),
            fill=(23, 86, 92, 255),
            outline=turquesa,
            width=3
        )

        if tipo == 'telefono':
            d.arc(
                (464, 448, 611, 648),
                70, 289,
                fill=amarillo,
                width=25
            )

            d.ellipse(
                (459, 447, 491, 487),
                fill=amarillo
            )

            d.ellipse(
                (588, 608, 620, 648),
                fill=amarillo
            )

            d.ellipse(
                (615, 330, 719, 434),
                fill=(68, 29, 35, 255),
                outline=amarillo,
                width=7
            )

            d.line(
                (667, 355, 667, 390),
                fill=amarillo,
                width=11
            )

            d.ellipse(
                (661, 401, 674, 414),
                fill=amarillo
            )

        elif tipo == 'mensaje':
            d.rounded_rectangle(
                (452, 473, 626, 585),
                radius=19,
                fill=(21, 92, 105, 255),
                outline=turquesa,
                width=5
            )

            for yy in (510, 543):
                d.line(
                    (475, yy, 602, yy),
                    fill=blanco,
                    width=7
                )

            d.polygon(
                [
                    (494, 585),
                    (509, 617),
                    (533, 585)
                ],
                fill=(21, 92, 105, 255)
            )

        else:
            d.arc(
                (446, 476, 565, 626),
                315, 135,
                fill=amarillo,
                width=18
            )

            d.arc(
                (536, 476, 655, 626),
                135, 315,
                fill=turquesa,
                width=18
            )

    # ======================================
    # CÓDIGO QR
    # ======================================

    elif tipo == 'qr':
        d.rounded_rectangle(
            (302, 337, 778, 809),
            radius=36,
            fill=oscuro,
            outline=turquesa,
            width=12
        )

        for xx, yy in (
            (365, 405),
            (625, 405),
            (365, 650)
        ):
            d.rectangle(
                (xx, yy, xx + 103, yy + 103),
                outline=blanco,
                width=17
            )

            d.rectangle(
                (
                    xx + 35,
                    yy + 35,
                    xx + 68,
                    yy + 68
                ),
                fill=amarillo
            )

        for xx, yy in (
            (546, 578),
            (606, 592),
            (556, 674),
            (668, 676),
            (650, 743),
            (541, 754)
        ):
            d.rectangle(
                (xx, yy, xx + 29, yy + 29),
                fill=turquesa
            )

    # ======================================
    # TIENDA / PAQUETE / BILLETE
    # ======================================

    elif tipo in ('tienda', 'paquete', 'billete'):
        d.rounded_rectangle(
            (273, 411, 806, 750),
            radius=30,
            fill=(13, 62, 76, 255),
            outline=turquesa,
            width=11
        )

        if tipo == 'tienda':
            d.polygon(
                [
                    (258, 410),
                    (362, 308),
                    (715, 308),
                    (822, 410)
                ],
                fill=(27, 107, 116, 255)
            )

            for i in range(5):
                x = 295 + i * 98

                d.rectangle(
                    (x, 409, x + 58, 479),
                    fill=(
                        amarillo
                        if i % 2 == 0
                        else turquesa
                    )
                )

            d.rectangle(
                (488, 539, 608, 746),
                outline=blanco,
                width=10
            )

        elif tipo == 'paquete':
            d.line(
                (540, 411, 540, 744),
                fill=amarillo,
                width=12
            )

            d.line(
                (275, 530, 804, 530),
                fill=amarillo,
                width=12
            )

            d.polygon(
                [
                    (280, 411),
                    (540, 330),
                    (801, 411)
                ],
                fill=(15, 86, 97, 255),
                outline=turquesa
            )

        else:
            d.rounded_rectangle(
                (330, 469, 749, 690),
                radius=26,
                fill=(11, 37, 62, 255),
                outline=blanco,
                width=5
            )

            d.text(
                (374, 502),
                'BOARDING',
                font=ab_fuente(49),
                fill=turquesa
            )

            d.line(
                (374, 603, 682, 603),
                fill=amarillo,
                width=8
            )

    # ======================================
    # WIFI
    # ======================================

    elif tipo == 'wifi':
        for rect, width in (
            ((255, 345, 825, 916), 18),
            ((360, 460, 720, 820), 18),
            ((460, 555, 620, 712), 17)
        ):
            d.arc(
                rect,
                205, 335,
                fill=turquesa,
                width=width
            )

        d.ellipse(
            (513, 676, 567, 730),
            fill=amarillo
        )

    # ======================================
    # COPIAS DE SEGURIDAD
    # ======================================

    elif tipo == 'copia':
        d.rounded_rectangle(
            (277, 360, 803, 780),
            radius=35,
            fill=(13, 61, 76, 255),
            outline=turquesa,
            width=12
        )

        d.line(
            (365, 570, 715, 570),
            fill=blanco,
            width=12
        )

        d.arc(
            (399, 424, 681, 691),
            205, 28,
            fill=amarillo,
            width=17
        )

        d.polygon(
            [
                (429, 482),
                (400, 414),
                (374, 483)
            ],
            fill=amarillo
        )

    # ======================================
    # CANDADO / ESCUDO
    # ======================================

    else:
        escudo = [
            (540, 318),
            (786, 413),
            (742, 674),
            (540, 820),
            (338, 674),
            (294, 413)
        ]

        d.polygon(
            escudo,
            fill=(13, 62, 76, 255)
        )

        d.line(
            escudo + [escudo[0]],
            fill=turquesa,
            width=16
        )

        d.arc(
            (452, 444, 628, 630),
            180, 360,
            fill=amarillo,
            width=17
        )

        d.rounded_rectangle(
            (437, 537, 643, 703),
            radius=24,
            fill=(7, 32, 45, 255),
            outline=amarillo,
            width=10
        )

        d.ellipse(
            (524, 589, 556, 621),
            fill=blanco
        )

        d.line(
            (540, 621, 540, 650),
            fill=blanco,
            width=11
        )


# =====================================================
# AB-34.3 — CREAR MINIATURA
# =====================================================

def ab_miniatura(datos):
    imagen = Image.new(
        'RGB',
        (ANCHO, ALTO),
        (5, 21, 38)
    )

    d = ImageDraw.Draw(imagen, 'RGBA')

    # ======================================
    # FONDO
    # ======================================

    for yy in range(ALTO):
        ratio = yy / max(1, ALTO - 1)

        d.line(
            (0, yy, ANCHO, yy),
            fill=(
                int(5 + 7 * ratio),
                int(19 + 10 * ratio),
                int(35 + 17 * ratio),
                255
            )
        )

    for xx in range(45, ANCHO, 74):
        d.line(
            (xx, 175, xx, 1650),
            fill=(63, 180, 173, 29),
            width=2
        )

    for yy in range(180, 1650, 74):
        d.line(
            (40, yy, ANCHO - 40, yy),
            fill=(63, 180, 173, 29),
            width=2
        )

    # ======================================
    # CABECERA DEL CANAL
    # ======================================

    d.rounded_rectangle(
        (58, 93, 1022, 242),
        radius=36,
        fill=(10, 43, 60, 255),
        outline=(64, 198, 179, 255),
        width=4
    )

    ab_centrar_texto(
        d,
        'ALERTA BINARIA',
        132,
        ab_fuente(71),
        (211, 255, 245, 255),
        ancho=900
    )

    d.line(
        (125, 259, 955, 259),
        fill=(244, 202, 112, 255),
        width=5
    )

    # ======================================
    # ICONO
    # ======================================

    d.ellipse(
        (238, 299, 842, 897),
        fill=(10, 48, 64, 155),
        outline=(48, 123, 130, 180),
        width=6
    )

    ab_icono(d, datos['icono'])

    # ======================================
    # TEXTO PRINCIPAL
    # ======================================

    d.rounded_rectangle(
        (58, 953, 1022, 1497),
        radius=43,
        fill=(1, 13, 27, 225),
        outline=(46, 125, 131, 255),
        width=4
    )

    tipografia, lineas, paso = ab_ajustar_texto(
        d,
        datos['principal'],
        866,
        4,
        450,
        max_tamano=112,
        min_tamano=30
    )

    altura = len(lineas) * paso
    y = 1186 - altura / 2

    for linea in lineas:
        ab_centrar_texto(
            d,
            linea,
            int(y),
            tipografia,
            (255, 255, 255, 255),
            ancho=885,
            sombra=1
        )

        y += paso

    # ======================================
    # TEXTO SECUNDARIO
    # ======================================

    if datos['apoyo']:
        d.rounded_rectangle(
            (95, 1532, 985, 1667),
            radius=35,
            fill=(24, 68, 75, 240),
            outline=(238, 194, 102, 255),
            width=4
        )

        tipografia2, lineas2, paso2 = ab_ajustar_texto(
            d,
            datos['apoyo'],
            815,
            2,
            104,
            max_tamano=55,
            min_tamano=29
        )

        yy = 1600 - (len(lineas2) * paso2) / 2

        for linea in lineas2:
            ab_centrar_texto(
                d,
                linea,
                int(yy),
                tipografia2,
                (255, 220, 146, 255),
                ancho=835
            )

            yy += paso2

    # ======================================
    # PIE DE LA MINIATURA
    # ======================================

    d.line(
        (115, 1753, 965, 1753),
        fill=(67, 157, 155, 255),
        width=3
    )

    ab_centrar_texto(
        d,
        'CIBERSEGURIDAD EN 1 MINUTO',
        1805,
        ab_fuente(40),
        (162, 220, 215, 255),
        ancho=920
    )

    MINIATURA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    imagen.save(
        MINIATURA,
        format='JPEG',
        quality=94,
        optimize=True
    )


# =====================================================
# AB-34.3 — GUARDAR TÍTULO Y MINIATURA
# =====================================================

def ab_generar_presentacion(tema):
    datos = ab_reglas(tema)
    titulo = datos['titulo']

    if len(titulo) > 100:
        raise ValueError(
            'AB-34.3: título de YouTube demasiado largo'
        )

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    TITULO.write_text(
        titulo,
        encoding='utf-8'
    )

    ab_miniatura(datos)

    reporte = (
        RAIZ / 'videos/informe_miniatura_alerta.json'
    )

    reporte.write_text(
        json.dumps(
            {
                'canal': 'alerta_binaria',
                'fase': 'AB-34.3',
                'fecha_utc': datetime.now(
                    timezone.utc
                ).isoformat(),
                'tema': tema,
                'categoria': datos['categoria'],
                'titulo': titulo,
                'miniatura_principal': datos['principal'],
                'miniatura_apoyo': datos['apoyo'],
                'icono': datos['icono'],
                'criterio': datos['criterio'],
                'modelo_ia_adicional': False
            },
            ensure_ascii=False,
            indent=2
        ) + '\n',
        encoding='utf-8'
    )

    print('AB-34.3 — tema:', tema)
    print('AB-34.3 — categoría:', datos['categoria'])
    print('AB-34.3 — título:', titulo)
    print(
        'AB-34.3 — titular miniatura:',
        datos['principal']
    )
    print(
        'AB-34.3 — apoyo miniatura:',
        datos['apoyo']
    )
    print(
        'AB-34.3 — imagen:',
        MINIATURA
    )

    return datos


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        '--canal',
        choices=list(CANALES),
        default='dato_nebular'
    )

    args = parser.parse_args()
    config = CANALES[args.canal]

    if not TEMA.is_file():
        raise FileNotFoundError(
            'Falta guiones/tema_actual.txt'
        )

    if not GUION.is_file():
        raise FileNotFoundError(
            'Falta guiones/guion.txt'
        )

    tema = limpiar(
        TEMA.read_text(
            encoding='utf-8'
        )
    )

    guion = limpiar(
        GUION.read_text(
            encoding='utf-8'
        )
    )

    if not tema:
        raise RuntimeError(
            'El tema está vacío.'
        )

    if len(guion.split()) < 40:
        raise RuntimeError(
            'El guion es demasiado corto.'
        )

    guion_normalizado = normalizar(guion)

    expresiones_prohibidas = [
        'eres un experto',
        'tu tarea es',
        'tema obligatorio',
        'reglas obligatorias',
        'devuelve solamente',
        'no incluyas titulos',
        'guion original en espanol',
        'como modelo de lenguaje'
    ]

    if any(
        expresion in guion_normalizado
        for expresion in expresiones_prohibidas
    ):
        raise RuntimeError(
            'El guion contiene instrucciones internas. '
            'Presentación cancelada.'
        )

    if args.canal == 'dato_nebular':
        titulo = generar_titulo_dato_nebular(
            tema,
            guion
        )
    else:
        ab_generar_presentacion(tema)
        return

    # ======================================
    # DATO NEBULAR — SALIDA ORIGINAL
    # ======================================

    texto_miniatura = generar_texto_miniatura(
        tema,
        config
    )

    TITULO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    TITULO.write_text(
        titulo,
        encoding='utf-8'
    )

    crear_miniatura(
        texto_miniatura,
        config
    )

    print('==============================')
    print('PRESENTACIÓN GENERADA')
    print('==============================')
    print('Canal:', config['nombre'])
    print('Título:', titulo)
    print('Texto miniatura:', texto_miniatura)
    print('Archivo:', MINIATURA)
    print('Resolución:', ANCHO, 'x', ALTO)


if __name__ == '__main__':
    main()
