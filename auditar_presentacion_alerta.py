#!/usr/bin/env python3
# =====================================================
# AB-34.6 - AUDITORIA DE TITULOS Y MINIATURAS
# Canal: Alerta Binaria
# Sin APIs de pago
# =====================================================

import argparse
import json
import re
import unicodedata

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageStat

from optimizar_presentacion_alerta import concepto_y_titulo


# =====================================================
# CONFIGURACION
# =====================================================

RAIZ = Path(__file__).resolve().parent

GUIONES = RAIZ / "guiones"
VIDEOS = RAIZ / "videos"

CARPETA_CANAL = (
    RAIZ / "canales" / "alerta_binaria"
)

INFORME_SALIDA = (
    VIDEOS / "auditoria_presentacion_alerta.json"
)

VACIAS = {
    "como", "que", "por", "porque", "para",
    "con", "sin", "sobre", "entre",
    "desde", "hasta", "este", "esta",
    "estos", "estas", "unos", "unas",
    "una", "uno", "del", "los", "las",
    "les", "sus", "tus", "mis", "al",
    "el", "la", "de", "en", "se", "si",
    "su", "un", "y", "o", "a", "e",
    "es", "son", "ser", "hacer",
    "puede", "pueden", "tiene", "tienen",
    "debes", "antes", "despues",
    "riesgos", "riesgo", "alerta",
    "seguridad", "proteger", "datos",
    "digital", "evitar",
}


# =====================================================
# NORMALIZAR TEXTOS
# =====================================================

def normalizar(texto):

    sin_acentos = "".join(
        letra
        for letra in unicodedata.normalize(
            "NFKD",
            texto.casefold()
        )
        if not unicodedata.combining(letra)
    )

    return re.sub(
        r"\s+",
        " ",
        sin_acentos
    ).strip()


def palabras_importantes(texto):

    return {
        palabra
        for palabra in re.findall(
            r"[a-z0-9]+",
            normalizar(texto)
        )
        if (
            len(palabra) >= 3
            and palabra not in VACIAS
        )
    }


# =====================================================
# LEER ARCHIVOS
# =====================================================

def leer_texto(ruta, errores):

    if (
        not ruta.is_file()
        or ruta.stat().st_size == 0
    ):

        errores.append(
            f"Falta el archivo: {ruta.relative_to(RAIZ)}"
        )

        return ""

    return ruta.read_text(
        encoding="utf-8"
    ).strip()


def leer_json(ruta, errores):

    texto = leer_texto(
        ruta,
        errores
    )

    if not texto:
        return {}

    try:

        datos = json.loads(
            texto
        )

        if not isinstance(datos, dict):

            raise ValueError(
                "El JSON debe contener un objeto"
            )

        return datos

    except (ValueError, TypeError) as error:

        errores.append(
            f"JSON invalido en {ruta.name}: {error}"
        )

        return {}


# =====================================================
# DETECTAR TITULOS REPETIDOS
# =====================================================

def comprobar_otros_temas(
    tema,
    titulo,
    errores
):

    titulos = defaultdict(set)

    for nombre in (
        "temas.json",
        "temas_revisados.json"
    ):

        ruta = CARPETA_CANAL / nombre

        if not ruta.is_file():

            errores.append(
                f"Falta la lista: {nombre}"
            )

            continue

        try:

            temas = json.loads(
                ruta.read_text(
                    encoding="utf-8"
                )
            )

        except (OSError, ValueError) as error:

            errores.append(
                f"No se pudo leer {nombre}: {error}"
            )

            continue

        if not isinstance(temas, list):

            errores.append(
                f"{nombre} debe contener una lista"
            )

            continue

        for otro_tema in temas:

            if (
                not isinstance(otro_tema, str)
                or not otro_tema.strip()
            ):
                continue

            titulo_generado, _, _ = (
                concepto_y_titulo(
                    otro_tema
                )
            )

            if (
                normalizar(titulo_generado)
                == normalizar(titulo)
            ):

                titulos[
                    normalizar(titulo)
                ].add(
                    normalizar(otro_tema)
                )

    distintos = (
        titulos[normalizar(titulo)]
        - {normalizar(tema)}
    )

    if distintos:

        ejemplo = sorted(
            distintos
        )[0]

        errores.append(
            "El titulo puede repetirse para "
            "otro tema diferente: " + ejemplo
        )


# =====================================================
# COMPROBAR MINIATURA
# =====================================================

def comprobar_miniatura(
    ruta,
    errores
):

    if (
        not ruta.is_file()
        or ruta.stat().st_size == 0
    ):

        errores.append(
            "No existe videos/miniatura.jpg"
        )

        return

    try:

        with Image.open(ruta) as imagen:

            if imagen.format != "JPEG":

                errores.append(
                    "La miniatura debe ser JPEG"
                )

            if imagen.size != (1080, 1920):

                errores.append(
                    "Resolucion incorrecta: "
                    "debe ser 1080 x 1920"
                )

            # Comprobar que la zona principal
            # no sea visualmente uniforme.

            region = imagen.convert(
                "L"
            ).crop(
                (120, 980, 960, 1460)
            )

            desviacion = ImageStat.Stat(
                region
            ).stddev[0]

            if desviacion < 10:

                errores.append(
                    "La zona principal de la "
                    "miniatura parece vacia"
                )

            imagen.verify()

    except (OSError, ValueError) as error:

        errores.append(
            "No se puede abrir la miniatura: "
            + str(error)
        )


# =====================================================
# AUDITORIA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=("alerta_binaria",),
        required=True
    )

    args = parser.parse_args()

    errores = []

    # ======================================
    # LEER TEMA Y TITULO
    # ======================================

    tema = leer_texto(
        GUIONES / "tema_actual.txt",
        errores
    )

    titulo = leer_texto(
        GUIONES / "titulo.txt",
        errores
    )

    informe = leer_json(
        VIDEOS / "informe_miniatura_alerta.json",
        errores
    )

    # ======================================
    # COMPROBAR IDENTIDAD DEL CANAL
    # ======================================

    if informe.get("canal") != args.canal:

        errores.append(
            "El informe pertenece a otro canal"
        )

    # ======================================
    # VERIFICAR OPTIMIZACION ANTERIOR
    # ======================================

    if informe.get("fase") != "AB-34.5":

        errores.append(
            "La optimizacion AB-34.5 "
            "no esta confirmada"
        )

    if informe.get("tema") != tema:

        errores.append(
            "El tema no coincide con el informe"
        )

    if informe.get("titulo") != titulo:

        errores.append(
            "El titulo no coincide con el informe"
        )

    if informe.get(
        "criterio"
    ) != "tema_especifico_ab_34_5":

        errores.append(
            "Falta el criterio de "
            "presentacion especifica"
        )

    # ======================================
    # VERIFICAR LONGITUD DEL TITULO
    # ======================================

    if (
        not 15 <= len(titulo) <= 100
        or "\n" in titulo
    ):

        errores.append(
            "Titulo vacio, demasiado corto "
            "o demasiado largo"
        )

    if re.search(
        r"[\x00-\x1f]",
        titulo
    ):

        errores.append(
            "El titulo contiene "
            "caracteres de control"
        )

    # ======================================
    # EVITAR INSTRUCCIONES INTERNAS
    # ======================================

    textos_prohibidos = (
        "loading model",
        "titulo_final",
        "instrucciones:",
        "introduccion:",
        "llama.cpp",
        "aqui tienes",
        "guion:",
    )

    if any(
        texto in normalizar(titulo)
        for texto in textos_prohibidos
    ):

        errores.append(
            "El titulo contiene "
            "instrucciones internas"
        )

    # ======================================
    # COMPROBAR COHERENCIA DEL TITULO
    # ======================================

    if tema:

        titulo_esperado, _, _ = (
            concepto_y_titulo(
                tema
            )
        )

        if titulo != titulo_esperado:

            errores.append(
                "El titulo no corresponde "
                "a la regla del tema"
            )

    # ======================================
    # COMPROBAR COHERENCIA DE MINIATURA
    # ======================================

    tema_clave = palabras_importantes(
        tema
    )

    titulo_clave = palabras_importantes(
        titulo
    )

    portada = str(
        informe.get(
            "miniatura_principal"
        ) or ""
    ).strip()

    portada_clave = palabras_importantes(
        portada
    )

    if not portada:

        errores.append(
            "Falta el texto principal "
            "de la miniatura"
        )

    if (
        tema_clave
        and not (
            tema_clave & titulo_clave
        )
    ):

        errores.append(
            "El titulo no contiene "
            "conceptos concretos del tema"
        )

    if (
        tema_clave
        and not (
            tema_clave & portada_clave
        )
    ):

        errores.append(
            "La miniatura no contiene "
            "conceptos concretos del tema"
        )

    # ======================================
    # COMPROBAR TITULOS DUPLICADOS
    # ======================================

    comprobar_otros_temas(
        tema,
        titulo,
        errores
    )

    # ======================================
    # COMPROBAR ARCHIVO DE MINIATURA
    # ======================================

    comprobar_miniatura(
        VIDEOS / "miniatura.jpg",
        errores
    )

    # ======================================
    # GENERAR RESULTADO
    # ======================================

    resultado = {
        "canal": args.canal,
        "fase": "AB-34.6",
        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "tema": tema,
        "titulo": titulo,
        "miniatura_principal": portada,
        "estado": (
            "apto_presentacion"
            if not errores
            else "rechazado"
        ),
        "errores": errores,
        "nota": (
            "Auditoria automatica: "
            "no sustituye una revision visual humana."
        )
    }

    # ======================================
    # GUARDAR INFORME
    # ======================================

    INFORME_SALIDA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    INFORME_SALIDA.write_text(
        json.dumps(
            resultado,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    # ======================================
    # MOSTRAR RESULTADOS
    # ======================================

    print(
        "AB-34.6:",
        resultado["estado"]
    )

    print(
        "Tema:",
        tema
    )

    print(
        "Titulo:",
        titulo
    )

    if errores:

        for error in errores:

            print(
                "ERROR:",
                error
            )

        raise SystemExit(1)

    print(
        "Informe guardado:",
        INFORME_SALIDA
    )


if __name__ == "__main__":
    main()
