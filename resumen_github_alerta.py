#!/usr/bin/env python3
# =====================================================
# AB-34.8 - RESUMEN DE CALIDAD EN GITHUB ACTIONS
# Canal: Alerta Binaria
# No publica ni modifica videos
# =====================================================

import argparse
import html
import json
import os
import re

from pathlib import Path


# =====================================================
# CONFIGURACION
# =====================================================

RAIZ = Path(__file__).resolve().parent

AUDITORIAS = (
    (
        "Guion",
        "guiones/informe_editorial_alerta.json",
        "apto_editorialmente"
    ),
    (
        "Titulo y miniatura",
        "videos/auditoria_presentacion_alerta.json",
        "apto_presentacion"
    ),
    (
        "Video",
        "videos/control_calidad_alerta.json",
        "apto_tecnicamente"
    ),
)

ARCHIVOS = (
    "guiones/tema_actual.txt",
    "guiones/titulo.txt",
    "guiones/descripcion.txt",
    "guiones/guion.txt",
    "videos/short.mp4",
    "videos/miniatura.jpg",
    "videos/revision_alerta.html",
    "videos/auditoria_presentacion_alerta.json",
)


# =====================================================
# LEER ARCHIVOS
# =====================================================

def leer_texto(ruta):

    try:
        return ruta.read_text(
            encoding="utf-8"
        ).strip()

    except (OSError, UnicodeError):
        return ""


def leer_json(ruta):

    texto = leer_texto(ruta)

    try:
        datos = json.loads(texto)

        if isinstance(datos, dict):
            return datos

        return {}

    except (ValueError, TypeError):
        return {}


# =====================================================
# PROTEGER TEXTOS
# =====================================================

def seguro(texto, limite=220):

    limpio = re.sub(
        r"\s+",
        " ",
        str(texto or "")
    ).strip()

    if len(limpio) > limite:
        limpio = limpio[:limite - 1] + "…"

    return html.escape(
        limpio,
        quote=True
    ).replace("|", "\\|")


# =====================================================
# COMPROBAR AUDITORIAS
# =====================================================

def estado_auditoria(
    nombre,
    ruta,
    esperado
):

    datos = leer_json(
        RAIZ / ruta
    )

    if not datos:

        return (
            f"| {nombre} | "
            "⚪ Sin informe | — |"
        )

    errores = datos.get(
        "errores",
        []
    )

    if not isinstance(errores, list):
        errores = [str(errores)]

    valido = (
        datos.get("canal") == "alerta_binaria"
        and datos.get("estado") == esperado
        and not errores
    )

    if valido:
        estado = "✅ Aprobada"
    else:
        estado = "❌ No aprobada"

    if errores:

        detalle = "; ".join(
            seguro(error, 100)
            for error in errores[:3]
        )

    else:

        detalle = seguro(
            datos.get(
                "estado",
                "Desconocido"
            )
        )

    return (
        f"| {nombre} | "
        f"{estado} | {detalle} |"
    )


# =====================================================
# VERIFICAR RESULTADO DE YOUTUBE
# =====================================================

def estado_youtube():

    datos = leer_json(
        RAIZ / "guiones/youtube_resultado.json"
    )

    if not datos:

        return (
            "⏸️ No hay subida confirmada "
            "en los archivos disponibles."
        )

    privado_confirmado = (
        datos.get("canal") == "alerta_binaria"
        and datos.get("subido") is True
        and datos.get(
            "privacidad_verificada"
        ) is True
        and str(
            datos.get(
                "privacidad_real",
                ""
            )
        ).lower() == "private"
        and bool(datos.get("video_id"))
    )

    if privado_confirmado:

        video_id = seguro(
            datos["video_id"],
            100
        )

        return (
            "✅ Subida a YouTube confirmada "
            "como **privada**. "
            f"ID: `{video_id}`"
        )

    return (
        "⚠️ Existe un resultado de YouTube, "
        "pero no permite confirmar que el "
        "video este subido y privado. "
        "Revisa los registros."
    )


# =====================================================
# ENLACE A GITHUB ACTIONS
# =====================================================

def enlace_ejecucion():

    servidor = os.environ.get(
        "GITHUB_SERVER_URL",
        "https://github.com"
    ).rstrip("/")

    repositorio = os.environ.get(
        "GITHUB_REPOSITORY",
        ""
    )

    ejecucion = os.environ.get(
        "GITHUB_RUN_ID",
        ""
    )

    repositorio_valido = re.fullmatch(
        r"[\w.-]+/[\w.-]+",
        repositorio
    )

    if not (
        repositorio_valido
        and ejecucion.isdigit()
    ):
        return ""

    enlace = (
        f"{servidor}/{repositorio}"
        f"/actions/runs/{ejecucion}"
    )

    return (
        "[Abrir ejecucion y descargar "
        f"artefactos]({enlace})"
    )


# =====================================================
# GENERAR RESUMEN
# =====================================================

def construir_resumen():

    tema = leer_texto(
        RAIZ / "guiones/tema_actual.txt"
    )

    titulo = leer_texto(
        RAIZ / "guiones/titulo.txt"
    )

    partes = [
        "# 🛡️ Alerta Binaria — Resumen de ejecución",
        "",
        "> Informe automatico. "
        "Revision humana pendiente.",
        "",
        f"**Tema:** {seguro(tema) or 'No disponible'}  ",
        f"**Titulo:** {seguro(titulo) or 'No disponible'}",
        "",
        "## Auditorias",
        "",
        "| Comprobacion | Resultado | Detalle |",
        "|---|---|---|",
    ]

    # ======================================
    # RESULTADOS DE AUDITORIAS
    # ======================================

    for nombre, ruta, esperado in AUDITORIAS:

        partes.append(
            estado_auditoria(
                nombre,
                ruta,
                esperado
            )
        )

    # ======================================
    # RESULTADO DE PUBLICACION
    # ======================================

    partes.extend([
        "",
        "## Estado de YouTube",
        "",
        estado_youtube(),
        "",
        "## Archivos generados",
        "",
    ])

    # ======================================
    # LISTADO DE ARCHIVOS
    # ======================================

    for nombre in ARCHIVOS:

        ruta = RAIZ / nombre

        existe = (
            ruta.is_file()
            and ruta.stat().st_size > 0
        )

        icono = (
            "✅"
            if existe
            else "⚪"
        )

        partes.append(
            f"- {icono} `{nombre}`"
        )

    # ======================================
    # ARCHIVOS DESCARGABLES
    # ======================================

    partes.extend([
        "",
        "**Paquete de revision:** "
        "`alerta-binaria-video`",
        "",
        "Contiene `videos/revision_alerta.html` "
        "cuando se ha podido generar.",
        "",
    ])

    enlace = enlace_ejecucion()

    if enlace:

        partes.append(enlace)
        partes.append("")

    partes.append(
        "**Importante:** descarga y descomprime "
        "el ZIP antes de abrir "
        "`videos/revision_alerta.html` "
        "para que encuentre `short.mp4`."
    )

    return "\n".join(partes) + "\n"


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    analizador = argparse.ArgumentParser()

    analizador.add_argument(
        "--canal",
        choices=["alerta_binaria"],
        required=True
    )

    analizador.parse_args()

    # ======================================
    # CREAR RESUMEN
    # ======================================

    resumen = construir_resumen()

    # ======================================
    # DETECTAR ENTORNO GITHUB
    # ======================================

    destino = os.environ.get(
        "GITHUB_STEP_SUMMARY",
        ""
    )

    if destino:

        with open(
            destino,
            "a",
            encoding="utf-8"
        ) as archivo:

            archivo.write(resumen)

        print(
            "AB-34.8: resumen añadido "
            "a GitHub Actions."
        )

    else:

        print(resumen)

        print(
            "AB-34.8: fuera de GitHub Actions. "
            "Resumen mostrado en consola."
        )


if __name__ == "__main__":
    main()
