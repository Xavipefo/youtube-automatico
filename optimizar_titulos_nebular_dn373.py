#!/usr/bin/env python3
"""DN-37.3: revisión conservadora de los títulos de Shorts de Dato Nebular.

Utiliza exclusivamente el título y los candidatos YA generados. No llama a
modelos de IA, no toca miniaturas, no publica y no modifica otros canales.
"""

import argparse
import json
import os
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
GUIONES = RAIZ / "guiones"

VACIAS = {
    "a", "al", "de", "del", "el", "la", "los", "las", "lo", "un", "una",
    "unos", "unas", "y", "o", "en", "por", "para", "con", "sin", "como",
    "que", "cual", "cuando", "donde", "si", "se", "su", "sus", "es", "son",
    "ser", "estar", "esta", "este", "estos", "estas", "hace", "hacen",
    "puede", "pueden", "sabe", "sabemos", "funciona", "funcionan",
    "funcionamiento", "estudia", "estudian", "estudiar", "estudian",
    "forma", "forman", "produce", "producen", "tiene", "tienen",
    "hay", "algo", "todo", "sobre", "entre", "desde", "hasta", "mas",
}

ENGANOS = (
    "no vas a creer", "nadie te cuenta", "la verdad oculta",
    "te dejara sin palabras", "esto lo cambia todo", "secreto revelado",
    "infalible", "garantizado", "suscribete", "titulo final",
    "loading model", "llama cpp", "como modelo de lenguaje",
)

GENERICOS = (
    "como funciona ", "como funcionan ", "como se estudia ",
    "como se estudian ", "que tiene de sorprendente ",
    "que tienen de sorprendente ",
)


# ==========================================
# NORMALIZACION
# ==========================================

def normalizar(texto):
    texto = unicodedata.normalize("NFD", str(texto).casefold())
    texto = "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(
        r"\s+", " ",
        re.sub(r"[^a-z0-9]+", " ", texto)
    ).strip()


def limpiar(texto):
    texto = re.sub(
        r"\s+", " ", str(texto)
    ).strip().strip('"“”«»')

    texto = re.sub(
        r"^\d+[.)]\s*", "", texto
    )

    texto = re.sub(
        r"^(?:t[ií]tulo(?:_final)?|opci[oó]n\s*\d+)\s*:\s*",
        "",
        texto,
        flags=re.I
    )

    return texto.strip().strip('"“”«»')


# ==========================================
# IDENTIFICAR CONCEPTOS
# ==========================================

def raiz_palabra(palabra):
    if len(palabra) >= 7:
        return palabra[:5]

    if len(palabra) >= 5 and palabra[-1:] == "s":
        return palabra[:-1]

    return palabra


def conceptos(texto):
    return {
        raiz_palabra(palabra)
        for palabra in normalizar(texto).split()
        if len(palabra) >= 4
        and palabra not in VACIAS
    }


# ==========================================
# DN-46 - CONCORDANCIA DE TITULOS
# ==========================================

def reparar_concordancia(texto):
    """Corrige solo concordancias evidentes, sin inventar hechos científicos."""
    inicio = "¿" if texto.startswith("¿") else ""
    cuerpo = texto[1:] if inicio else texto
    reglas = (
        (r"^Cómo funciona(?=\s+(?:los|las)\b)", "Cómo funcionan"),
        (r"^Cómo funcionan(?=\s+(?:el|la)\b)", "Cómo funciona"),
        (r"^Cómo se estudia(?=\s+(?:los|las)\b)", "Cómo se estudian"),
        (r"^Cómo se estudian(?=\s+(?:el|la)\b)", "Cómo se estudia"),
        (r"^Cómo se forma(?=\s+(?:los|las)\b)", "Cómo se forman"),
        (r"^Cómo se forman(?=\s+(?:el|la)\b)", "Cómo se forma"),
        (r"^Qué tiene de sorprendente(?=\s+(?:los|las)\b)",
         "Qué tienen de sorprendente"),
        (r"^Qué tienen de sorprendente(?=\s+(?:el|la)\b)",
         "Qué tiene de sorprendente"),
    )
    for patron, reemplazo in reglas:
        cuerpo = re.sub(patron, reemplazo, cuerpo, count=1, flags=re.I)
    return inicio + cuerpo


# ==========================================
# TITULO DE RESPALDO
# ==========================================

def respaldar_tema(tema):
    """Convertir un tema en un título sin inventar afirmaciones."""

    texto = re.sub(
        r"\s+", " ", tema
    ).strip(" ¿?!.\t\n")

    if not texto:
        return ""

    texto = reparar_concordancia(texto)
    comienzo = normalizar(texto).split(" ", 1)[0]

    if comienzo in {
        "como", "que", "por", "cual",
        "cuando", "donde"
    }:
        return (
            "¿"
            + texto[0].upper()
            + texto[1:]
            + "?"
        )

    return texto[0].upper() + texto[1:]


# ==========================================
# AUDITORIA EDITORIAL
# ==========================================

def evaluar(titulo, tema, guion):
    """Devuelve puntuación y motivo de la evaluación."""

    if not isinstance(titulo, str) or titulo != limpiar(titulo):
        return None, "formato no limpio"

    if not 16 <= len(titulo) <= 70:
        return None, "longitud fuera de 16-70 caracteres"

    if any(
        x in titulo
        for x in (
            "\n", "<", ">", "{", "}",
            "#", "*"
        )
    ):
        return None, "contiene marcas o formato interno"

    if titulo.endswith(("...", "…", ":", ",")):
        return None, "final incompleto"

    if (
        titulo.count("¿") != titulo.count("?")
        or titulo.count("¡") != titulo.count("!")
    ):
        return None, "puntuación desequilibrada"

    if "¿" in titulo and (
        not titulo.startswith("¿")
        or not titulo.endswith("?")
    ):
        return None, "interrogación mal colocada"

    normal = normalizar(titulo)

    if reparar_concordancia(titulo) != titulo:
        return None, "concordancia gramatical incorrecta"

    if any(x in normal for x in ENGANOS):
        return None, "fórmula engañosa"

    tema_conceptos = conceptos(tema)
    titulo_conceptos = conceptos(titulo)
    respaldo = conceptos(tema + " " + guion)

    if tema_conceptos and not (
        titulo_conceptos & tema_conceptos
    ):
        return None, "no menciona el concepto principal del tema"

    # Evitar números que no aparezcan
    # en el tema o en el guion.

    numeros_fuente = set(
        re.findall(
            r"\b\d+(?:[.,]\d+)?\b",
            tema + " " + guion
        )
    )

    numeros_titulo = set(
        re.findall(
            r"\b\d+(?:[.,]\d+)?\b",
            titulo
        )
    )

    if not numeros_titulo.issubset(numeros_fuente):
        return None, "introduce una cifra no documentada"

    # Evitar conceptos nuevos que no
    # estén respaldados por el contenido.

    extras = titulo_conceptos - respaldo

    if extras:
        return (
            None,
            "términos no respaldados por el guion: "
            + ", ".join(sorted(extras))
        )

    # ======================================
    # PUNTUACION EDITORIAL
    # ======================================

    puntuacion = 10.0

    puntuacion -= abs(
        len(titulo) - 47
    ) * 0.055

    puntuacion += min(
        3,
        len(titulo_conceptos & tema_conceptos)
    ) * 0.6

    if titulo.startswith("¿"):
        puntuacion += 0.3

    if normal.startswith((
        "por que ",
        "que pasaria si ",
        "que ocurre si ",
        "que sucede si "
    )):
        puntuacion += 1.1

    if any(
        normal.startswith(x)
        for x in GENERICOS
    ):
        puntuacion -= 1.8

    if ":" in titulo:
        puntuacion -= 0.4

    if len(titulo.split()) > 12:
        puntuacion -= 0.6

    return round(puntuacion, 3), "apto"


# ==========================================
# SELECCIONAR EL MEJOR TITULO
# ==========================================

def seleccionar(tema, guion, actual, candidatos):

    opciones = [actual]

    if isinstance(candidatos, list):
        opciones.extend(candidatos[:3])

    opciones.append(
        respaldar_tema(tema)
    )

    auditadas = []
    validas = []
    vistas = set()

    for propuesta in opciones:

        if not isinstance(propuesta, str):
            continue

        titulo = limpiar(propuesta)
        clave = normalizar(titulo)

        if clave in vistas:
            continue

        vistas.add(clave)

        nota, motivo = evaluar(
            titulo,
            tema,
            guion
        )

        auditadas.append({
            "titulo": titulo,
            "puntuacion": nota,
            "motivo": motivo
        })

        if nota is not None:
            validas.append(
                (nota, titulo)
            )

    nota_actual, _ = evaluar(
        actual,
        tema,
        guion
    )

    if not validas:
        raise ValueError(
            "DN-37.3: no existe ningún título seguro; "
            "no se modifica nada"
        )

    mejor_nota, mejor = max(
        validas,
        key=lambda x: x[0]
    )

    # No cambiar un título correcto
    # salvo que haya una mejora clara.

    if (
        nota_actual is not None
        and mejor_nota < nota_actual + 1.25
    ):
        mejor = actual
        razon = "conservar_titulo_validado"

    else:
        razon = "alternativa_editorial_mas_clara"

    return mejor, razon, auditadas


# ==========================================
# ESCRIBIR ARCHIVOS
# ==========================================

def escribir_atomico(ruta, texto):

    temporal = ruta.with_name(
        ruta.name + ".dn373.tmp"
    )

    temporal.write_text(
        texto,
        encoding="utf-8"
    )

    os.replace(
        temporal,
        ruta
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def ejecutar():

    p = argparse.ArgumentParser(
        description=__doc__
    )

    p.add_argument(
        "--canal",
        choices=["dato_nebular"],
        required=True
    )

    p.add_argument(
        "--autoprueba",
        action="store_true"
    )

    args = p.parse_args()

    # ======================================
    # AUTOPRUEBA SIN GENERACION
    # ======================================

    if args.autoprueba:

        tema = "Por qué flotan los barcos"

        guion = (
            "Los barcos flotan por el empuje del agua. "
            "La densidad media y el volumen explican "
            "su flotación."
        )

        elegido, _, _ = seleccionar(
            tema,
            guion,
            "¿Por qué flotan los barcos?",
            [
                "¡Nadie te cuenta el secreto del barco!",
                "5 secretos sobre barcos"
            ]
        )

        assert elegido == "¿Por qué flotan los barcos?"

        assert evaluar(
            "100 razones para creerlo",
            tema,
            guion
        )[0] is None

        assert evaluar(
            "Cómo funcionan las estrellas",
            tema,
            guion
        )[0] is None

        assert evaluar(
            "La NASA ha confirmado por qué flotan los barcos",
            tema,
            guion
        )[0] is None

        print(
            "DN-37.3: autoprueba superada, "
            "sin generar ni publicar"
        )

        return

    # ======================================
    # ARCHIVOS DE DATO NEBULAR
    # ======================================

    ruta_tema = GUIONES / "tema_actual.txt"
    ruta_guion = GUIONES / "guion.txt"
    ruta_titulo = GUIONES / "titulo.txt"

    ruta_informe = (
        GUIONES / "informe_presentacion.json"
    )

    for ruta in (
        ruta_tema,
        ruta_guion,
        ruta_titulo,
        ruta_informe
    ):

        if not ruta.is_file():
            raise FileNotFoundError(
                f"DN-37.3: falta {ruta.relative_to(RAIZ)}"
            )

    tema = ruta_tema.read_text(
        encoding="utf-8"
    ).strip()

    guion = ruta_guion.read_text(
        encoding="utf-8"
    ).strip()

    actual = ruta_titulo.read_text(
        encoding="utf-8"
    ).strip()

    informe = json.loads(
        ruta_informe.read_text(
            encoding="utf-8"
        )
    )

    # ======================================
    # COMPROBAR COHERENCIA
    # ======================================

    if (
        informe.get("tema") != tema
        or informe.get("titulo") != actual
    ):
        raise ValueError(
            "DN-37.3: el informe no coincide "
            "con el tema o título actual"
        )

    if informe.get("mejora_titulo_dn373"):

        print(
            "DN-37.3: ya aplicado. "
            "No se vuelve a modificar el título."
        )

        return

    # ======================================
    # ELEGIR TITULO
    # ======================================

    elegido, razon, auditadas = seleccionar(
        tema,
        guion,
        actual,
        informe.get("candidatos_ia", [])
    )

    informe["titulo"] = elegido

    informe["mejora_titulo_dn373"] = {
        "titulo_anterior": actual,
        "titulo_final": elegido,
        "decision": razon,
        "candidatos_revisados": auditadas,
        "llamadas_ia_adicionales": 0
    }

    # ======================================
    # GUARDAR RESULTADOS
    # ======================================

    escribir_atomico(
        ruta_informe,
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n"
    )

    if elegido != actual:

        escribir_atomico(
            ruta_titulo,
            elegido + "\n"
        )

    print(
        f"DN-37.3: {razon}\n"
        f"Título: {elegido}"
    )


if __name__ == "__main__":
    ejecutar()
