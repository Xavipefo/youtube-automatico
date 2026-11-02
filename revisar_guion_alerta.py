"""
AB-25 — Auditoría editorial de Alerta Binaria.

Uso:
python revisar_guion_alerta.py --canal alerta_binaria

Compatible con generar_guion_local.py:
from revisar_guion_alerta import revisar

No utiliza APIs.
No modifica el guion.
No afecta a Dato Nebular.
No publica contenido.

Esta auditoría reduce errores detectables, pero
no sustituye la revisión humana de exactitud factual.
"""

import argparse
import json
import os
import re
import unicodedata

from datetime import datetime, timezone
from pathlib import Path


# =====================================================
# CONFIGURACIÓN
# =====================================================

RAIZ = Path(__file__).resolve().parent

GUION = RAIZ / "guiones/guion.txt"
TEMA = RAIZ / "guiones/tema_actual.txt"

REPORTE = (
    RAIZ / "guiones/informe_editorial_alerta.json"
)


# =====================================================
# CIERRES AUTOMÁTICOS
# =====================================================

CIERRES = (
    "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital.",
    "Sigue a Alerta Binaria para proteger mejor tu privacidad.",
    "Descubre más consejos de ciberseguridad en Alerta Binaria.",
)


# =====================================================
# PALABRAS GENÉRICAS
# =====================================================

STOP = {
    "consejo",
    "consejos",
    "principiante",
    "principiantes",
    "guia",
    "como",
    "cuando",
    "donde",
    "porque",
    "cual",
    "sobre",
    "para",
    "antes",
    "despues",
    "desde",
    "hasta",
    "entre",
    "contra",
    "evitar",
    "identificar",
    "detectar",
    "reconocer",
    "aprender",
    "proteger",
    "proteccion",
    "seguridad",
    "digital",
    "digitales",
    "internet",
    "practica",
    "practicas",
    "conviene",
    "recomendaciones",
    "pasos",
    "usar",
    "utilizar",
    "hacer",
    "saber",
    "tener",
    "puedes",
    "debes",
    "este",
    "esta",
    "estos",
    "estas",
    "otro",
    "otra",
    "ellos",
    "ellas",
    "estar",
    "las",
    "los",
    "una",
    "uno",
    "unos",
    "unas",
    "del",
    "con",
    "sin",
    "que",
    "por",
    "muy",
    "mas",
    "sus",
    "tus",
    "son",
    "riesgo",
    "riesgos",
    "amenaza",
    "amenazas",
    "mejor",
    "forma",
    "manera",
}


# =====================================================
# AB-25 — GRUPOS TEMÁTICOS
# =====================================================

# Permiten reconocer distintas formas de referirse
# a un mismo concepto.
#
# La comprobación se hace sobre la narración
# sin incluir el cierre promocional.

GRUPOS = {

    "chats": (
        r"\bchats?\b",
        r"\bconversacion(?:es)?\b",
        r"\bmensajeria\b",
        r"\bmensaj(?:e|es)\s+privad",
        r"\bte\s+escrib\w*\b",
        r"\bte\s+contact\w*\b",
        r"\bmensaje\b",
        r"\bhabl\w*\s+por\s+internet\b",
    ),

    "desconocidos": (
        r"\bdesconocid\w*\b",
        r"\bextrano\w*\b",
        r"\bque\s+no\s+conoc\w*\b",
        r"\bno\s+conoc\w*\b",
        r"\bpersona\s+ajena\b",
        r"\bperfil\s+que\s+no\s+conoc\w*\b",
        r"\bquien\s+te\s+escrib\w*\b",
        r"\bcontacto\s+no\s+guardado\b",
    ),

    "sms": (
        r"\bsms\b",
        r"\bsmishing\b",
        r"\bmensaje\s+de\s+texto\b",
    ),

    "correo": (
        r"\bcorreo\w*\b",
        r"\bemails?\b",
        r"\be\s*mail\b",
        r"\bphishing\b",
        r"\bbandeja\s+de\s+entrada\b",
    ),

    "qr": (
        r"\bqr\b",
        r"\bquishing\b",
    ),

    "codigos": (
        r"\bcodig\w*\b",
        r"\botp\b",
        r"\b2fa\b",
        r"\bmfa\b",
        r"\bdoble\s+factor\b",
        r"\bautenticac\w*\b",
        r"\bverificacion\b",
    ),

    "contrasenas": (
        r"\bcontrasen\w*\b",
        r"\bpassword\b",
        r"\bpasskeys?\b",
        r"\bgestor\s+de\s+claves\b",
        r"\bcredencial\w*\b",
    ),

    "wifi": (
        r"\bwifi\b",
        r"\bwi\s+fi\b",
        r"\brouter\b",
        r"\bred\s+publica\b",
        r"\bred\s+inalambrica\b",
    ),

    "bancos": (
        r"\bbanc\w*\b",
        r"\bentidad\s+financiera\b",
        r"\bcuenta\s+bancaria\b",
    ),

    "proveedores": (
        r"\bproveedor\w*\b",
        r"\bvendedor\w*\b",
        r"\bcomerciante\w*\b",
    ),

    "malware": (
        r"\bmalware\b",
        r"\bransomware\b",
        r"\btroyan\w*\b",
        r"\bvirus\b",
        r"\bsoftware\s+malicioso\b",
    ),

    "copias": (
        r"\bbackup\b",
        r"\bcopia\s+de\s+seguridad\b",
        r"\bcopias\s+de\s+seguridad\b",
        r"\brespaldo\s+de\s+datos\b",
    ),

    "privacidad": (
        r"\bprivacidad\b",
        r"\bdatos\s+personales\b",
        r"\binformacion\s+personal\b",
        r"\bdatos\s+privados\b",
    ),

    "llamadas": (
        r"\bvishing\b",
        r"\bllamada\w*\b",
        r"\bllama\s+por\s+telefono\b",
    ),

    "redes_sociales": (
        r"\bred\w*\s+social\w*\b",
        r"\binstagram\b",
        r"\btiktok\b",
        r"\bfacebook\b",
        r"\bwhatsapp\b",
        r"\btelegram\b",
    ),

    "suplantacion": (
        r"\bsuplantacion\b",
        r"\bse\s+hace\s+pasar\b",
        r"\bse\s+hacen\s+pasar\b",
        r"\bidentidad\s+falsa\b",
        r"\brobo\s+de\s+identidad\b",
    ),
}


# =====================================================
# AB-25 — ALERTAS DE PRECISIÓN
# =====================================================

# Estas comprobaciones generan avisos.
# No bloquean por sí solas el guion.

AVISOS_PRECISION = (

    (
        "codigo_falso",

        r"\bcodig\w*"
        r"(?:\s+de\s+verificacion)?"
        r"\s+fals\w*\b",

        "Revisa la afirmación: un código auténtico "
        "también puede utilizarse en una estafa.",
    ),

    (
        "codigo_en_app",

        r"\b(?:busca|encuentra|comprueba|revisa)"
        r"\s+(?:el|tu|los)?\s*codig\w*"
        r".{0,35}"
        r"\b(?:en|dentro\s+de)\s+"
        r"(?:la|tu|una)?\s*(?:app|aplicacion)\b",

        "No todos los servicios muestran sus códigos "
        "dentro de la aplicación.",
    ),

    (
        "https_confianza",

        r"\b(?:https|candado|certificado|logo)\b"
        r".{0,60}"
        r"\b(?:garantiza|demuestra|confirma)\b"
        r".{0,35}"
        r"\b(?:seguro|legitimo|autentico)\b",

        "HTTPS y los símbolos gráficos no garantizan "
        "que una web sea legítima.",
    ),

    (
        "absolutos",

        r"\b(?:infalible|100\s*%\s*segur\w*|"
        r"proteccion\s+garantizada)\b",

        "Revisa las promesas de seguridad absoluta.",
    ),

    (
        "formalidad",

        r"\b(?:usted|compruebe|comparta|"
        r"revise\s+usted)\b",

        "Mantén el tuteo de forma consistente.",
    ),

    (
        "lenguaje_vago",

        r"\b(?:juego\s+de\s+palabras|"
        r"si\s+no\s+sabes\s+que\s+hacer)\b",

        "Sustituye la metáfora o el consejo vago "
        "por una acción concreta.",
    ),
)


# =====================================================
# AB-25 — RECOMENDACIONES INSEGURAS
# =====================================================

# Estas reglas detectan algunas instrucciones
# directamente peligrosas.
#
# No deben bloquear recomendaciones negativas
# como «No compartas tu código».

REGLAS_INSEGURAS = (

    (
        "compartir_codigos",

        r"(?:^|[.!?;]\s+)"
        r"(?:comparte|envia|facilita|entrega|reenvia)"
        r"\s+(?:tu\s+|el\s+|los\s+)?"
        r"codig\w*"
        r"(?:\s+de\s+verificacion)?"
        r".{0,55}"
        r"\b(?:agente|soporte|operador|asesor|"
        r"desconocido|tercero)\b",

        "No se debe recomendar compartir códigos "
        "de acceso con terceros.",
    ),

    (
        "introducir_codigo_en_enlace",

        r"(?:^|[.!?;]\s+)"
        r"(?:introduce|escribe|pega)"
        r"\s+(?:tu\s+|el\s+)?"
        r"codig\w*"
        r".{0,60}"
        r"\b(?:enlace|pagina|web|sitio)"
        r"\s+(?:sospechoso|desconocido|recibido)\b",

        "El guion aconseja introducir un código "
        "en una web o enlace no verificado.",
    ),

    (
        "idioma_como_prueba",

        r"\b(?:comprueba|verifica|fijate|asegurate)"
        r"\s+si\s+"
        r"(?:el\s+|un\s+)?"
        r"(?:chat|mensaje|correo)"
        r".{0,45}"
        r"\b(?:esta|es|escribe)"
        r"\s+en\s+espanol\b",

        "El idioma del chat o mensaje no es "
        "una prueba de autenticidad.",
    ),

    (
        "apariencia_como_prueba",

        r"\b(?:confia|es\s+seguro|es\s+legitimo|"
        r"puedes\s+confiar)\b"
        r".{0,70}"
        r"\b(?:esta\s+en\s+espanol|"
        r"parece\s+ser\s+de\s+un\s+amigo|"
        r"foto\s+de\s+perfil)\b",

        "El idioma, la foto o el aspecto del "
        "remitente no bastan para confiar.",
    ),
)


# =====================================================
# AB-25 — MEDIDAS DE PROTECCIÓN
# =====================================================

# Se comprueba que haya instrucciones concretas.
# «No hagas nada» no cuenta por sí solo.

ACCIONES = (

    r"\b(?:comprueba|verifica|revisa|"
    r"contrasta|confirma)\b",

    r"\b(?:bloquea|denuncia|reporta|silencia)\b",

    r"\b(?:contacta|consulta|llama)\b"
    r".{0,65}"
    r"\b(?:oficial|entidad|banco|servicio|empresa)\b",

    r"\b(?:no\s+|nunca\s+)"
    r"(?:compartas|facilites|entregues|envies|"
    r"pulses|abras|introduzcas|respondas|"
    r"descargues|instales|reenvies)\b",

    r"\b(?:activa|actualiza|cambia|configura|"
    r"desactiva|revoca)\b",

    r"\b(?:accede|entra|abre)\b"
    r".{0,50}"
    r"\b(?:oficial|por\s+tu\s+cuenta)\b",

    r"\b(?:utiliza|usa)\b"
    r".{0,50}"
    r"\b(?:gestor|autenticacion|"
    r"dos\s+factores|verificacion)\b",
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
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9%]+",
        " ",
        texto
    ).strip()


# =====================================================
# NORMALIZAR PLURALES
# =====================================================

def forma_token(palabra):

    p = normalizar(palabra)

    if (
        p.endswith("es")
        and len(p) >= 7
    ):
        return p[:-2]

    if (
        p.endswith("s")
        and len(p) >= 6
    ):
        return p[:-1]

    return p


# =====================================================
# PALABRAS CLAVE DEL TEMA
# =====================================================

def claves_tema(tema):

    claves = set()

    for palabra in normalizar(tema).split():

        if (
            len(palabra) >= 4
            and palabra not in STOP
        ):
            claves.add(
                forma_token(palabra)
            )

    return sorted(claves)


# =====================================================
# SEPARAR FRASE PROMOCIONAL
# =====================================================

def separar_cierre(guion):

    limpio = guion.strip()

    for cierre in CIERRES:

        if limpio.endswith(cierre):

            cuerpo = limpio[
                :-len(cierre)
            ].strip()

            return cuerpo, cierre

    return limpio, ""


# =====================================================
# SEPARAR FRASES
# =====================================================

def frases_de(texto):

    limpio = " ".join(
        texto.split()
    )

    return [
        frase.strip()

        for frase in re.split(
            r"(?<=[.!?;])\s+",
            limpio
        )

        if frase.strip()
    ]


# =====================================================
# BUSCAR PATRONES TEMÁTICOS
# =====================================================

def contiene_patron(texto_normal, patrones):

    return any(
        re.search(
            patron,
            texto_normal
        )

        for patron in patrones
    )


# =====================================================
# AB-25 — COMPROBAR COHERENCIA TEMÁTICA
# =====================================================

def relacion_tema(tema, narracion):

    tema_n = normalizar(
        tema
    )

    guion_n = normalizar(
        narracion
    )

    # Detectar conceptos del tema.

    dominios = [
        nombre

        for nombre, patrones in GRUPOS.items()

        if contiene_patron(
            tema_n,
            patrones
        )
    ]

    # Comprobar cuáles aparecen en el guion.

    presentes = [
        nombre

        for nombre in dominios

        if contiene_patron(
            guion_n,
            GRUPOS[nombre]
        )
    ]

    faltantes = [
        nombre

        for nombre in dominios

        if nombre not in presentes
    ]

    # Comprobación complementaria
    # mediante palabras individuales.

    claves = claves_tema(
        tema
    )

    palabras_guion = {
        forma_token(palabra)

        for palabra in guion_n.split()
    }

    coincidencias = sorted(
        set(claves) & palabras_guion
    )

    # Si el tema contiene uno o dos conceptos
    # reconocidos, se exigen ambos.
    #
    # Para temas más amplios se exigen dos
    # conceptos como mínimo.

    necesarios = min(
        2,
        len(dominios)
    )

    if dominios:

        coherente = (
            len(presentes) >= necesarios
        )

    else:

        coherente = (
            bool(coincidencias)
            or not claves
        )

    return {
        "coherente": coherente,

        "dominios_tema": dominios,

        "dominios_guion": presentes,

        "dominios_ausentes": faltantes,

        "dominios_necesarios": necesarios,

        "palabras_clave_tema": claves,

        "coincidencias_tema": coincidencias,
    }


# =====================================================
# AB-25 — AUDITORÍA EDITORIAL
# =====================================================

def revisar(tema, guion):

    errores = []
    avisos = []
    alertas = []

    # ======================================
    # EXCLUIR EL CIERRE PROMOCIONAL
    # ======================================

    narracion, cierre = separar_cierre(
        guion
    )

    frases = frases_de(
        narracion
    )

    total = len(
        guion.split()
    )

    cuerpo = len(
        narracion.split()
    )

    primera = (
        frases[0]
        if frases
        else ""
    )

    texto = normalizar(
        narracion
    )

    # ======================================
    # COHERENCIA CON EL TEMA
    # ======================================

    relacion = relacion_tema(
        tema,
        narracion
    )

    if not tema.strip():

        errores.append(
            "El tema está vacío."
        )

    if not narracion:

        errores.append(
            "La narración principal está vacía."
        )

    # ======================================
    # EXTENSIÓN TOTAL
    # ======================================

    if not 40 <= total <= 160:

        errores.append(
            "Longitud total incompatible "
            f"con AB-8: {total} palabras "
            "(40–160)."
        )

    # ======================================
    # EXTENSIÓN DE LA NARRACIÓN
    # ======================================

    if not 70 <= cuerpo <= 100:

        errores.append(
            f"Narración de {cuerpo} palabras: "
            "AB-25 exige entre 70 y 100 "
            "antes del cierre."
        )

    elif cuerpo > 90:

        avisos.append(
            "La narración supera el objetivo "
            "recomendado de 70–90 palabras."
        )

    # ======================================
    # IDENTIFICAR CIERRE
    # ======================================

    if not cierre:

        avisos.append(
            "No se reconoce la frase final "
            "automática del canal."
        )

    # ======================================
    # ESTRUCTURA DE FRASES
    # ======================================

    if len(frases) < 3:

        errores.append(
            "La narración debe tener "
            "al menos tres frases."
        )

    elif not 5 <= len(frases) <= 9:

        avisos.append(
            "Se recomiendan 5–7 "
            "frases principales."
        )

    # ======================================
    # DETECTAR ETIQUETAS DEL MODELO
    # ======================================

    etiquetas = (

        r"<\s*/?think\b",

        r"<\|im_(?:start|end)\|>",

        r"```",

        r"loading model|tokens predicted|"
        r"prompt eval|truncated",

        r"tema obligatorio|reglas obligatorias|"
        r"tu tarea es|formato de salida",

        r"como modelo de lenguaje",
    )

    if any(
        re.search(
            patron,
            guion,
            re.IGNORECASE
        )

        for patron in etiquetas
    ):

        errores.append(
            "El guion contiene etiquetas "
            "o instrucciones internas de Qwen3."
        )

    # ======================================
    # FRASES REPETIDAS
    # ======================================

    repeticiones = [
        normalizar(frase)

        for frase in frases

        if len(frase.split()) >= 4
    ]

    if len(repeticiones) != len(
        set(repeticiones)
    ):

        errores.append(
            "Se repite literalmente "
            "una frase de la narración."
        )

    # ======================================
    # TEMA PRINCIPAL
    # ======================================

    if not relacion["coherente"]:

        detalle = (
            ", ".join(
                relacion["dominios_ausentes"]
            )
            or "conceptos principales"
        )

        errores.append(
            "El guion no cubre suficientemente "
            "el tema: faltan "
            + detalle
            + ". Se comprueba sin contar "
            "el mensaje promocional."
        )

    # ======================================
    # GANCHO INICIAL
    # ======================================

    gancho_n = normalizar(
        primera
    )

    palabras_gancho = len(
        primera.split()
    )

    if (
        primera
        and not 6 <= palabras_gancho <= 14
    ):

        avisos.append(
            f"Gancho de {palabras_gancho} "
            "palabras; objetivo 6–14."
        )

    ganchos_genericos = (
        "sabias que",
        "hoy vamos a",
        "en este video",
        "te voy a explicar",
        "quedate hasta el final",
        "no te lo vas a creer",
    )

    if gancho_n.startswith(
        ganchos_genericos
    ):

        avisos.append(
            "El gancho inicial "
            "es demasiado genérico."
        )

    # ======================================
    # FRASES DEMASIADO LARGAS
    # ======================================

    if any(
        len(frase.split()) > 32

        for frase in frases
    ):

        avisos.append(
            "Hay frases de más de "
            "32 palabras; conviene dividirlas."
        )

    # ======================================
    # MEDIDAS CONCRETAS DE PROTECCIÓN
    # ======================================

    acciones = sorted({
        indice

        for indice, patron in enumerate(
            ACCIONES,
            1
        )

        if re.search(
            patron,
            texto
        )
    })

    if not acciones:

        errores.append(
            "No se ha detectado ninguna medida "
            "de protección concreta. "
            "El vídeo debe decir qué hacer "
            "o evitar frente al riesgo."
        )

    # ======================================
    # AVISOS DE PRECISIÓN
    # ======================================

    for (
        codigo,
        patron,
        explicacion
    ) in AVISOS_PRECISION:

        if re.search(
            patron,
            texto
        ):

            alertas.append({
                "codigo": codigo,
                "nivel": "revision",
                "explicacion": explicacion,
            })

            avisos.append(
                explicacion
            )

    # ======================================
    # REGLAS DE SEGURIDAD
    # ======================================

    # Se conservan los signos de puntuación
    # para reconocer órdenes directas.

    marcado = unicodedata.normalize(
        "NFD",
        narracion.casefold()
    )

    marcado = "".join(
        caracter
        for caracter in marcado
        if unicodedata.category(caracter) != "Mn"
    )

    for (
        codigo,
        patron,
        explicacion
    ) in REGLAS_INSEGURAS:

        if re.search(
            patron,
            marcado,
            re.IGNORECASE | re.DOTALL
        ):

            errores.append(
                explicacion
            )

            alertas.append({
                "codigo": codigo,
                "nivel": "bloqueo",
                "explicacion": explicacion,
            })

    # ======================================
    # DATOS ESTADÍSTICOS
    # ======================================

    if re.search(
        r"\b\d+(?:[.,]\d+)?\s*%",
        narracion
    ):

        avisos.append(
            "Se incluye un porcentaje: "
            "debe comprobarse su fuente."
        )

    # ======================================
    # CONSTRUIR INFORME FINAL
    # ======================================

    resultado = {

        "canal": "alerta_binaria",

        "fase": "AB-25",

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "estado": (
            "bloqueado"
            if errores
            else "apto_editorialmente"
        ),

        "tema": tema,

        "palabras_total": total,

        "palabras_cuerpo": cuerpo,

        "numero_frases": len(
            frases
        ),

        "palabras_primera_frase": (
            palabras_gancho
        ),

        "cierre_automatico_identificado": (
            bool(cierre)
        ),

        **relacion,

        "acciones_detectadas": len(
            acciones
        ),

        "alertas_de_precision": alertas,

        "errores": list(
            dict.fromkeys(errores)
        ),

        "avisos": list(
            dict.fromkeys(avisos)
        ),

        "requiere_revision_humana": True,

        "verificacion_factual_automatica": False,
    }

    return resultado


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
    # PROTEGER DATO NEBULAR
    # ======================================

    if os.environ.get(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise SystemExit(
            "Este revisor es exclusivo "
            "de Alerta Binaria."
        )

    # ======================================
    # LEER ARCHIVOS
    # ======================================

    errores_lectura = []

    def leer(ruta):

        try:

            return ruta.read_text(
                encoding="utf-8"
            ).strip()

        except (
            OSError,
            UnicodeError
        ) as error:

            errores_lectura.append(
                f"No se puede leer "
                f"{ruta.name}: {error}"
            )

            return ""

    tema = leer(
        TEMA
    )

    guion = leer(
        GUION
    )

    # ======================================
    # EJECUTAR AUDITORÍA
    # ======================================

    resultado = revisar(
        tema,
        guion
    )

    if errores_lectura:

        resultado["errores"] = (
            errores_lectura
            + resultado["errores"]
        )

        resultado["estado"] = (
            "bloqueado"
        )

    # ======================================
    # GUARDAR INFORME
    # ======================================

    REPORTE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORTE.write_text(
        json.dumps(
            resultado,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        json.dumps(
            resultado,
            ensure_ascii=False,
            indent=2
        ),
        flush=True
    )

    # ======================================
    # BLOQUEAR GUIONES INCORRECTOS
    # ======================================

    if resultado["errores"]:

        raise SystemExit(
            "AB-25: guion bloqueado; "
            "revisar informe_editorial_alerta.json"
        )

    print(
        "AB-25: auditoría superada. "
        "Revisar los avisos antes de publicar.",
        flush=True
    )


if __name__ == "__main__":
    main()
