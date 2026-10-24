
import argparse
import json
import os
import random
import re
import subprocess
import unicodedata
from pathlib import Path


# ==========================================
# CONFIGURACION
# ==========================================

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "guiones"

LLAMA = RAIZ / "llama.cpp/build/bin/llama-cli"
MODELO = RAIZ / "modelo.gguf"

MAX_INTENTOS = 4
MIN_PALABRAS = 55
MAX_PALABRAS = 500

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

# Evita aceptar atribuciones o cifras que
# necesitarían una verificación externa.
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
# TEXTO
# ==========================================

def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        texto.casefold(),
    )

    return "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


def limpiar_guion(texto):
    """
    Extrae únicamente la respuesta generada
    por llama-cli.

    El formato observado en GitHub Actions es:
    Loading model...
    [información técnica]
    > /no_think [prompt] ... (truncated)
    [narración real]
    > Exiting...

    Si no puede identificar el límite entre
    prompt y respuesta, rechaza la salida.
    """

    texto = re.sub(
        r"\x1b\[[0-9;]*m",
        "",
        texto,
    )

    # Separar los mensajes de inicialización
    # y el prompt mostrado por llama-cli.
    marcador = re.search(
        r"\.\.\.\s*\(truncated\)",
        texto,
        flags=re.IGNORECASE,
    )

    if marcador:
        texto = texto[marcador.end():]

    elif any(
        expresion in texto
        for expresion in [
            "Loading model...",
            "available commands:",
            "TEMA:",
            "/no_think Escribe",
        ]
    ):
        raise ValueError(
            "No se pudo separar el prompt "
            "de la respuesta de Qwen3"
        )

    # Eliminar cierre del modo interactivo.
    texto = re.split(
        r"\s*>\s*Exiting\.\.\.",
        texto,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]

    # Eliminar estadísticas de llama.cpp.
    texto = re.split(
        r"(?:llama_perf_|prompt eval|eval time)",
        texto,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]

    # Eliminar razonamiento completo.
    texto = re.sub(
        r"<think>.*?</think>",
        "",
        texto,
        flags=re.IGNORECASE | re.DOTALL,
    )

    # No aceptar razonamiento incompleto.
    if re.search(
        r"<think>|</think>",
        texto,
        flags=re.IGNORECASE,
    ):
        raise ValueError(
            "Qwen3 devolvió razonamiento incompleto"
        )

    # Eliminar marcadores especiales del modelo.
    texto = re.sub(
        r"<\|[^>]+\|>",
        "",
        texto,
    )

    texto = re.sub(
        r"^```(?:text|markdown)?\s*|\s*```$",
        "",
        texto.strip(),
        flags=re.IGNORECASE,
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
# ARCHIVOS Y CONFIGURACION
# ==========================================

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
        isinstance(elemento, str)
        and elemento.strip()
        for elemento in datos
    ):
        raise ValueError(
            f"{ruta} contiene temas no válidos"
        )

    return datos


def configuracion(canal):
    carpeta = RAIZ / "canales" / canal

    ruta_config = carpeta / "config.json"

    datos = json.loads(
        ruta_config.read_text(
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
        carpeta / "prompt.txt",
    )


# ==========================================
# PROMPT
# ==========================================

def crear_prompt(tema, ruta_prompt):
    plantilla = ruta_prompt.read_text(
        encoding="utf-8"
    )

    if "{tema}" not in plantilla:
        raise RuntimeError(
            "El prompt no contiene {tema}"
        )

    instrucciones = plantilla.replace(
        "{tema}",
        tema,
    )

    return (
        "/no_think\n"
        + instrucciones
        + "\n\n"
        + "IMPORTANTE: Empieza directamente "
        + "con la primera frase que escuchará "
        + "el espectador. No copies ninguna "
        + "instrucción de este mensaje."
    )


# ==========================================
# GENERACION CON QWEN3
# ==========================================

def generar(tema, ruta_prompt, temperatura):
    if not LLAMA.is_file():
        raise FileNotFoundError(
            "No se encuentra llama-cli"
        )

    if not MODELO.is_file():
        raise FileNotFoundError(
            "No se encuentra modelo.gguf"
        )

    prompt = crear_prompt(
        tema,
        ruta_prompt,
    )

    comando = [
        str(LLAMA),
        "-m", str(MODELO),
        "-p", prompt,
        "-n", "350",
        "-c", "4096",
        "--temp", str(temperatura),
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
        check=False,
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            "Fallo al generar el guion: "
            + resultado.stderr[-1000:]
        )

    return limpiar_guion(
        resultado.stdout
    )


# ==========================================
# VALIDACION
# ==========================================

def validar_guion(guion, tema, canal):
    if not guion:
        raise ValueError(
            "La IA devolvió un texto vacío"
        )

    palabras = guion.split()

    if len(palabras) < MIN_PALABRAS:
        raise ValueError(
            "El guion es demasiado corto"
        )

    if len(palabras) > MAX_PALABRAS:
        raise ValueError(
            "El guion es demasiado largo"
        )

    texto = normalizar(guion)

    for patron in PATRONES_PROHIBIDOS:
        if re.search(
            patron,
            texto,
            flags=re.IGNORECASE | re.MULTILINE,
        ):
            raise ValueError(
                "El guion contiene instrucciones "
                f"internas: {patron}"
            )

    if "{" in guion or "}" in guion:
        raise ValueError(
            "El guion contiene marcadores internos"
        )

    if "<" in guion or ">" in guion:
        raise ValueError(
            "El guion contiene etiquetas internas"
        )

    if re.search(
        r"(^|\s)[#*]{1,3}\s",
        guion,
    ):
        raise ValueError(
            "El guion contiene formato Markdown"
        )

    if re.search(
        r"\b(?:INSTRUCCIONES|REGLAS|PROMPT)\b",
        guion,
        flags=re.IGNORECASE,
    ):
        raise ValueError(
            "El guion contiene instrucciones"
        )

    nombres = [
        "Dato Nebular",
        "Alerta Binaria",
    ]

    if any(
        normalizar(nombre) in texto
        for nombre in nombres
    ):
        raise ValueError(
            "La IA ha incluido el nombre del canal"
        )

    if len(
        re.findall(r"[.!?]", guion)
    ) < 3:
        raise ValueError(
            "El guion no tiene suficientes frases"
        )

    frases = [
        normalizar(frase.strip())
        for frase in re.split(
            r"(?<=[.!?])\s+",
            guion,
        )
        if len(frase.split()) >= 5
    ]

    if len(frases) != len(set(frases)):
        raise ValueError(
            "El guion contiene frases repetidas"
        )

    # Estas expresiones requieren verificación
    # externa. No debemos aceptar automáticamente
    # estadísticas ni estudios inventados.
    for patron in PATRONES_DATOS_NO_VERIFICADOS:
        if re.search(
            patron,
            texto,
            flags=re.IGNORECASE,
        ):
            raise ValueError(
                "El guion contiene una cifra "
                "o atribución no verificada: "
                + patron
            )

    return True


# ==========================================
# SELECCION DE TEMAS
# ==========================================

def seleccionar_tema(temas, historial):
    utilizados = set(historial)

    disponibles = [
        tema
        for tema in temas
        if tema not in utilizados
    ]

    if not disponibles:
        raise RuntimeError(
            "No quedan temas disponibles"
        )

    return random.choice(
        disponibles
    )


# ==========================================
# REINTENTOS Y DIAGNOSTICO
# ==========================================

def generar_guion_valido(
    tema,
    prompt,
    canal,
):
    ultimo_error = None

    for intento in range(
        1,
        MAX_INTENTOS + 1,
    ):
        print(
            f"Generando guion: intento "
            f"{intento}/{MAX_INTENTOS}",
            flush=True,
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
            )

            validar_guion(
                guion,
                tema,
                canal,
            )

            print(
                "Guion validado correctamente.",
                flush=True,
            )

            print(
                "Palabras del guion:",
                len(guion.split()),
                flush=True,
            )

            return guion

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired,
        ) as error:
            ultimo_error = error

            print(
                "Guion rechazado:",
                str(error),
                flush=True,
            )

            if guion is not None:
                print(
                    "Palabras generadas:",
                    len(guion.split()),
                    flush=True,
                )

                print(
                    "INICIO DEL TEXTO RECHAZADO:\n",
                    guion[:1500],
                    flush=True,
                )

                print(
                    "\nFIN DEL TEXTO RECHAZADO:\n",
                    guion[-500:],
                    flush=True,
                )

    raise RuntimeError(
        "No se consiguió generar un guion "
        "válido tras "
        f"{MAX_INTENTOS} intentos. "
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
        default=None,
    )

    args = parser.parse_args()

    canal_entorno = os.environ.get(
        "CANAL",
        "",
    ).strip()

    if (
        args.canal
        and canal_entorno
        and args.canal != canal_entorno
    ):
        raise RuntimeError(
            "El canal solicitado no coincide "
            "con el canal del workflow"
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
        ruta_prompt,
    ) = configuracion(canal)

    temas = leer_lista(
        ruta_temas
    )

    historial = leer_lista(
        ruta_historial
    )

    tema = seleccionar_tema(
        temas,
        historial,
    )

    print(
        "Canal:",
        canal,
        flush=True,
    )

    print(
        "Tema seleccionado:",
        tema,
        flush=True,
    )

    SALIDA.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Eliminar archivos anteriores.
    for nombre in [
        "guion.txt",
        "tema_actual.txt",
    ]:
        ruta = SALIDA / nombre

        if ruta.exists():
            ruta.unlink()

    guion = generar_guion_valido(
        tema,
        ruta_prompt,
        canal,
    )

    # Dato Nebular: no añadir la frase
    # obligatoria de suscripción al final.
    # Alerta Binaria mantiene el sistema anterior.

    if canal == "dato_nebular":
        guion_final = guion.rstrip()
    else:
        frase = random.choice(FRASES[canal])
        guion_final = guion.rstrip() + " " + frase

    (SALIDA / "guion.txt").write_text(
        guion_final,
        encoding="utf-8",
    )

    (SALIDA / "tema_actual.txt").write_text(
        tema,
        encoding="utf-8",
    )

    print(
        "Guion final generado correctamente.",
        flush=True,
    )

    print(
        "Palabras totales:",
        len(guion_final.split()),
        flush=True,
    )

    print(
        "GUION FINAL:\n",
        guion_final,
        flush=True,
    )


if __name__ == "__main__":
    main()
