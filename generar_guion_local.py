"""AB-30.4 — Selección de temas revisados y reintentos guiados.

Alerta Binaria:
- Prioriza temas_revisados.json.
- Conserva los temas originales.
- Evita repetir temas del historial.
- Reduce la repetición de asuntos muy parecidos.
- Mantiene la auditoría AB-30.1.

Dato Nebular conserva su funcionamiento anterior.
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


# ==========================================
# NORMALIZACIÓN
# ==========================================

def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


# ==========================================
# LIMPIAR RESPUESTA DE QWEN3
# ==========================================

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


# ==========================================
# LEER LISTAS
# ==========================================

def leer_lista(ruta):
    datos = json.loads(
        ruta.read_text(
            encoding="utf-8"
        )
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


# ==========================================
# CONFIGURACIÓN
# ==========================================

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


# ==========================================
# PREPARAR PROMPT
# ==========================================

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

        tema_n = normalizar(tema)

        if "suplantacion" in tema_n and (
            "tienda" in tema_n
            or "comercio" in tema_n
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


# ==========================================
# GENERACIÓN LOCAL
# ==========================================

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


# ==========================================
# VALIDAR GUION
# ==========================================

def validar_guion(guion, tema, canal):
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
        normalizar(nom) in texto
        for nom in (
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

    return True


# ==========================================
# DATO NEBULAR: CLASIFICADOR ORIGINAL
# ==========================================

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


# ==========================================
# AB-30.2 — TEMAS ORIGINALES PRIORITARIOS
# ==========================================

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


# ==========================================
# AB-30.2 — PLANTILLAS NO PRIORITARIAS
# ==========================================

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


# ==========================================
# VALORAR TEMA ORIGINAL
# ==========================================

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


# ==========================================
# AB-30.4 — RUTA DE NUEVOS TEMAS
# ==========================================

RUTA_TEMAS_REVISADOS_ALERTA = (
    RAIZ
    / "canales"
    / "alerta_binaria"
    / "temas_revisados.json"
)


# ==========================================
# AB-30.4 — PALABRAS GENÉRICAS
# ==========================================

STOP_SIMILITUD_ALERTA = set("""
a al algo alguien ante antes como con consejos consejo contra cual cuando
cuanto de del despues desde donde el ella en entre es esta estas este estos
hay hacer hacia identificar la las lo los mas mediante mejor mejorar mi
mis misiones no o para por porque proteger proteccion que quien si sin
sobre su sus te tu tus un una unas uno unos y ya
aprender comprobar reconocer detectar revisar verificar evitar
seguridad digital digitales datos riesgos riesgo importante
""".split())


# ==========================================
# AB-30.4 — FIRMA TEMÁTICA
# ==========================================

def firma_tema_alerta(tema):
    """
    Extrae palabras significativas para
    detectar títulos prácticamente repetidos.
    """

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


# ==========================================
# AB-30.4 — COMPARAR TEMAS
# ==========================================

def parecidos_firmas_alerta(
    a,
    b,
    reciente=False
):
    """
    Compara firmas precalculadas para
    evitar costes elevados con historiales
    grandes.
    """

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


# ==========================================
# AB-30.4 — COMPLEJIDAD EDITORIAL
# ==========================================

def nota_revisor_alerta(tema):
    """
    Estima la dificultad de validar
    un tema mediante AB-30.1.

    Es una puntuación heurística,
    no una validación semántica.
    """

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


# ==========================================
# AB-30.4 — VARIEDAD DE TEMAS
# ==========================================

def elegir_diverso_alerta(
    candidatos,
    historial
):
    """
    Evita repetir categorías consecutivas
    cuando existen alternativas.

    Entre los temas mejor puntuados,
    distribuye aleatoriamente la selección.
    """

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
        categorias = set(
            candidato[4]
        )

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


# ==========================================
# AB-30.4 — SELECCIÓN INTELIGENTE
# ==========================================

def seleccionar_tema_alerta(
    temas,
    historial
):
    """
    Combina las dos bases.

    Prioridad:
    1. Temas nuevos revisados.
    2. Temas originales aptos.

    No modifica temas.json, el nuevo
    JSON ni el historial.
    """

    # ======================================
    # COMPROBAR NUEVA BASE
    # ======================================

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
            "AB-30.4: temas_revisados.json "
            "está vacío"
        )

    # ======================================
    # PREPARAR HISTORIAL
    # ======================================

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

    firmas_recientes = (
        firmas_historial[-8:]
    )

    pool_revisados = []
    pool_originales = []

    omitidos_por_historial = 0
    omitidos_por_similitud = 0
    omitidos_por_duplicado = 0
    originales_no_priorizados = 0

    from revisar_guion_alerta import DOMINIOS

    # ======================================
    # RECORRER AMBAS BASES
    # ======================================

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

            # ==================================
            # EVITAR TEMAS UTILIZADOS
            # ==================================

            if identificador in historial_norm:
                omitidos_por_historial += 1
                continue

            # ==================================
            # EVITAR DUPLICADOS ENTRE LISTAS
            # ==================================

            if identificador in vistos:
                omitidos_por_duplicado += 1
                continue

            vistos.add(
                identificador
            )

            # ==================================
            # EVITAR TEMAS CASI IDÉNTICOS
            # ==================================

            firma_candidata = firma_tema_alerta(
                tema
            )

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
            # NUEVOS TEMAS REVISADOS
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
    # ELEGIR ORIGEN
    # ======================================

    if pool_revisados:
        candidatos = pool_revisados

    else:
        candidatos = pool_originales

    # ======================================
    # CONTROLAR AGOTAMIENTO
    # ======================================

    if not candidatos:
        raise RuntimeError(
            "AB-30.4: no quedan temas aptos "
            "sin usar. Conservamos ambas listas "
            "y el historial; añade nuevos temas "
            "revisados antes de ejecutar Qwen3."
        )

    # ======================================
    # SELECCIÓN CON VARIEDAD
    # ======================================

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
    # MOSTRAR INFORME EN GITHUB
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


# ==========================================
# SELECCIONAR TEMA SEGÚN EL CANAL
# ==========================================

def seleccionar_tema(
    temas,
    historial,
    canal
):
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


# ==========================================
# GENERAR GUION CON REINTENTOS
# ==========================================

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

            validar_guion(
                guion,
                tema,
                canal
            )

            # ==================================
            # AUDITORÍA DE ALERTA BINARIA
            # ==================================

            if canal == "alerta_binaria":

                if not cierre:
                    raise ValueError(
                        "Falta el cierre "
                        "automático del canal"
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


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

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
            "Canal no reconocido: " + canal
        )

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
    # ELEGIR CIERRE DEL CANAL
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
        guion.rstrip() + " " + cierre
        if cierre
        else guion.rstrip()
    )

    # ======================================
    # GUARDAR RESULTADOS
    # ======================================

    (
        SALIDA / "guion.txt"
    ).write_text(
        guion_final,
        encoding="utf-8"
    )

    (
        SALIDA / "tema_actual.txt"
    ).write_text(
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
