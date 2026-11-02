import argparse
import os
import re
import unicodedata
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
CARPETA = RAIZ / "guiones"

GUION = CARPETA / "guion.txt"
TEMA = CARPETA / "tema_actual.txt"
TITULO = CARPETA / "titulo.txt"
SALIDA = CARPETA / "descripcion.txt"


# =====================================================
# CONFIGURACIONES
# =====================================================

CONFIGURACIONES = {
    "dato_nebular": {
        "nombre": "Dato Nebular",
        "introduccion": (
            "¿Te apasiona descubrir curiosidades científicas?\n"
            "Suscríbete a Dato Nebular para descubrir algo nuevo."
        ),
        "hashtags": [
            "#Shorts", "#Ciencia", "#Curiosidades"
        ],
        "categorias": {
            "#Astronomia": [
                "planeta", "estrella", "galaxia",
                "universo", "nebulosa",
            ],
            "#Biologia": [
                "animal", "celula", "adn",
                "genetica", "bacteria",
            ],
            "#Fisica": [
                "gravedad", "energia", "atomo",
                "magnetismo", "radiacion",
            ],
            "#Tecnologia": [
                "robot", "inteligencia artificial",
                "microchip",
            ],
            "#Naturaleza": [
                "volcan", "oceano", "terremoto",
            ],
            "#CuerpoHumano": [
                "cerebro", "corazon", "pulmon",
                "sangre", "musculo",
            ],
        },
    },

    "alerta_binaria": {
        "nombre": "Alerta Binaria",
        "introduccion": (
            "Protege tu privacidad y aprende a reconocer "
            "las amenazas digitales.\n"
            "Suscríbete a Alerta Binaria para descubrir "
            "nuevos consejos de ciberseguridad."
        ),
        "hashtags": [
            "#Shorts",
            "#Ciberseguridad",
            "#SeguridadDigital",
        ],
        "categorias": {
            "#EstafasOnline": [
                "estafa", "fraude", "phishing",
                "smishing", "engaño",
            ],
            "#Privacidad": [
                "privacidad", "datos personales",
                "rastreo", "permisos",
            ],
            "#ProteccionDigital": [
                "contraseña", "autenticacion",
                "verificacion", "seguridad",
            ],
            "#InteligenciaArtificial": [
                "inteligencia artificial",
                "deepfake", "chatbot",
            ],
            "#Malware": [
                "malware", "ransomware",
                "virus", "troyano",
            ],
            "#WhatsApp": [
                "whatsapp",
            ],
        },
    },
}


# =====================================================
# PATRONES INTERNOS
# =====================================================

PATRONES_INTERNOS = [
    r"eres un experto",
    r"tu tarea es",
    r"tema obligatorio",
    r"reglas obligatorias",
    r"devuelve solamente",
    r"devuelve unicamente",
    r"no incluyas",
    r"no inventes",
    r"guion original en espanol",
    r"youtube short sobre",
    r"como modelo de lenguaje",
    r"llama\.cpp",
    r"prompt eval",
]


# =====================================================
# NORMALIZAR
# =====================================================

def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        texto.casefold()
    )

    return "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


# =====================================================
# LEER ARCHIVOS
# =====================================================

def leer(ruta):
    if not ruta.is_file():
        raise FileNotFoundError(
            f"No existe el archivo: {ruta}"
        )

    contenido = ruta.read_text(
        encoding="utf-8"
    ).strip()

    if not contenido:
        raise ValueError(
            f"El archivo está vacío: {ruta}"
        )

    return contenido


# =====================================================
# COMPROBAR GUION
# =====================================================

def comprobar_guion(guion):
    texto = normalizar(guion)

    for patron in PATRONES_INTERNOS:
        if re.search(patron, texto):
            raise ValueError(
                "El guion contiene instrucciones internas: "
                + patron
            )

    if re.search(
        r"<think>|<\|",
        guion,
        re.I
    ):
        raise ValueError(
            "El guion contiene etiquetas del modelo"
        )

    if len(guion.split()) < 30:
        raise ValueError(
            "El guion es demasiado corto"
        )


# =====================================================
# DIVIDIR FRASES
# =====================================================

def dividir_frases(guion):
    texto = " ".join(
        guion.split()
    )

    return [
        frase.strip()
        for frase in re.split(
            r"(?<=[.!?])\s+",
            texto
        )
        if frase.strip()
    ]


# =====================================================
# DATO NEBULAR — VALIDAR FRASES
# =====================================================

def es_frase_valida(frase, config):
    palabras = frase.split()

    if not 6 <= len(palabras) <= 38:
        return False

    texto = normalizar(frase)

    if any(
        re.search(patron, texto)
        for patron in PATRONES_INTERNOS
    ):
        return False

    exclusiones = [
        "suscribete",
        "sigue a dato nebular",
        "sigue a alerta binaria",
        "descubre mas consejos",
        "no te pierdas",
    ]

    if any(
        expresion in texto
        for expresion in exclusiones
    ):
        return False

    if normalizar(config["nombre"]) in texto:
        return False

    if "<" in frase or ">" in frase:
        return False

    return True


# =====================================================
# DATO NEBULAR — RESUMEN ORIGINAL
# =====================================================

def crear_resumen(tema, guion, config):
    frases = [
        frase
        for frase in dividir_frases(guion)
        if es_frase_valida(frase, config)
    ]

    if not frases:
        raise ValueError(
            "No hay frases válidas para el resumen"
        )

    resumen = frases[0]

    if len(frases) > 1:
        segunda = frases[1]

        if len(
            (resumen + " " + segunda).split()
        ) <= 48:
            resumen += " " + segunda

    return resumen


# =====================================================
# DATO NEBULAR — HASHTAGS ORIGINALES
# =====================================================

def generar_hashtags(tema, titulo, guion, config):
    contenido = normalizar(
        tema + " " + titulo + " " + guion
    )

    etiquetas = list(
        config["hashtags"]
    )

    for etiqueta, palabras in (
        config["categorias"].items()
    ):
        if any(
            normalizar(palabra) in contenido
            for palabra in palabras
        ):
            etiquetas.append(etiqueta)

    etiquetas = list(
        dict.fromkeys(etiquetas)
    )[:6]

    return " ".join(etiquetas)


# =====================================================
# AB-28 — DESCRIPCIONES DE ALERTA BINARIA
# =====================================================

# Estas funciones son exclusivas de Alerta Binaria.
# Dato Nebular mantiene su sistema original.


# =====================================================
# CIERRES PROMOCIONALES
# =====================================================

CIERRES_ALERTA = (
    "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital.",
    "Sigue a Alerta Binaria para proteger mejor tu privacidad.",
    "Descubre más consejos de ciberseguridad en Alerta Binaria.",
)


# =====================================================
# PALABRAS GENÉRICAS
# =====================================================

PALABRAS_COMUNES_AB = {
    "como", "para", "porque", "cuando",
    "sobre", "antes", "despues",
    "consejos", "consejo",
    "principiantes", "principiante",
    "identificar", "detectar", "reconocer",
    "proteger", "seguridad", "digital",
    "digitales", "evitar",
    "puedes", "debes", "deben",
    "usar", "utilizar", "riesgos",
    "riesgo", "tiene", "tienen",
    "hacen", "hacer", "saber",
    "puede", "son", "del",
    "las", "los", "una", "uno",
    "unos", "unas", "con",
    "sin", "que", "por",
    "este", "esta", "estos",
    "estas", "tus", "sus",
    "internet", "están",
    "pasos", "practicas",
    "cosas", "mejor",
}


# =====================================================
# MEDIDAS DE PROTECCIÓN
# =====================================================

PATRONES_ACCION_AB = (
    r"\b(?:comprueba|verifica|revisa|"
    r"contrasta|confirma)\b",

    r"\b(?:bloquea|denuncia|reporta|"
    r"silencia)\b",

    r"\b(?:no|nunca)\s+"
    r"(?:(?:se|te|lo|la|los|las)\s+){0,2}"
    r"(?:compartas|facilites|entregues|"
    r"envies|pulses|abras|introduzcas|"
    r"respondas|descargues|instales|"
    r"reenvies)\b",

    r"\b(?:activa|actualiza|cambia|"
    r"configura|desactiva)\b",

    r"\b(?:contacta|consulta|llama|"
    r"accede|entra)\b",

    r"\b(?:abre|usa|utiliza)\s+.{0,48}"
    r"\b(?:web\s+oficial|"
    r"aplicacion\s+oficial|"
    r"canal\s+oficial|gestor|"
    r"dos\s+factores)\b",
)


# =====================================================
# CONCEPTOS DE RIESGO
# =====================================================

PATRON_RIESGO_AB = (
    r"\b(?:desconocid\w*|suplant\w*|"
    r"estaf\w*|fraud\w*|phishing|"
    r"smishing|vishing|sospechos\w*|"
    r"enlace\w*|remitente|identidad|"
    r"fals\w*|mensaje\w*|correo\w*|"
    r"codigo\w*|perfil\w*|"
    r"contrasen\w*|app|aplicacion)\b"
)


# =====================================================
# FRASES A EVITAR EN EL RESUMEN
# =====================================================

EXCLUSIONES_RESUMEN_AB = (
    r"\b(?:chat|mensaje|correo)\b.{0,65}"
    r"\b(?:esta|es)\s+en\s+espanol\b",

    r"\bjuego\s+de\s+palabras\b",

    r"\b(?:idioma|logo|candado|https)\b"
    r".{0,48}\b(?:garantiza|demuestra)\b",

    r"\b(?:no\s+hagas\s+nada|"
    r"si\s+no\s+sabes\s+que\s+hacer)\b",
)


# =====================================================
# HASHTAGS TEMÁTICOS
# =====================================================

ETIQUETAS_AB = (
    (
        "#ChatsSeguros",
        (
            "chat", "chats",
            "desconocidos", "mensajeria"
        )
    ),

    (
        "#Smishing",
        (
            "sms", "smishing",
            "mensaje de texto"
        )
    ),

    (
        "#Phishing",
        (
            "phishing", "correo falso",
            "correo fraudulento"
        )
    ),

    (
        "#CodigosDeVerificacion",
        (
            "codigo de verificacion",
            "codigo de confirmacion",
            "doble factor", "2fa", "otp"
        )
    ),

    (
        "#QR",
        (
            "codigo qr", "quishing"
        )
    ),

    (
        "#Contrasenas",
        (
            "contrasena",
            "password",
            "gestor de claves"
        )
    ),

    (
        "#EstafasOnline",
        (
            "estafa", "fraude",
            "fraudulento", "suplantacion",
            "proveedor falso",
            "tienda falsa",
            "tienda online falsa",
            "oferta de empleo falsa",
            "oferta de trabajo falsa",
            "empleo falso"
        )
    ),

    (
        "#Privacidad",
        (
            "privacidad",
            "datos personales",
            "permisos de apps"
        )
    ),

    (
        "#Malware",
        (
            "malware", "ransomware",
            "troyano",
            "virus informatico"
        )
    ),

    (
        "#WiFi",
        (
            "wifi", "router",
            "red publica"
        )
    ),

    (
        "#CopiasDeSeguridad",
        (
            "copia de seguridad",
            "backup"
        )
    ),

    (
        "#Videollamadas",
        (
            "videollamada",
            "videoconferencia",
            "reunion virtual"
        )
    ),

    (
        "#InteligenciaArtificial",
        (
            "inteligencia artificial",
            "deepfake", "chatbot"
        )
    ),
)


# =====================================================
# AB-28 — NORMALIZACIÓN TEMÁTICA
# =====================================================

def texto_clave_ab(texto):
    return re.sub(
        r"[^a-z0-9]+",
        " ",
        normalizar(texto)
    ).strip()


# =====================================================
# AB-28 — COINCIDENCIAS CON PLURALES
# =====================================================

def aparece_ab(texto, concepto):

    def raiz(token):
        if (
            token.endswith("s")
            and len(token) > 5
        ):
            return token[:-1]

        return token

    clave = " ".join(
        raiz(t)
        for t in texto_clave_ab(concepto).split()
    )

    contenido = " ".join(
        raiz(t)
        for t in texto_clave_ab(texto).split()
    )

    return (
        " " + clave + " "
    ) in (
        " " + contenido + " "
    )


# =====================================================
# AB-28 — EXCLUIR DESPEDIDA
# =====================================================

def sin_cierre_ab(guion):
    texto = guion.strip()

    for cierre in CIERRES_ALERTA:
        if texto.casefold().endswith(
            cierre.casefold()
        ):
            return texto[
                :-len(cierre)
            ].strip()

    return texto


# =====================================================
# AB-28 — EXTRAER PALABRAS DEL TEMA
# =====================================================

def palabras_tema_ab(tema):
    return {
        (
            palabra[:-1]
            if palabra.endswith("s")
            and len(palabra) > 5
            else palabra
        )

        for palabra in texto_clave_ab(tema).split()

        if (
            len(palabra) >= 4
            and palabra not in PALABRAS_COMUNES_AB
        )
    }


# =====================================================
# AB-28 — PUNTUAR UNA FRASE
# =====================================================

def puntuar_frase_ab(frase, claves, indice):

    limpio = texto_clave_ab(frase)

    # ======================================
    # EXTENSIÓN
    # ======================================

    if not 6 <= len(frase.split()) <= 35:
        return None

    # ======================================
    # EVITAR AUTOPROMOCIÓN
    # ======================================

    if any(
        p in limpio
        for p in (
            "suscribete",
            "sigue a alerta binaria",
            "descubre mas consejos",
            "en este video",
            "en este short",
            "quedate hasta el final"
        )
    ):
        return None

    # ======================================
    # FILTRAR FRASES PROBLEMÁTICAS
    # ======================================

    if any(
        re.search(p, limpio)
        for p in EXCLUSIONES_RESUMEN_AB
    ):
        return None

    # ======================================
    # EVITAR REFERENCIAS SIN CONTEXTO
    # ======================================

    if re.match(
        r"^(?:si es asi|por eso|de esta forma|"
        r"de ese modo|en ese caso|esto|eso|"
        r"tambien|ademas|asi que)\b",
        limpio
    ):
        return None

    # ======================================
    # EVITAR INSTRUCCIONES INTERNAS
    # ======================================

    if any(
        re.search(p, limpio)
        for p in PATRONES_INTERNOS
    ):
        return None

    if "<" in frase or ">" in frase:
        return None

    # ======================================
    # RELACIÓN CON EL TEMA
    # ======================================

    tokens = set(
        limpio.split()
    )

    raices = {
        (
            palabra[:-1]
            if palabra.endswith("s")
            and len(palabra) > 5
            else palabra
        )
        for palabra in tokens
    }

    relacion = len(
        raices & claves
    )

    # ======================================
    # RECOMENDACIÓN PRÁCTICA
    # ======================================

    accion = any(
        re.search(p, limpio)
        for p in PATRONES_ACCION_AB
    )

    # ======================================
    # SITUACIÓN DE RIESGO
    # ======================================

    riesgo = bool(
        re.search(
            PATRON_RIESGO_AB,
            limpio
        )
    )

    datos = bool(
        re.search(
            r"\b\d+(?:[.,]\d+)?\s*%",
            limpio
        )
    )

    # ======================================
    # PUNTUACIÓN
    # ======================================

    puntuacion = (
        relacion * 5
        + int(accion) * 6
        + int(riesgo) * 3
        + min(len(frase.split()), 22) * 0.11
        - (1.0 if indice == 0 else 0.0)
        - (6.0 if datos else 0.0)
    )

    return {
        "frase": frase,
        "indice": indice,
        "puntuacion": puntuacion,
        "accion": accion,
        "riesgo": riesgo,
        "relacion": relacion,
    }


# =====================================================
# AB-28 — COMPLETAR PUNTUACIÓN
# =====================================================

def frase_completa_ab(frase):
    frase = " ".join(
        frase.split()
    ).strip()

    if (
        frase
        and frase[-1] not in ".!?"
    ):
        frase += "."

    return frase


# =====================================================
# AB-28 — INTRODUCCIÓN NEUTRA
# =====================================================

def inicio_neutro_ab(tema):
    base = " ".join(
        tema.strip(
            "¿?¡! ."
        ).split()
    )

    if not base:
        return (
            "Este Short ofrece consejos "
            "de seguridad digital."
        )

    base = re.sub(
        r"(?i)^consejos\s+para\s+"
        r"principiantes\s+sobre\s+",
        "",
        base
    )

    base = re.sub(
        r"(?i)^consejos\s+sobre\s+",
        "",
        base
    )

    if not base:
        return (
            "Este Short ofrece consejos "
            "de seguridad digital."
        )

    base = re.sub(
        r"(?i)^como\s+",
        "cómo ",
        base
    )

    base = re.sub(
        r"(?i)^por\s+que\s+",
        "por qué ",
        base
    )

    return (
        "En este Short hablamos de "
        + base[0].lower()
        + base[1:]
        + "."
    )


# =====================================================
# AB-28 — CREAR RESUMEN INTELIGENTE
# =====================================================

def crear_resumen_alerta(tema, guion):

    # ======================================
    # ELIMINAR CIERRE PROMOCIONAL
    # ======================================

    narracion = sin_cierre_ab(
        guion
    )

    frases = dividir_frases(
        narracion
    )

    claves = palabras_tema_ab(
        tema
    )

    # ======================================
    # EVALUAR FRASES
    # ======================================

    candidatas = []

    for i, frase in enumerate(frases):

        evaluacion = puntuar_frase_ab(
            frase,
            claves,
            i
        )

        if evaluacion is not None:
            candidatas.append(
                evaluacion
            )

    # ======================================
    # BUSCAR CONSEJO MÁS ÚTIL
    # ======================================

    acciones = sorted(
        (
            c
            for c in candidatas
            if c["accion"]
        ),
        key=lambda c: (
            -c["puntuacion"],
            c["indice"]
        )
    )

    # Si no podemos extraer un consejo
    # autónomo, no inventamos uno.

    if not acciones:

        print(
            "AVISO AB-28: resumen temático "
            "de respaldo; ninguna recomendación "
            "extraíble pasó los filtros.",
            flush=True
        )

        return inicio_neutro_ab(
            tema
        )

    consejo = acciones[0]

    # ======================================
    # BUSCAR CONTEXTO DEL RIESGO
    # ======================================

    contexto = sorted(
        (
            c
            for c in candidatas

            if (
                c["indice"] != consejo["indice"]
                and c["riesgo"]
                and not c["accion"]
                and c["relacion"] >= 1
            )
        ),

        key=lambda c: (
            -c["puntuacion"],
            c["indice"]
        )
    )

    # ======================================
    # COMBINAR DOS FRASES DEL GUION
    # ======================================

    if contexto:

        marco = contexto[0]

        palabras = len(
            (
                marco["frase"]
                + " "
                + consejo["frase"]
            ).split()
        )

        if palabras <= 55:

            return (
                frase_completa_ab(
                    marco["frase"]
                )
                + " "
                + frase_completa_ab(
                    consejo["frase"]
                )
            )

    # ======================================
    # RESPALDO SIN INVENTAR INFORMACIÓN
    # ======================================

    return (
        inicio_neutro_ab(tema)
        + " "
        + frase_completa_ab(
            consejo["frase"]
        )
    )


# =====================================================
# AB-28 — HASHTAGS TEMÁTICOS
# =====================================================

def generar_hashtags_alerta(tema):

    # ======================================
    # ETIQUETAS FIJAS
    # ======================================

    etiquetas = list(
        CONFIGURACIONES[
            "alerta_binaria"
        ]["hashtags"]
    )

    # ======================================
    # SOLO ANALIZAR EL TEMA
    # ======================================

    for etiqueta, expresiones in ETIQUETAS_AB:

        if any(
            aparece_ab(
                tema,
                expresion
            )
            for expresion in expresiones
        ):

            etiquetas.append(
                etiqueta
            )

        if len(etiquetas) >= 5:
            break

    # ======================================
    # ELIMINAR DUPLICADOS
    # ======================================

    return " ".join(
        dict.fromkeys(
            etiquetas
        )
    )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=sorted(CONFIGURACIONES),
        default=None
    )

    args = parser.parse_args()

    # ======================================
    # COMPROBAR CANAL
    # ======================================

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

    config = CONFIGURACIONES[
        canal
    ]

    # ======================================
    # LEER ARCHIVOS
    # ======================================

    guion = leer(
        GUION
    )

    tema = leer(
        TEMA
    )

    titulo = (
        TITULO.read_text(
            encoding="utf-8"
        ).strip()

        if TITULO.is_file()

        else tema
    )

    if not titulo:
        titulo = tema

    # ======================================
    # VALIDAR GUION
    # ======================================

    comprobar_guion(
        guion
    )

    # ======================================
    # GENERAR RESUMEN Y HASHTAGS
    # ======================================

    if canal == "alerta_binaria":

        resumen = crear_resumen_alerta(
            tema,
            guion
        )

        hashtags = generar_hashtags_alerta(
            tema
        )

    else:

        # Dato Nebular conserva el
        # funcionamiento original.

        resumen = crear_resumen(
            tema,
            guion,
            config
        )

        hashtags = generar_hashtags(
            tema,
            titulo,
            guion,
            config
        )

    # ======================================
    # CONSTRUIR DESCRIPCIÓN
    # ======================================

    descripcion = (
        config["introduccion"]
        + "\n\n"
        + resumen
        + "\n\n"
        + hashtags
        + "\n"
    )

    # ======================================
    # CONTROLAR LONGITUD
    # ======================================

    if len(descripcion) > 2200:

        raise ValueError(
            "La descripción supera los "
            "2200 caracteres"
        )

    # ======================================
    # GUARDAR ARCHIVO
    # ======================================

    SALIDA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    SALIDA.write_text(
        descripcion,
        encoding="utf-8"
    )

    # ======================================
    # MOSTRAR RESULTADO
    # ======================================

    print(
        "Canal:",
        config["nombre"]
    )

    print(
        "Tema:",
        tema
    )

    print(
        "\nDESCRIPCIÓN FINAL:\n"
    )

    print(
        descripcion
    )

    print(
        "Archivo guardado:",
        SALIDA
    )


if __name__ == "__main__":
    main()
