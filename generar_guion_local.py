"""AB-29.1: guiones con reintentos guiados por errores editoriales.
Solo se ajusta la generación de Alerta Binaria; Dato Nebular mantiene
su prompt, límites, selector de temas y salida original.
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
    r"eres un experto", r"tu tarea es", r"tema obligatorio",
    r"reglas obligatorias", r"instrucciones\s*:",
    r"escribe solamente", r"escribe aproximadamente",
    r"devuelve unicamente", r"devuelve solamente",
    r"texto de la narracion", r"guion original en espanol",
    r"youtube short sobre", r"no incluyas titulos",
    r"no incluyas etiquetas", r"no inventes amenazas",
    r"no proporciones instrucciones", r"no presentes riesgos hipoteticos",
    r"llama\.cpp", r"tokens predicted", r"prompt eval",
    r"como modelo de lenguaje", r"como inteligencia artificial",
    r"loading model", r"available commands", r"exiting\.\.\.",
    r"^\s*(tema|guion|narracion|respuesta)\s*:",
]

PATRONES_DATOS_NO_VERIFICADOS = [
    r"\b\d+(?:[.,]\d+)?\s*%",
    r"\bsegun (?:un |una )?(?:estudio|informe|investigacion)",
    r"\bun estudio (?:de|realizado|demuestra|revela)",
    r"\b(?:la universidad|investigadores|cientificos) "
    r"(?:de|han demostrado|descubrieron)",
    r"\besta demostrado que", r"\b(?:millones|miles) de personas",
]


# ==========================================
# NORMALIZACIÓN
# ==========================================

def normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto).casefold())
    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


# ==========================================
# LIMPIAR RESPUESTA DE QWEN3
# ==========================================

def limpiar_guion(texto):
    texto = re.sub(r"\x1b\[[0-9;]*m", "", texto)

    marcador = re.search(
        r"\.\.\.\s*\(truncated\)",
        texto,
        re.I
    )

    if marcador:
        texto = texto[marcador.end():]

    elif any(x in texto for x in (
        "Loading model...",
        "available commands:",
        "TEMA:",
        "/no_think Escribe"
    )):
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


# ==========================================
# LEER LISTAS
# ==========================================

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
# AB-29.1 — PROMPT MEJORADO
# ==========================================

def crear_prompt(tema, ruta_prompt, correccion=""):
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
            "específicas de protección. "
            "No inventes datos.\n"
        )

        # Aclaración específica para temas ambiguos.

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

        # AB-29.1:
        # El siguiente intento recibe el error anterior.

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

def generar(tema, ruta_prompt, temperatura, correccion=""):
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
# VALIDACIÓN DE GUIONES
# ==========================================

def validar_guion(guion, tema, canal):
    if not guion:
        raise ValueError(
            "La IA devolvió un texto vacío"
        )

    # AB-29.1:
    # La longitud ahora coincide con AB-25.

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

    return True


# ==========================================
# DATO NEBULAR — CLASIFICADOR ORIGINAL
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
# SELECCIONAR TEMA
# ==========================================

def seleccionar_tema(temas, historial, canal):
    if canal != "dato_nebular":

        disponibles = [
            t for t in temas
            if t not in set(historial)
        ]

        if not disponibles:
            raise RuntimeError(
                "No quedan temas disponibles"
            )

        return random.choice(disponibles)

    from priorizar_temas_nebular import elegir_tema

    return elegir_tema(
        temas,
        historial,
        clasificar_tema_dato_nebular
    )


# ==========================================
# AB-29.1 — REINTENTOS CON CORRECCIONES
# ==========================================

def generar_guion_valido(tema, prompt, canal, cierre=""):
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
                0.35 if intento % 2 else 0.55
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

            # Primera validación:
            # longitud, repeticiones y etiquetas.

            validar_guion(
                guion,
                tema,
                canal
            )

            # Segunda validación:
            # auditoría editorial AB-25.

            if canal == "alerta_binaria":

                if not cierre:
                    raise ValueError(
                        "Falta el cierre automático del canal"
                    )

                from revisar_guion_alerta import revisar

                informe = revisar(
                    tema,
                    guion.rstrip() + " " + cierre
                )

                if informe.get("errores"):
                    raise ValueError(
                        "Auditoría editorial AB-25: "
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

            # Nueva funcionalidad AB-29.1:
            # Qwen3 recibe información del fallo.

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

    ruta_temas, ruta_historial, ruta_prompt = (
        configuracion(canal)
    )

    temas = leer_lista(ruta_temas)
    historial = leer_lista(ruta_historial)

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

    # En Alerta Binaria se elige el cierre
    # antes de auditar el guion.

    cierre = (
        random.choice(FRASES[canal])
        if canal == "alerta_binaria"
        else ""
    )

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
