"""AB-30.2 — Selección editorial de temas y reintentos de Qwen3.

Alerta Binaria:
- Prioriza temas comprensibles.
- Evita combinaciones automáticas poco naturales.
- Conserva los controles editoriales AB-30.1.
- Mantiene los reintentos guiados AB-29.1.

Dato Nebular mantiene su selector y configuración anteriores.
"""

import argparse
import json
import os
import random
import re
import subprocess
import unicodedata
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "guiones"

LLAMA = RAIZ / "llama.cpp/build/bin/llama-cli"
MODELO = RAIZ / "modelo.gguf"

MAX_INTENTOS = 4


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

        texto = texto[
            marcador.end():
        ]

    elif any(
        x in texto
        for x in (
            "Loading model...",
            "available commands:",
            "TEMA:",
            "/no_think Escribe"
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

    if re.search(
        r"</?think>",
        texto,
        re.I
    ):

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

    texto = " ".join(
        texto.split()
    ).strip()

    if not texto:

        raise ValueError(
            "No se ha extraído ninguna narración"
        )

    return texto


# =====================================================
# LEER LISTAS
# =====================================================

def leer_lista(ruta):

    datos = json.loads(
        ruta.read_text(
            encoding="utf-8"
        )
    )

    if not isinstance(datos, list):

        raise ValueError(
            f"{ruta} debe contener una lista JSON"
        )

    if not all(
        isinstance(x, str)
        and x.strip()
        for x in datos
    ):

        raise ValueError(
            f"{ruta} contiene temas no válidos"
        )

    return datos


# =====================================================
# CONFIGURACIÓN
# =====================================================

def configuracion(canal):

    carpeta = (
        RAIZ / "canales" / canal
    )

    datos = json.loads(
        (
            carpeta / "config.json"
        ).read_text(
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
# PREPARAR PROMPT
# =====================================================

def crear_prompt(
    tema,
    ruta_prompt,
    correccion=""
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

    if ruta_prompt.parent.name == "dato_nebular":

        prefijo = ""
        suplemento = ""

    else:

        prefijo = "/no_think\n"

        suplemento = (
            "\n\nREFUERZO EDITORIAL PARA ALERTA BINARIA:\n"
            "Escribe ENTRE 80 Y 95 PALABRAS de narración, "
            "sin despedida. "
            "Redacta 7 u 8 frases de unas 10 a 14 palabras "
            "cada una. "
            "Comprueba que hayas alcanzado la longitud "
            "antes de responder. "
            "Cada frase aportará información nueva, "
            "no relleno.\n"
            "Explica explícitamente el mecanismo de riesgo "
            "del TEMA, no solo recomendaciones genéricas. "
            "Describe un ejemplo concreto y dos acciones "
            "específicas de protección. No inventes datos.\n"
        )

        tema_n = normalizar(
            tema
        )

        if (
            "suplantacion" in tema_n
            and (
                "tienda" in tema_n
                or "comercio" in tema_n
            )
        ):

            suplemento += (
                "ACLARACIÓN: una tienda o web puede intentar "
                "hacerse pasar por otra tienda o marca. "
                "Menciona expresamente la SUPLANTACIÓN, "
                "explica el engaño potencial y cómo verificar "
                "el comercio mediante su web oficial, "
                "abierta por cuenta propia. "
                "No afirmes que todas las tiendas "
                "alternativas son falsas.\n"
            )

        if correccion:

            suplemento += (
                "\nCORRIGE EL ERROR DETECTADO "
                "EN UN INTENTO ANTERIOR:\n"
                + correccion[:550]
                + "\nEscribe otro guion completo, "
                "NO expliques las correcciones.\n"
            )

    return (
        prefijo
        + instrucciones
        + suplemento
        + "\n\nIMPORTANTE: Empieza directamente "
        "con la primera frase que escuchará "
        "el espectador. No copies instrucciones "
        "del prompt."
    )


# =====================================================
# GENERACIÓN LOCAL
# =====================================================

def generar(
    tema,
    ruta_prompt,
    temperatura,
    correccion=""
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
            correccion
        ),

        "-n",
        (
            "420"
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

    return limpiar_guion(
        resultado.stdout
    )


# =====================================================
# VALIDAR GUION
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

    n = len(
        guion.split()
    )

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

    texto = normalizar(
        guion
    )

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

    if any(
        x in guion
        for x in "{}<>"
    ):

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

    if len(
        re.findall(
            r"[.!?]",
            guion
        )
    ) < 3:

        raise ValueError(
            "El guion no tiene suficientes frases"
        )

    frases = [
        normalizar(
            s.strip()
        )

        for s in re.split(
            r"(?<=[.!?])\s+",
            guion
        )

        if len(s.split()) >= 5
    ]

    if len(frases) != len(
        set(frases)
    ):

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
        "planeta",
        "estrella",
        "galaxia",
        "nebulosa",
        "agujero negro",
        "satelite",
        "asteroide",
        "meteorito",
        "cometa",
        "supernova",
        "orbita",
        "gravedad",
        "gravitac",
        "relatividad",
        "cuantic",
        "radiacion",
        "foton",
        "electron",
        "proton",
        "neutron",
        "fisica",
        "onda",
        "magnet",
        "aceleracion",
        "fusion nuclear",
        "fision nuclear",
        "hidrogeno",
        "jupiter",
        "saturno",
        "neptuno",
        "pluton",
        "venus",
        "urano",
        "el sol",
        "solar",
        "la luna",
        "lunas",
        "hubble",
        "webb",
        "telescopio",
        "astronomic",
        "exoplaneta",
        "espacial",
        "cosmos",
        "universo",
        "energia oscura",
        "materia oscura",
        "marte",
        "disco de acrecion",
    )

    naturaleza = (
        "oceano",
        "abisal",
        "profundidad",
        "antart",
        "desierto",
        "volcan",
        "tornado",
        "huracan",
        "tormenta",
        "rayos",
        "tsunami",
        "terremoto",
        "geiser",
        "cueva",
        "duna",
        "aurora polar",
        "animal",
        "especie",
        "depredador",
        "tiburon",
        "orca",
        "pulpo",
        "sepia",
        "camaleon",
        "serpiente",
        "tardigrado",
        "medusa",
        "cachalote",
        "pinguino",
        "cocodrilo",
        "canguro",
        "flamenco",
        "gecko",
        "ajolote",
        "lobo",
        "luciernaga",
        "albatros",
        "cactus",
        "arrecife",
        "coral",
        "tropical",
        "migracion",
        "oso polar",
        "elefante",
        "pez",
        "peces",
        "murcielago",
        "escarabajo",
        "hormiga",
        "rana",
        "plancton",
        "fosa marina",
        "fosas marinas",
    )

    cuerpo = (
        "cerebro",
        "memoria",
        "sueno",
        "dormir",
        "neurona",
        "corazon",
        "pulmon",
        "sangre",
        "globulo",
        "musculo",
        "hueso",
        "insulina",
        "higado",
        "rinon",
        "el ojo",
        "los ojos",
        "oido",
        "piel",
        "estomago",
        "hormona",
        "sistema inmun",
        "anticuerpo",
        "gusto",
        "olfato",
        "diente",
        "fatiga",
        "respiracion",
        "parpadeo",
        "reflejo",
        "temperatura corporal",
        "tos",
        "hipo",
        "estornudo",
        "bostezo",
        "dolor",
        "adrenalina",
        "lagrima",
        "cicatrizacion",
        "microbiota",
        "cartilago",
        "tendon",
        "fiebre",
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
# AB-30.2 — TEMAS INICIALES REVISADOS
# =====================================================

# Lista independiente de la posición de cada tema.
# No modifica temas.json.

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
# AB-30.2 — FORMULACIONES AMBIGUAS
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


# =====================================================
# AB-30.2 — VALORACIÓN DE PLANTILLAS
# =====================================================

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

# Evitamos unir cualquier plantilla con cualquier
# concepto. Por ejemplo, no seleccionaremos
# automáticamente «usar troyanos bancarios».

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
# AB-30.2 — PUNTUAR UN TEMA
# =====================================================

def valorar_tema_alerta(tema, dominios):

    texto = re.sub(
        r"\s+",
        " ",
        normalizar(tema)
    ).strip()

    motivos = []

    # ======================================
    # TEMAS INICIALES
    # ======================================

    if tema in TEMAS_PRIORITARIOS_ALERTA:

        from revisar_guion_alerta import relacion_tema

        meta = relacion_tema(
            tema,
            ""
        )

        n_dom = len(
            meta["dominios_tema"]
        )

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
            )
        ]

    # ======================================
    # COMPROBAR LONGITUD
    # ======================================

    if not 5 <= len(
        texto.split()
    ) <= 17:

        return None, [
            "longitud del título poco adecuada"
        ]

    if len(texto) > 105:

        return None, [
            "título demasiado extenso"
        ]

    # ======================================
    # DETECTAR REPETICIONES
    # ======================================

    if re.search(
        r"\b(\w+)\s+\1\b",
        texto
    ):

        return None, [
            "repite una palabra consecutiva"
        ]

    # ======================================
    # DETECTAR PLANTILLAS AMBIGUAS
    # ======================================

    for patron in PATRONES_AMBIGUOS_ALERTA:

        if re.search(
            patron,
            texto
        ):

            return None, [
                "plantilla demasiado ambigua"
            ]

    # ======================================
    # COMPROBAR COMBINACIÓN
    # ======================================

    combinacion_aceptada = any(

        texto.startswith(prefijo)
        and texto[
            len(prefijo):
        ] in objetos

        for prefijo, objetos
        in BASES_PERMITIDAS_ALERTA.items()
    )

    if not combinacion_aceptada:

        return None, [
            "combinación no priorizada "
            "para uso automático"
        ]

    # ======================================
    # COMPROBAR CONCEPTOS DE AB-30.1
    # ======================================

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

    # ======================================
    # CALCULAR PUNTUACIÓN
    # ======================================

    puntos = (
        38
        + min(
            20,
            12 * len(conceptos)
        )
    )

    motivos.append(
        "conceptos: "
        + ", ".join(
            conceptos[:4]
        )
    )

    for patron, bono in PLANTILLAS_ALERTA:

        if re.search(
            patron,
            texto
        ):

            puntos += bono

            motivos.append(
                "plantilla: "
                + str(bono)
            )

            break

    if (
        "relacionados con" in texto
        and len(conceptos) == 1
    ):

        puntos -= 5

    return puntos, motivos


# =====================================================
# AB-30.2 — SELECCIONAR TEMA
# =====================================================

def seleccionar_tema_alerta(temas, historial):

    from revisar_guion_alerta import DOMINIOS

    utilizados = set(
        historial
    )

    disponibles = [
        tema

        for tema in temas

        if tema not in utilizados
    ]

    if not disponibles:

        raise RuntimeError(
            "No quedan temas disponibles "
            "en Alerta Binaria"
        )

    puntuados = []
    descartados = 0

    # ======================================
    # ANALIZAR TEMAS DISPONIBLES
    # ======================================

    for tema in disponibles:

        puntuacion, motivos = valorar_tema_alerta(
            tema,
            DOMINIOS
        )

        if (
            puntuacion is None
            or puntuacion < MIN_PUNTUACION_ALERTA
        ):

            descartados += 1
            continue

        puntuados.append(
            (
                tema,
                puntuacion,
                motivos
            )
        )

    # ======================================
    # EVITAR GENERAR TEMAS NO APTOS
    # ======================================

    if not puntuados:

        raise RuntimeError(
            "AB-30.2: no quedan temas aptos "
            "para selección automática. "
            "Los temas siguen en temas.json: "
            "revisa y mejora algunos antes "
            "de lanzar otro workflow. "
            "No se ha ejecutado Qwen3."
        )

    # ======================================
    # PRIORIZAR LOS TEMAS INICIALES
    # ======================================

    revisados = [
        ficha

        for ficha in puntuados

        if ficha[0] in TEMAS_PRIORITARIOS_ALERTA
    ]

    if revisados:

        nota_maxima = max(
            ficha[1]
            for ficha in revisados
        )

        prioridad = [
            ficha

            for ficha in revisados

            if ficha[1] >= nota_maxima - 9
        ]

        seleccion = random.choice(
            prioridad
        )

        grupo = (
            "original_revisado_priorizado"
        )

    else:

        # Cuando se agotan los temas iniciales,
        # se priorizan las combinaciones más claras.

        puntuacion_maxima = max(
            puntos
            for _, puntos, _ in puntuados
        )

        mejores = [
            ficha

            for ficha in puntuados

            if ficha[1] >= puntuacion_maxima - 5
        ]

        seleccion = random.choice(
            mejores
        )

        grupo = (
            "plantilla_priorizada"
        )

    tema, puntos, motivos = seleccion

    # ======================================
    # DIAGNÓSTICO PARA GITHUB ACTIONS
    # ======================================

    print(
        "AB-30.2 — temas en JSON:",
        len(temas),
        flush=True
    )

    print(
        "AB-30.2 — disponibles sin usar:",
        len(disponibles),
        flush=True
    )

    print(
        "AB-30.2 — aptos automáticamente:",
        len(puntuados),
        flush=True
    )

    print(
        "AB-30.2 — pendientes de revisión:",
        descartados,
        flush=True
    )

    print(
        "AB-30.2 — grupo:",
        grupo,
        flush=True
    )

    print(
        "AB-30.2 — puntuación heurística:",
        puntos,
        flush=True
    )

    print(
        "AB-30.2 — motivo:",
        "; ".join(motivos),
        flush=True
    )

    return tema


# =====================================================
# SELECCIONAR TEMA SEGÚN CANAL
# =====================================================

def seleccionar_tema(temas, historial, canal):

    if canal == "alerta_binaria":

        return seleccionar_tema_alerta(
            temas,
            historial
        )

    # Dato Nebular conserva su selector.

    from priorizar_temas_nebular import elegir_tema

    return elegir_tema(
        temas,
        historial,
        clasificar_tema_dato_nebular
    )


# =====================================================
# GENERAR GUION CON REINTENTOS
# =====================================================

def generar_guion_valido(
    tema,
    prompt,
    canal,
    cierre=""
):

    ultimo_error = None
    correccion = ""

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

            guion = generar(
                tema,
                prompt,
                temperatura,
                (
                    correccion
                    if canal == "alerta_binaria"
                    else ""
                )
            )

            # Comprobar longitud y estructura.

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
                    guion.rstrip()
                    + " "
                    + cierre
                )

                if informe.get("errores"):

                    raise ValueError(
                        "Auditoría editorial AB-30.1: "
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

            # Explicar a Qwen3 el error anterior.

            if canal == "alerta_binaria":

                correccion = (
                    "El borrador anterior fue rechazado: "
                    f"{str(error)[:300]}. "
                    "Ahora escribe de 80 a 95 palabras "
                    "en 7 u 8 frases, explica el mecanismo "
                    "del tema de forma explícita y ofrece "
                    "dos medidas de protección concretas. "
                    "No repitas el borrador ni añadas relleno."
                )

    raise RuntimeError(
        "No se consiguió generar un guion válido "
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

    ruta_temas, ruta_historial, ruta_prompt = (
        configuracion(canal)
    )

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
        random.choice(
            FRASES[canal]
        )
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
        guion.rstrip()
        + " "
        + cierre
        if cierre
        else guion.rstrip()
    )

    # ======================================
    # GUARDAR RESULTADOS
    # ======================================

    (SALIDA / "guion.txt").write_text(
        guion_final,
        encoding="utf-8"
    )

    (SALIDA / "tema_actual.txt").write_text(
        tema,
        encoding="utf-8"
    )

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
