"""AB-32.2 — Generación de guiones de Alerta Binaria.

Incluye:
- Selección inteligente AB-30.4.
- Lista de temas revisados AB-30.3.
- Reintentos guiados AB-31.2.
- Recuperación de borradores AB-32.2.
- Auditoría editorial AB-32.1.
- Compatibilidad con Dato Nebular.
"""

import argparse
import json
import os
import random
import re
from rigor_cientifico_dn42 import instrucciones_tema, errores_especificos
import subprocess
import unicodedata
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "guiones"
LLAMA = RAIZ / "llama.cpp/build/bin/llama-cli"
MODELO = RAIZ / "modelo.gguf"

MAX_INTENTOS = 4


# =====================================================
# CONFIGURACIÓN DE CANALES
# =====================================================

FRASES = {
    "dato_nebular": [
        "Suscríbete a Dato Nebular para descubrir más curiosidades.",
        "Si te gusta la ciencia, suscríbete a Dato Nebular.",
        "Sigue a Dato Nebular para no perderte nuevas curiosidades.",
        "¿Te gustan estos datos? Suscríbete para descubrir más.",
    ],
    "alerta_binaria": [
        "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital.",
        "Sigue a Alerta Binaria para proteger mejor tu privacidad.",
        "Descubre más consejos de ciberseguridad en Alerta Binaria.",
    ],
}


PATRONES_PROHIBIDOS = [
    r"eres un experto",
    r"tu tarea es",
    r"tema obligatorio",
    r"reglas obligatorias",
    r"instrucciones\s*:",
    r"escribe solamente",
    r"escribe aproximadamente",
    r"devuelve unicamente",
    r"devuelve solamente",
    r"texto de la narracion",
    r"guion original en espanol",
    r"youtube short sobre",
    r"no incluyas titulos",
    r"no incluyas etiquetas",
    r"no inventes amenazas",
    r"no proporciones instrucciones",
    r"no presentes riesgos hipoteticos",
    r"llama\.cpp",
    r"tokens predicted",
    r"prompt eval",
    r"como modelo de lenguaje",
    r"como inteligencia artificial",
    r"loading model",
    r"available commands",
    r"exiting\.\.\.",
    r"^\s*(tema|guion|narracion|respuesta)\s*:",
]


PATRONES_DATOS_NO_VERIFICADOS = [
    r"\b\d+(?:[.,]\d+)?\s*%",
    r"\bsegun (?:un |una )?(?:estudio|informe|investigacion)",
    r"\bun estudio (?:de|realizado|demuestra|revela)",
    r"\b(?:la universidad|investigadores|cientificos) "
    r"(?:de|han demostrado|descubrieron)",
    r"\besta demostrado que",
    r"\b(?:millones|miles) de personas",
]


# =====================================================
# NORMALIZACIÓN
# =====================================================

def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


# =====================================================
# LIMPIAR RESPUESTA DE QWEN3
# =====================================================

def limpiar_guion(texto):

    texto = re.sub(
        r"\x1b\[[0-9;]*m",
        "",
        texto
    )

    marcador = re.search(
        r"\.\.\.\s*\(truncated\)",
        texto,
        re.I
    )

    if marcador:
        texto = texto[marcador.end():]

    elif any(
        x in texto
        for x in (
            "Loading model...",
            "available commands:",
            "TEMA:",
            "/no_think Escribe",
        )
    ):
        raise ValueError(
            "No se pudo separar el prompt "
            "de la respuesta de Qwen3"
        )

    texto = re.split(
        r"\s*>\s*Exiting\.\.\.",
        texto,
        maxsplit=1,
        flags=re.I
    )[0]

    texto = re.split(
        r"(?:llama_perf_|prompt eval|eval time)",
        texto,
        maxsplit=1,
        flags=re.I
    )[0]

    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.I | re.S
    )

    if re.search(r"</?think>", texto, re.I):
        raise ValueError(
            "Qwen3 devolvió razonamiento incompleto"
        )

    texto = re.sub(
        r"<\|[^>]+\|>",
        "",
        texto
    )

    texto = re.sub(
        r"^```(?:text|markdown)?\s*|\s*```$",
        "",
        texto.strip(),
        flags=re.I
    )

    texto = " ".join(texto.split()).strip()

    if not texto:
        raise ValueError(
            "No se ha extraído ninguna narración"
        )

    return texto


# =====================================================
# LEER ARCHIVOS JSON
# =====================================================

def leer_lista(ruta):

    datos = json.loads(
        ruta.read_text(encoding="utf-8")
    )

    if not isinstance(datos, list) or not all(
        isinstance(x, str) and x.strip()
        for x in datos
    ):
        raise ValueError(
            f"{ruta} debe contener una lista "
            "de temas no vacíos"
        )

    return datos


# =====================================================
# CONFIGURACIÓN
# =====================================================

def configuracion(canal):

    carpeta = RAIZ / "canales" / canal

    datos = json.loads(
        (carpeta / "config.json").read_text(
            encoding="utf-8"
        )
    )

    if datos.get("id") != canal:
        raise RuntimeError(
            "Configuración de canal incorrecta"
        )

    return (
        RAIZ / datos["temas"],
        RAIZ / datos["historial"],
        carpeta / "prompt.txt"
    )


# =====================================================
# AB-31.2 — CONCEPTOS OBLIGATORIOS DEL TEMA
# =====================================================

ANCLAS_TEMA_ALERTA = (
    (r"\bwhatsapp\b", "WhatsApp"),
    (r"\binstagram\b", "Instagram"),
    (r"\btiktok\b", "TikTok"),
    (r"\bfacebook\b", "Facebook"),
    (r"\btelegram\b", "Telegram"),
    (r"\bbizum\b", "Bizum"),
    (r"\bapple id\b", "Apple ID"),
    (r"\bsteam\b", "Steam"),
    (r"\bsms\b|\bsmishing\b", "SMS"),
    (r"\bqr\b|\bquishing\b", "código QR"),

    (
        r"\bofertas? de (?:trabajo|empleo)\b",
        "oferta de trabajo"
    ),

    (
        r"\b(?:tarjetas?|pases?) de embarque\b",
        "tarjeta de embarque"
    ),

    (
        r"\b(?:codigos? de (?:verificacion|confirmacion))\b",
        "código de verificación"
    ),

    (r"\b(?:tiendas?|comercios?)\b", "tienda"),
    (r"\b(?:bancos?|bancarios?|bancarias?)\b", "banco"),
    (r"\b(?:chats?|conversaciones?)\b", "chat"),
    (r"\bdesconocid\w*\b", "desconocidos"),
    (r"\b(?:correos?|emails?)\b", "correo electrónico"),
    (r"\b(?:enlaces?|links?)\b", "enlace"),
    (r"\bsuplant\w*\b", "suplantación"),
    (r"\bcontrasen\w*\b", "contraseña"),
    (r"\b(?:wi ?fi|router)\b", "wifi o router"),

    (
        r"\b(?:videollamadas?|videoconferencias?)\b",
        "videollamada"
    ),
)


def anclas_tema_alerta(tema):

    texto = re.sub(
        r"[^a-z0-9]+",
        " ",
        normalizar(tema)
    ).strip()

    resultado = []

    for patron, etiqueta in ANCLAS_TEMA_ALERTA:

        if (
            re.search(patron, texto)
            and etiqueta not in resultado
        ):
            resultado.append(etiqueta)

    return resultado[:3]


# =====================================================
# AB-32.2 — CONSTRUIR PROMPT
# =====================================================

def crear_prompt(
    tema,
    ruta_prompt,
    correccion="",
    borrador=""
):

    plantilla = ruta_prompt.read_text(
        encoding="utf-8"
    )

    if "{tema}" not in plantilla:
        raise RuntimeError(
            "El prompt no contiene {tema}"
        )

    instrucciones = plantilla.replace(
        "{tema}",
        tema
    )

    # Dato Nebular mantiene su prompt anterior.

    if ruta_prompt.parent.name == "dato_nebular":

        return (
            instrucciones
            + "\n\nDN-41 RETENCIÓN: Empieza directamente "
            "con un dato verificable, concreto y sorprendente "
            "sobre el tema exacto. La primera frase debe "
            "aportar información o plantear una pregunta "
            "específica que responderás inmediatamente. "
            "No uses saludos, introducciones del canal, "
            "frases de relleno ni llamadas a suscribirse. "
            "Presenta el fenómeno antes del contexto; "
            "desarrolla la explicación de forma progresiva "
            "y termina con una conclusión breve. "
            "Conserva el tono científico, sin cifras "
            "inventadas ni afirmaciones no verificables. "
            "No copies instrucciones del prompt. "
            + instrucciones_tema(tema)
        )

    anclas = anclas_tema_alerta(tema)

    refuerzo = (
        "\n\nCONTROL FINAL ANTES DE RESPONDER: "
        "Escribe exactamente 7 frases y entre "
        "80 y 95 palabras en total. "
        "No escribas una versión abreviada "
        "ni una despedida. "
        "La primera frase debe tratar el "
        "tema exacto. "
    )

    if anclas:

        refuerzo += (
            "Menciona explícitamente en la narración: "
            + ", ".join(anclas)
            + ". No basta con aludir a ellos "
            "de forma genérica. "
        )

    # ======================================
    # AB-31.2 — CORRECCIÓN DEL ERROR
    # ======================================

    if correccion:

        refuerzo += (
            "\nCORRECCIÓN DEL INTENTO ANTERIOR: "
            + correccion[:650]
            + "\nDevuelve únicamente el NUEVO "
            "guion completo, sin comentarios "
            "sobre las correcciones."
        )

    # ======================================
    # AB-32.2 — REESCRIBIR UN BORRADOR
    # ======================================

    if borrador:

        refuerzo += (
            "\nBORRADOR ANTERIOR PARA REESCRIBIR "
            "(NO ES LA RESPUESTA):\n"
            + borrador[:1700]
            + "\nFIN DEL BORRADOR.\n"

            "Reescribe desde cero el texto anterior. "
            "Mantén el tema concreto, el ejemplo y "
            "las medidas de protección, pero elimina "
            "repeticiones y relleno o añade contexto "
            "útil según indique la corrección. "

            "No agregues datos que no estén justificados. "
            "Devuelve exactamente 7 frases, entre 80 y "
            "95 palabras, en un único párrafo y SIN "
            "copiar estas instrucciones."
        )

    return (
        "/no_think\n"
        + instrucciones
        + refuerzo
    )


# =====================================================
# AB-31.2 — PREPARAR CORRECCIÓN DEL SIGUIENTE INTENTO
# =====================================================

def correccion_siguiente_alerta(
    tema,
    guion,
    error
):

    partes = []

    palabras = (
        len(guion.split())
        if guion
        else 0
    )

    # ======================================
    # GUION DEMASIADO CORTO
    # ======================================

    if 0 < palabras < 70:

        partes.append(
            f"El borrador tenía solo {palabras} palabras. "
            "Debes escribir de 80 a 95 palabras, "
            "en 7 frases de aproximadamente 12 a 14 "
            "palabras. Amplía con una señal verificable "
            "y medidas concretas; no añadas relleno."
        )

    # ======================================
    # GUION DEMASIADO LARGO
    # ======================================

    elif palabras > 100:

        partes.append(
            f"El borrador tenía {palabras} palabras. "
            "Redúcelo a 80-95 palabras y 7 frases. "
            "Elimina frases redundantes y ejemplos "
            "secundarios, pero conserva el tema "
            "concreto y dos medidas de protección."
        )

    # ======================================
    # OTRO ERROR EDITORIAL
    # ======================================

    else:

        partes.append(
            "El borrador anterior no superó los "
            "controles editoriales. Redáctalo de "
            "nuevo con 7 frases y 80-95 palabras."
        )

    # ======================================
    # REFORZAR CONCEPTOS DEL TEMA
    # ======================================

    anclas = anclas_tema_alerta(tema)

    if anclas:

        partes.append(
            "Nombra expresamente: "
            + ", ".join(anclas)
            + "."
        )

    # ======================================
    # INFORMACIÓN DE LA AUDITORÍA
    # ======================================

    if (
        "Auditoría editorial" in str(error)
        and guion
    ):

        try:

            from revisar_guion_alerta import relacion_tema

            relacion = relacion_tema(
                tema,
                guion
            )

            ausentes = relacion.get(
                "dominios_ausentes",
                []
            )

            extras = relacion.get(
                "conceptos_adicionales_ausentes",
                []
            )

            if ausentes:

                partes.append(
                    "Faltan conceptos del tema: "
                    + ", ".join(ausentes[:3])
                    + "."
                )

            if extras:

                partes.append(
                    "Falta vocabulario específico: "
                    + ", ".join(extras[:3])
                    + "."
                )

        except (
            ImportError,
            AttributeError,
            ValueError,
            TypeError
        ):
            pass

    partes.append(
        "Explica la situación exacta y dos "
        "medidas útiles. No inventes datos "
        "ni incluyas títulos o despedidas."
    )

    return " ".join(partes)[:650]


# =====================================================
# GENERACIÓN LOCAL CON QWEN3
# =====================================================

def generar(
    tema,
    ruta_prompt,
    temperatura,
    correccion="",
    borrador=""
):

    if not LLAMA.is_file():
        raise FileNotFoundError(
            "No se encuentra llama-cli"
        )

    if not MODELO.is_file():
        raise FileNotFoundError(
            "No se encuentra modelo.gguf"
        )

    comando = [
        str(LLAMA),

        "-m",
        str(MODELO),

        "-p",
        crear_prompt(
            tema,
            ruta_prompt,
            correccion,
            borrador
        ),

        "-n",
        (
            "320"
            if ruta_prompt.parent.name == "alerta_binaria"
            else "350"
        ),

        "-c",
        "4096",

        "--temp",
        str(temperatura),

        "--no-display-prompt",
        "--simple-io",
        "--no-show-timings",
    ]

    resultado = subprocess.run(
        comando,
        cwd=RAIZ,
        capture_output=True,
        text=True,
        timeout=240,
        check=False
    )

    if resultado.returncode:

        raise RuntimeError(
            "Fallo al generar el guion: "
            + resultado.stderr[-1000:]
        )

    return limpiar_guion(resultado.stdout)


# =====================================================
# VALIDACIÓN BÁSICA DEL GUION
# =====================================================

def validar_guion(
    guion,
    tema,
    canal
):

    if not guion:
        raise ValueError(
            "La IA devolvió un texto vacío"
        )

    minimo, maximo = (
        (55, 110)
        if canal == "dato_nebular"
        else (70, 100)
    )

    n = len(guion.split())

    if n < minimo:
        raise ValueError(
            f"Guion demasiado corto: "
            f"{n} palabras (mínimo {minimo})"
        )

    if n > maximo:
        raise ValueError(
            f"Guion demasiado largo: "
            f"{n} palabras (máximo {maximo})"
        )

    texto = normalizar(guion)

    for patron in PATRONES_PROHIBIDOS:

        if re.search(
            patron,
            texto,
            re.I | re.M
        ):
            raise ValueError(
                "El guion contiene instrucciones "
                "internas: " + patron
            )

    if any(x in guion for x in "{}<>"):
        raise ValueError(
            "El guion contiene marcadores internos"
        )

    if re.search(
        r"(^|\s)[#*]{1,3}\s",
        guion
    ):
        raise ValueError(
            "El guion contiene Markdown"
        )

    if re.search(
        r"\b(?:INSTRUCCIONES|REGLAS|PROMPT)\b",
        guion,
        re.I
    ):
        raise ValueError(
            "El guion contiene instrucciones"
        )

    if any(
        normalizar(nombre) in texto

        for nombre in (
            "Dato Nebular",
            "Alerta Binaria"
        )
    ):
        raise ValueError(
            "La IA ha incluido el nombre del canal"
        )

    if len(re.findall(r"[.!?]", guion)) < 3:
        raise ValueError(
            "El guion no tiene suficientes frases"
        )

    frases = [
        normalizar(s.strip())

        for s in re.split(
            r"(?<=[.!?])\s+",
            guion
        )

        if len(s.split()) >= 5
    ]

    if len(frases) != len(set(frases)):
        raise ValueError(
            "El guion contiene frases repetidas"
        )

    for patron in PATRONES_DATOS_NO_VERIFICADOS:

        if re.search(
            patron,
            texto,
            re.I
        ):
            raise ValueError(
                "Cifra o atribución no verificada: "
                + patron
            )

    if canal == "dato_nebular":
        errores_ciencia = errores_especificos(tema, guion)
        if errores_ciencia:
            raise ValueError(
                "DN-42: precisión científica insuficiente: "
                + "; ".join(errores_ciencia)
            )

    return True


# =====================================================
# DATO NEBULAR — CLASIFICADOR ORIGINAL
# =====================================================

def concepto_dato_nebular(tema):

    texto = normalizar(
        " ".join(tema.strip().split())
    )

    texto = re.sub(
        r"[^a-z0-9\s]",
        " ",
        texto
    )

    texto = re.sub(
        r"\s+",
        " ",
        texto
    ).strip()

    texto = re.sub(
        r"^(?:como funcionan?|como se estudian?|"
        r"que tienen? de sorprendente)\s+",
        "",
        texto
    )

    return texto.strip()


def clasificar_tema_dato_nebular(tema):

    texto = normalizar(tema)

    espacio_fisica = (
        "planeta", "estrella", "galaxia",
        "nebulosa", "agujero negro",
        "satelite", "asteroide", "meteorito",
        "cometa", "supernova", "orbita",
        "gravedad", "gravitac", "relatividad",
        "cuantic", "radiacion", "foton",
        "electron", "proton", "neutron",
        "fisica", "onda", "magnet",
        "aceleracion", "fusion nuclear",
        "fision nuclear", "hidrogeno",
        "jupiter", "saturno", "neptuno",
        "pluton", "venus", "urano",
        "el sol", "solar", "la luna",
        "lunas", "hubble", "webb",
        "telescopio", "astronomic",
        "exoplaneta", "espacial",
        "cosmos", "universo",
        "energia oscura", "materia oscura",
        "marte", "disco de acrecion",
    )

    naturaleza = (
        "oceano", "abisal", "profundidad",
        "antart", "desierto", "volcan",
        "tornado", "huracan", "tormenta",
        "rayos", "tsunami", "terremoto",
        "geiser", "cueva", "duna",
        "aurora polar", "animal", "especie",
        "depredador", "tiburon", "orca",
        "pulpo", "sepia", "camaleon",
        "serpiente", "tardigrado", "medusa",
        "cachalote", "pinguino", "cocodrilo",
        "canguro", "flamenco", "gecko",
        "ajolote", "lobo", "luciernaga",
        "albatros", "cactus", "arrecife",
        "coral", "tropical", "migracion",
        "oso polar", "elefante", "pez",
        "peces", "murcielago", "escarabajo",
        "hormiga", "rana", "plancton",
        "fosa marina", "fosas marinas",
    )

    cuerpo = (
        "cerebro", "memoria", "sueno",
        "dormir", "neurona", "corazon",
        "pulmon", "sangre", "globulo",
        "musculo", "hueso", "insulina",
        "higado", "rinon", "el ojo",
        "los ojos", "oido", "piel",
        "estomago", "hormona", "sistema inmun",
        "anticuerpo", "gusto", "olfato",
        "diente", "fatiga", "respiracion",
        "parpadeo", "reflejo",
        "temperatura corporal", "tos",
        "hipo", "estornudo", "bostezo",
        "dolor", "adrenalina", "lagrima",
        "cicatrizacion", "microbiota",
        "cartilago", "tendon", "fiebre",
        "papila gustativa",
    )

    if any(
        clave in texto
        for clave in espacio_fisica
    ):
        return "espacio_fisica"

    if any(
        clave in texto
        for clave in naturaleza
    ):
        return "naturaleza"

    if any(
        clave in texto
        for clave in cuerpo
    ):
        return "cuerpo"

    return "otros"


# =====================================================
# AB-30.2 — TEMAS ORIGINALES PRIORITARIOS
# =====================================================

TEMAS_PRIORITARIOS_ALERTA = {
    "Cómo identificar un SMS falso de tu banco",
    "Señales de un correo electrónico de phishing",
    "Qué hacer si pulsaste un enlace sospechoso",
    "Cómo detectar un código QR fraudulento",
    "Por qué no debes compartir códigos de verificación",
    "Cómo reconocer una llamada que suplanta a tu banco",
    "Qué es el smishing y cómo protegerte",
    "Qué es el vishing y cómo protegerte",
    "Cómo identificar una tienda online falsa",
    "Cómo detectar una oferta de empleo fraudulenta",
    "Cómo evitar estafas en compraventa de segunda mano",
    "Qué hacer ante una falsa multa recibida por SMS",
    "Cómo reconocer una estafa de paquetería",
    "Cómo identificar un perfil falso en redes sociales",
    "Cómo comprobar si un enlace es sospechoso",
    "Por qué usar contraseñas diferentes",
    "Cómo funciona un gestor de contraseñas",
    "Qué es la autenticación en dos pasos",
    "Diferencias entre SMS y aplicaciones de autenticación",
    "Cómo revisar permisos de aplicaciones en el móvil",
    "Cómo mejorar la privacidad de WhatsApp",
    "Cómo detectar sesiones desconocidas en tus cuentas",
    "Qué hacer si te roban el teléfono",
    "Cómo configurar copias de seguridad seguras",
    "Qué información revela una fotografía compartida",
    "Qué riesgos tiene conectarse a una red WiFi pública",
    "Cómo proteger el router de casa",
    "Por qué es importante actualizar las aplicaciones",
    "Cómo reconocer una extensión de navegador peligrosa",
    "Cómo comprobar si tu correo aparece en una filtración",
    "Qué es el robo de identidad digital",
    "Qué hacer si alguien suplanta tu identidad",
    "Cómo detectar una voz clonada por inteligencia artificial",
    "Qué son los deepfakes y cómo identificarlos",
    "Cómo verificar un vídeo viral sospechoso",
    "Cómo reconocer imágenes falsas creadas con IA",
    "Qué es una estafa romántica online",
    "Cómo detectar falsas inversiones difundidas en redes",
    "Qué es un ataque de ingeniería social",
    "Cómo proteger las cuentas de menores en Internet",
    "Cómo configurar alertas de inicio de sesión",
    "Qué hacer si te hackean una cuenta de Instagram",
    "Cómo reconocer una falsa asistencia técnica",
    "Cómo evitar fraudes con pagos por Bizum",
    "Qué comprobar antes de instalar una APK",
    "Cómo detectar notificaciones falsas del navegador",
    "Cómo proteger tus archivos frente al ransomware",
    "Por qué no debes reutilizar contraseñas filtradas",
    "Cómo verificar una web antes de introducir datos",
    "Qué hacer tras compartir datos en una web fraudulenta",
}


# =====================================================
# AB-30.2 — PLANTILLAS AMBIGUAS
# =====================================================

PATRONES_AMBIGUOS_ALERTA = (
    r"^como verificar que .+ sea legitimo$",
    r"^como verificar que .+ sean legitimos$",
    r"^senales de que alguien esta abusando de ",
    r"^como reconocer intentos de suplantacion mediante ",
    r"^como explicar los riesgos de .+ a tu familia$",
    r"^que informacion privada puede exponerse con ",
    r"^que hacer despues de un incidente relacionado con ",
    r"^como revisar la configuracion de seguridad de ",
    r"^que practicas conviene evitar al utilizar ",
    r"^como distinguir un aviso autentico de uno falso sobre ",
)


PLANTILLAS_ALERTA = (
    (r"^como proteger tus datos al usar ", 34),
    (r"^que hacer si sospechas un fraude con ", 30),
    (r"^como reducir el riesgo de estafas vinculadas a ", 29),
    (r"^como detectar riesgos relacionados con ", 23),
    (r"^tres senales de alerta en ", 21),
    (r"^errores frecuentes al utilizar ", 15),
    (r"^que comprobar antes de confiar en ", 10),
    (r"^consejos para principiantes sobre ", -15),
    (r"^mitos y realidades sobre ", -20),
)


MIN_PUNTUACION_ALERTA = 70


# =====================================================
# AB-30.2 — COMBINACIONES PERMITIDAS
# =====================================================

BASES_PERMITIDAS_ALERTA = {

    "como detectar riesgos relacionados con ": {
        "transferencias inmediatas",
        "correos con archivos adjuntos",
        "grupos publicos",
        "cuentas verificadas falsas",
        "frases de contrasena",
        "permisos de accesibilidad",
        "apple id",
        "windows defender",
        "gatekeeper",
        "contrasena del router",
        "clonacion de voz",
        "tiendas clonadas",
        "ofertas de teletrabajo",
        "control parental",
        "fraude del ceo",
        "archivos cifrados",
        "metadatos de fotos",
        "carteras digitales",
        "cuentas de steam",
        "televisores conectados",
        "wifi de hoteles",
        "certificados https",
        "cuenta comprometida",
        "modo incognito",
        "gusanos informaticos",
    },

    "tres senales de alerta en ": {
        "transferencias inmediatas",
        "correos con archivos adjuntos",
        "grupos publicos",
        "cuentas verificadas falsas",
        "permisos de accesibilidad",
        "contrasena del router",
        "clonacion de voz",
        "tiendas clonadas",
        "ofertas de teletrabajo",
        "fraude del ceo",
        "carteras digitales",
        "cuentas de steam",
        "wifi de hoteles",
        "certificados https",
    },

    "que hacer si sospechas un fraude con ": {
        "transferencias inmediatas",
        "correos con archivos adjuntos",
        "cuentas verificadas falsas",
        "apple id",
        "clonacion de voz",
        "tiendas clonadas",
        "ofertas de teletrabajo",
        "fraude del ceo",
        "carteras digitales",
        "cuentas de steam",
        "wifi de hoteles",
    },

    "como proteger tus datos al usar ": {
        "transferencias inmediatas",
        "grupos publicos",
        "frases de contrasena",
        "permisos de accesibilidad",
        "apple id",
        "windows defender",
        "gatekeeper",
        "contrasena del router",
        "carteras digitales",
        "cuentas de steam",
        "televisores conectados",
        "wifi de hoteles",
        "modo incognito",
    },

    "como reducir el riesgo de estafas vinculadas a ": {
        "transferencias inmediatas",
        "correos con archivos adjuntos",
        "cuentas verificadas falsas",
        "clonacion de voz",
        "tiendas clonadas",
        "ofertas de teletrabajo",
        "fraude del ceo",
        "carteras digitales",
        "cuentas de steam",
    },
}


# =====================================================
# AB-30.2 — VALORAR TEMAS ORIGINALES
# =====================================================

def valorar_tema_alerta(tema, dominios):

    texto = re.sub(
        r"\s+",
        " ",
        normalizar(tema)
    ).strip()

    motivos = []

    if tema in TEMAS_PRIORITARIOS_ALERTA:

        from revisar_guion_alerta import relacion_tema

        meta = relacion_tema(
            tema,
            ""
        )

        n_dom = len(meta["dominios_tema"])

        n_extra = len(
            meta["conceptos_especificos_adicionales"]
        )

        puntos = (
            170
            + (8 if n_dom else -20)
            - 14 * min(5, n_extra)
            - 5 * max(0, n_dom - 1)
        )

        return puntos, [
            "tema inicial revisado",
            (
                f"dominios: {n_dom}; "
                f"vocabulario adicional: {n_extra}"
            ),
        ]

    if not 5 <= len(texto.split()) <= 17:
        return None, [
            "longitud del título poco adecuada"
        ]

    if len(texto) > 105:
        return None, [
            "título demasiado extenso"
        ]

    if re.search(
        r"\b(\w+)\s+\1\b",
        texto
    ):
        return None, [
            "repite una palabra consecutiva"
        ]

    for patron in PATRONES_AMBIGUOS_ALERTA:

        if re.search(patron, texto):
            return None, [
                "plantilla demasiado ambigua"
            ]

    combinacion_aceptada = any(
        texto.startswith(prefijo)
        and texto[len(prefijo):] in objetos

        for prefijo, objetos
        in BASES_PERMITIDAS_ALERTA.items()
    )

    if not combinacion_aceptada:
        return None, [
            "combinación no priorizada "
            "para uso automático"
        ]

    conceptos = [
        nombre

        for nombre, (
            patron_tema,
            _,
            _
        ) in dominios.items()

        if re.search(
            patron_tema,
            texto
        )
    ]

    if not conceptos:
        return None, [
            "sin concepto conocido por AB-30.1"
        ]

    puntos = (
        38
        + min(20, 12 * len(conceptos))
    )

    motivos.append(
        "conceptos: "
        + ", ".join(conceptos[:4])
    )

    for patron, bono in PLANTILLAS_ALERTA:

        if re.search(patron, texto):

            puntos += bono

            motivos.append(
                "plantilla: " + str(bono)
            )

            break

    if (
        "relacionados con" in texto
        and len(conceptos) == 1
    ):
        puntos -= 5

    return puntos, motivos


# =====================================================
# AB-30.4 — BASE DE TEMAS REVISADOS
# =====================================================

RUTA_TEMAS_REVISADOS_ALERTA = (
    RAIZ
    / "canales"
    / "alerta_binaria"
    / "temas_revisados.json"
)


# =====================================================
# AB-30.4 — PALABRAS GENÉRICAS
# =====================================================

STOP_SIMILITUD_ALERTA = set("""
a al algo alguien ante antes como con consejos consejo contra cual cuando
cuanto de del despues desde donde el ella en entre es esta estas este estos
hay hacer hacia identificar la las lo los mas mediante mejor mejorar mi
mis misiones no o para por porque proteger proteccion que quien si sin
sobre su sus te tu tus un una unas uno unos y ya
aprender comprobar reconocer detectar revisar verificar evitar
seguridad digital digitales datos riesgos riesgo importante
""".split())


# =====================================================
# AB-30.4 — FIRMA DEL TEMA
# =====================================================

def firma_tema_alerta(tema):

    texto = re.sub(
        r"[^a-z0-9]+",
        " ",
        normalizar(tema)
    )

    tokens = []

    for token in texto.split():

        if (
            len(token) < 4
            or token in STOP_SIMILITUD_ALERTA
        ):
            continue

        for comienzo, forma in (
            ("suplant", "suplantacion"),
            ("contrasen", "contrasena"),
            ("fraud", "fraude"),
            ("sospechos", "sospechoso"),
            ("desconocid", "desconocido"),
            ("verific", "verificacion"),
            ("codig", "codigo"),
        ):

            if token.startswith(comienzo):
                token = forma
                break

        else:

            if (
                len(token) >= 7
                and token.endswith("es")
            ):
                token = token[:-2]

            elif (
                len(token) >= 6
                and token.endswith("s")
            ):
                token = token[:-1]

        tokens.append(token)

    return set(tokens)


# =====================================================
# AB-30.4 — COMPARAR FIRMAS
# =====================================================

def parecidos_firmas_alerta(
    a,
    b,
    reciente=False
):

    if not a or not b:
        return False

    comun = len(a & b)

    if comun < 2:
        return False

    jaccard = comun / len(a | b)
    cobertura = comun / min(len(a), len(b))

    if reciente:

        return (
            jaccard >= 0.70
            or (
                comun >= 3
                and cobertura >= 0.85
            )
        )

    return (
        jaccard >= 0.86
        or (
            comun >= 4
            and cobertura >= 0.95
        )
    )


def demasiado_parecidos_alerta(
    uno,
    otro,
    reciente=False
):

    return parecidos_firmas_alerta(
        firma_tema_alerta(uno),
        firma_tema_alerta(otro),
        reciente
    )


# =====================================================
# AB-30.4 — VALORAR DIFICULTAD EDITORIAL
# =====================================================

def nota_revisor_alerta(tema):

    from revisar_guion_alerta import relacion_tema

    info = relacion_tema(
        tema,
        ""
    )

    dominios = info["dominios_tema"]

    extras = info[
        "conceptos_especificos_adicionales"
    ]

    nota = (
        100
        + 6 * min(2, len(dominios))
    )

    nota -= (
        7 * min(5, len(extras))
    )

    nota -= (
        7 * max(0, len(dominios) - 2)
    )

    if not dominios:
        nota -= 24

    return nota, dominios, extras


# =====================================================
# AB-30.4 — ELEGIR TEMAS VARIADOS
# =====================================================

def elegir_diverso_alerta(
    candidatos,
    historial
):

    from revisar_guion_alerta import relacion_tema

    ultimos = historial[-8:]

    categorias_recientes = [
        set(
            relacion_tema(
                tema,
                ""
            )["dominios_tema"]
        )
        for tema in ultimos
    ]

    ultima_categoria = (
        categorias_recientes[-1]
        if categorias_recientes
        else set()
    )

    sin_repetir_categoria = [
        candidato

        for candidato in candidatos

        if not (
            set(candidato[4])
            & ultima_categoria
        )
    ]

    if sin_repetir_categoria:

        candidatos = sin_repetir_categoria
        filtro_ultima = True

    else:

        filtro_ultima = False

    con_nota = []

    for candidato in candidatos:

        categorias = set(candidato[4])

        penalizacion = sum(
            2 * len(categorias & recientes)

            for recientes
            in categorias_recientes
        )

        con_nota.append(
            (
                candidato[1] - penalizacion,
                candidato
            )
        )

    mejor = max(
        puntuacion
        for puntuacion, _ in con_nota
    )

    finalistas = [
        candidato

        for puntuacion, candidato
        in con_nota

        if puntuacion >= mejor - 17
    ]

    familias = {}

    for candidato in finalistas:

        clave = (
            candidato[4][0]
            if candidato[4]
            else "otros"
        )

        familias.setdefault(
            clave,
            []
        ).append(candidato)

    familia = random.choice(
        sorted(familias)
    )

    elegido = random.choice(
        familias[familia]
    )

    return (
        elegido,
        filtro_ultima,
        len(finalistas)
    )


# =====================================================
# AB-30.4 — SELECCIÓN INTELIGENTE DE TEMAS
# =====================================================

def seleccionar_tema_alerta(
    temas,
    historial
):

    if not RUTA_TEMAS_REVISADOS_ALERTA.is_file():

        raise FileNotFoundError(
            "AB-30.4: falta "
            "canales/alerta_binaria/"
            "temas_revisados.json. "
            "Debe estar guardado en la "
            "rama del workflow."
        )

    revisados = leer_lista(
        RUTA_TEMAS_REVISADOS_ALERTA
    )

    if not revisados:
        raise ValueError(
            "AB-30.4: temas_revisados.json está vacío"
        )

    historial_norm = {
        re.sub(
            r"[^a-z0-9]+",
            " ",
            normalizar(tema)
        ).strip()
        for tema in historial
    }

    vistos = set()

    firmas_historial = [
        firma_tema_alerta(tema)
        for tema in historial
    ]

    firmas_recientes = firmas_historial[-8:]

    pool_revisados = []
    pool_originales = []

    omitidos_por_historial = 0
    omitidos_por_similitud = 0
    omitidos_por_duplicado = 0
    originales_no_priorizados = 0

    from revisar_guion_alerta import DOMINIOS

    for origen, coleccion in (
        ("revisado_ab30_3", revisados),
        ("original", temas),
    ):

        for tema in coleccion:

            identificador = re.sub(
                r"[^a-z0-9]+",
                " ",
                normalizar(tema)
            ).strip()

            if identificador in historial_norm:

                omitidos_por_historial += 1
                continue

            if identificador in vistos:

                omitidos_por_duplicado += 1
                continue

            vistos.add(identificador)

            firma_candidata = firma_tema_alerta(tema)

            if any(
                parecidos_firmas_alerta(
                    firma_candidata,
                    firma,
                    reciente=False
                )
                for firma in firmas_historial
            ) or any(
                parecidos_firmas_alerta(
                    firma_candidata,
                    firma,
                    reciente=True
                )
                for firma in firmas_recientes
            ):

                omitidos_por_similitud += 1
                continue

            # ==================================
            # TEMAS REVISADOS
            # ==================================

            if origen == "revisado_ab30_3":

                nota, dominios, extras = (
                    nota_revisor_alerta(tema)
                )

                if not dominios:

                    originales_no_priorizados += 1
                    continue

                pool_revisados.append(
                    (
                        tema,
                        nota,
                        origen,
                        (
                            f"{len(dominios)} conceptos, "
                            f"{len(extras)} términos adicionales"
                        ),
                        dominios,
                    )
                )

                continue

            # ==================================
            # TEMAS ORIGINALES
            # ==================================

            puntuacion, motivos = (
                valorar_tema_alerta(
                    tema,
                    DOMINIOS
                )
            )

            if (
                puntuacion is None
                or puntuacion < MIN_PUNTUACION_ALERTA
            ):

                originales_no_priorizados += 1
                continue

            nota, dominios, extras = (
                nota_revisor_alerta(tema)
            )

            puntuacion = round(
                puntuacion
                + (nota - 100) * 0.5,
                2
            )

            pool_originales.append(
                (
                    tema,
                    puntuacion,
                    "original_ab30_2",
                    "; ".join(motivos),
                    dominios,
                )
            )

    # ======================================
    # PRIORIZAR TEMAS REVISADOS
    # ======================================

    if pool_revisados:
        candidatos = pool_revisados
    else:
        candidatos = pool_originales

    if not candidatos:

        raise RuntimeError(
            "AB-30.4: no quedan temas aptos "
            "sin usar. Conservamos ambas listas "
            "y el historial; añade nuevos temas "
            "revisados antes de ejecutar Qwen3."
        )

    (
        elegido,
        evita_categoria,
        numero_finalistas
    ) = elegir_diverso_alerta(
        candidatos,
        historial
    )

    (
        tema,
        nota,
        origen,
        motivos,
        dominios
    ) = elegido

    # ======================================
    # REGISTRO PARA GITHUB ACTIONS
    # ======================================

    print(
        "AB-30.4 — temas originales:",
        len(temas),
        flush=True
    )

    print(
        "AB-30.4 — temas revisados:",
        len(revisados),
        flush=True
    )

    print(
        "AB-30.4 — revisados disponibles:",
        len(pool_revisados),
        flush=True
    )

    print(
        "AB-30.4 — originales aptos disponibles:",
        len(pool_originales),
        flush=True
    )

    print(
        "AB-30.4 — descartados por historial:",
        omitidos_por_historial,
        flush=True
    )

    print(
        "AB-30.4 — descartados por similitud:",
        omitidos_por_similitud,
        flush=True
    )

    print(
        "AB-30.4 — duplicados entre listas:",
        omitidos_por_duplicado,
        flush=True
    )

    print(
        "AB-30.4 — originales no priorizados:",
        originales_no_priorizados,
        flush=True
    )

    print(
        "AB-30.4 — origen seleccionado:",
        origen,
        flush=True
    )

    print(
        "AB-30.4 — categoría anterior evitada:",
        evita_categoria,
        flush=True
    )

    print(
        "AB-30.4 — finalistas de calidad:",
        numero_finalistas,
        flush=True
    )

    print(
        "AB-30.4 — puntuación heurística:",
        nota,
        flush=True
    )

    print(
        "AB-30.4 — conceptos:",
        ", ".join(dominios),
        flush=True
    )

    print(
        "AB-30.4 — criterio:",
        motivos,
        flush=True
    )

    return tema


# =====================================================
# SELECCIÓN SEGÚN EL CANAL
# =====================================================

def seleccionar_tema(
    temas,
    historial,
    canal
):

    if canal == "alerta_binaria":
        tema_manual = os.environ.get("AB_TEMA_PRUEBA", "").strip()
        if tema_manual:
            # AB-50: el selector automático ya acepta la colección
            # editorial AB-30.4; también debe aceptarla el lanzador
            # de lotes para no rechazar títulos revisados manuales.
            revisados = leer_lista(RUTA_TEMAS_REVISADOS_ALERTA)
            permitidos = set(temas) | set(revisados)
            if tema_manual not in permitidos:
                raise ValueError(
                    "AB-50: tema de prueba fuera de los dos catálogos autorizados"
                )
            print("AB-50: tema de prueba autorizado y revisado.",flush=True)
            return tema_manual

        # CE-90: la primera entrada de la cola, sin sorteo ni mezcla.
        from cola_editorial import leer_cola, elegir
        if leer_cola("alerta_binaria", "short") is not None:
            revisados = leer_lista(RUTA_TEMAS_REVISADOS_ALERTA)
            return elegir("alerta_binaria", "short",
                         list(dict.fromkeys(revisados + temas)), historial)
        return seleccionar_tema_alerta(
            temas,
            historial
        )

    # DN-45.1: elegir un tema exacto para una prueba manual, sin
    # alterar los horarios ni el selector de las generaciones normales.
    tema_prueba = os.environ.get("DN_TEMA_PRUEBA", "").strip()
    if tema_prueba:
        if tema_prueba not in temas:
            raise ValueError(
                "DN-45.1: el tema de prueba debe existir en el catálogo"
            )
        print("DN-45.1: tema manual de prueba verificado.", flush=True)
        return tema_prueba

    # Dato Nebular conserva su selector.

    from priorizar_temas_nebular import elegir_tema

    from cola_editorial import leer_cola, elegir
    if leer_cola("dato_nebular", "short") is not None:
        return elegir("dato_nebular", "short", temas, historial)
    return elegir_tema(
        temas,
        historial,
        clasificar_tema_dato_nebular
    )


# =====================================================
# AB-32.2 — COMPROBAR SI UN BORRADOR ES RECUPERABLE
# =====================================================

def borrador_reparable_alerta(
    tema,
    guion,
    cierre
):
    """
    Comprueba si un borrador solo falla por longitud.

    No acepta borradores con errores temáticos,
    ausencia de medidas o problemas de seguridad.

    No sustituye la auditoría editorial.
    """

    if not guion or not cierre:
        return None

    palabras = len(
        guion.split()
    )

    # No intentamos recuperar textos excesivamente
    # cortos o largos.

    if (
        not 50 <= palabras <= 145
        or 70 <= palabras <= 100
    ):
        return None

    # ======================================
    # AUDITORÍA PRELIMINAR
    # ======================================

    try:

        from revisar_guion_alerta import revisar

        informe = revisar(
            tema,
            guion.rstrip() + " " + cierre
        )

    except (
        ImportError,
        AttributeError,
        ValueError,
        TypeError,
        KeyError
    ):
        return None

    errores = informe.get(
        "errores",
        []
    )

    # ======================================
    # EXIGIR CORRESPONDENCIA CON EL TEMA
    # ======================================

    if not informe.get("coherente"):
        return None

    # ======================================
    # EXIGIR MEDIDAS DE PROTECCIÓN
    # ======================================

    if not informe.get(
        "acciones_detectadas",
        0
    ):
        return None

    if not errores:
        return None

    # ======================================
    # SOLO ACEPTAR ERRORES DE LONGITUD
    # ======================================

    if any(
        not (
            str(error).startswith("Narración de ")
            or str(error).startswith(
                "Longitud total incompatible"
            )
        )
        for error in errores
    ):
        return None

    return guion


# =====================================================
# AB-32.2 — GENERACIÓN CON REINTENTOS INTELIGENTES
# =====================================================

def generar_guion_valido(
    tema,
    prompt,
    canal,
    cierre=""
):

    ultimo_error = None
    correccion = ""

    # Borrador seguro que podremos reutilizar.

    borrador_referencia = None

    for intento in range(
        1,
        MAX_INTENTOS + 1
    ):

        print(
            f"Generando guion: intento "
            f"{intento}/{MAX_INTENTOS}",
            flush=True
        )

        guion = None

        try:

            temperatura = (
                0.35
                if intento % 2
                else 0.55
            )

            # ==================================
            # GENERAR BORRADOR
            # ==================================

            if canal == "alerta_binaria":

                guion = generar(
                    tema,
                    prompt,
                    temperatura,
                    correccion=correccion,
                    borrador=borrador_referencia or ""
                )

            else:

                # Mantener llamada original
                # de Dato Nebular.

                guion = generar(
                    tema,
                    prompt,
                    temperatura
                )

            # ==================================
            # VALIDACIÓN BÁSICA
            # ==================================

            validar_guion(
                guion,
                tema,
                canal
            )

            # ==================================
            # AUDITORÍA EDITORIAL
            # ==================================

            if canal == "alerta_binaria":

                if not cierre:

                    raise ValueError(
                        "Falta el cierre automático "
                        "del canal"
                    )

                from revisar_guion_alerta import revisar

                informe = revisar(
                    tema,
                    guion.rstrip() + " " + cierre
                )

                if informe.get("errores"):

                    raise ValueError(
                        "Auditoría editorial AB-32.1: "
                        + "; ".join(
                            informe["errores"]
                        )[:450]
                    )

                if informe.get("avisos"):

                    print(
                        "Avisos editoriales "
                        "(no bloqueantes):",
                        "; ".join(
                            informe["avisos"]
                        )[:450],
                        flush=True
                    )

            # ==================================
            # GUION APROBADO
            # ==================================

            print(
                "Guion validado correctamente.",
                flush=True
            )

            print(
                "Palabras del guion:",
                len(guion.split()),
                flush=True
            )

            return guion

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            ultimo_error = error

            print(
                "Guion rechazado:",
                error,
                flush=True
            )

            if guion is not None:

                print(
                    "Palabras generadas:",
                    len(guion.split()),
                    flush=True
                )

                print(
                    "INICIO DEL TEXTO RECHAZADO:\n",
                    guion[:1500],
                    flush=True
                )

                print(
                    "\nFIN DEL TEXTO RECHAZADO:\n",
                    guion[-500:],
                    flush=True
                )

            # ==================================
            # PREPARAR SIGUIENTE INTENTO
            # ==================================

            if (
                canal == "alerta_binaria"
                and intento < MAX_INTENTOS
            ):

                correccion = (
                    correccion_siguiente_alerta(
                        tema,
                        guion,
                        error
                    )
                )

                # ==================================
                # COMPROBAR BORRADOR
                # ==================================

                candidato = (
                    borrador_reparable_alerta(
                        tema,
                        guion,
                        cierre
                    )
                )

                # ==================================
                # CONSERVAR EL MEJOR BORRADOR
                # ==================================

                if candidato and (
                    not borrador_referencia

                    or abs(
                        len(candidato.split()) - 87
                    ) < abs(
                        len(borrador_referencia.split()) - 87
                    )
                ):

                    borrador_referencia = candidato

                    print(
                        "AB-32.2 — borrador recuperable:",
                        len(candidato.split()),
                        "palabras",
                        flush=True
                    )

                # ==================================
                # INFORMAR DEL SIGUIENTE INTENTO
                # ==================================

                if borrador_referencia:

                    print(
                        "AB-32.2 — próximo intento: "
                        "reescritura del borrador, "
                        "sin recortes automáticos.",
                        flush=True
                    )

                else:

                    print(
                        "AB-32.2 — próximo intento: "
                        "guion nuevo (el borrador anterior "
                        "no era recuperable).",
                        flush=True
                    )

                print(
                    "AB-32.2 — ajuste:",
                    correccion,
                    flush=True
                )

    # ======================================
    # CUATRO INTENTOS FALLIDOS
    # ======================================

    raise RuntimeError(
        f"No se consiguió generar un guion válido "
        f"tras {MAX_INTENTOS} intentos. "
        f"Último error: {ultimo_error}"
    )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=sorted(FRASES),
        default=None
    )

    args = parser.parse_args()

    canal_entorno = os.environ.get(
        "CANAL",
        ""
    ).strip()

    # ======================================
    # COMPROBAR CANAL
    # ======================================

    if (
        args.canal
        and canal_entorno
        and args.canal != canal_entorno
    ):

        raise RuntimeError(
            "El canal solicitado no coincide "
            "con el workflow"
        )

    canal = (
        args.canal
        or canal_entorno
        or "dato_nebular"
    )

    if canal not in FRASES:

        raise RuntimeError(
            "Canal no reconocido: "
            + canal
        )

    # ======================================
    # CARGAR CONFIGURACIÓN
    # ======================================

    (
        ruta_temas,
        ruta_historial,
        ruta_prompt
    ) = configuracion(canal)

    temas = leer_lista(
        ruta_temas
    )

    historial = leer_lista(
        ruta_historial
    )

    # ======================================
    # SELECCIONAR TEMA
    # ======================================

    tema = seleccionar_tema(
        temas,
        historial,
        canal
    )

    print(
        "Canal:",
        canal,
        flush=True
    )

    print(
        "Tema seleccionado:",
        tema,
        flush=True
    )

    # ======================================
    # PREPARAR CARPETA
    # ======================================

    SALIDA.mkdir(
        parents=True,
        exist_ok=True
    )

    for nombre in (
        "guion.txt",
        "tema_actual.txt"
    ):

        ruta = SALIDA / nombre

        if ruta.exists():
            ruta.unlink()

    # ======================================
    # ELEGIR CIERRE
    # ======================================

    cierre = (
        random.choice(FRASES[canal])
        if canal == "alerta_binaria"
        else ""
    )

    # ======================================
    # GENERAR Y VALIDAR
    # ======================================

    guion = generar_guion_valido(
        tema,
        ruta_prompt,
        canal,
        cierre
    )

    guion_final = (
        guion.rstrip() + " " + cierre
        if cierre
        else guion.rstrip()
    )

    # ======================================
    # GUARDAR GUION
    # ======================================

    (SALIDA / "guion.txt").write_text(
        guion_final,
        encoding="utf-8"
    )

    (SALIDA / "tema_actual.txt").write_text(
        tema,
        encoding="utf-8"
    )

    # ======================================
    # RESULTADO
    # ======================================

    print(
        "Guion final generado correctamente.",
        flush=True
    )

    print(
        "Palabras totales:",
        len(guion_final.split()),
        flush=True
    )

    print(
        "GUION FINAL:\n",
        guion_final,
        flush=True
    )


if __name__ == "__main__":
    main()
