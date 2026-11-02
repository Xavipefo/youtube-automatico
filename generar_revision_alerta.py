#!/usr/bin/env python3
# =====================================================
# AB-34.7 - INFORME DE REVISION DE CADA SHORT
# Canal: Alerta Binaria
# No publica ni modifica los videos.
# =====================================================

import argparse
import base64
import html
import json

from datetime import datetime, timezone
from pathlib import Path
from string import Template


# =====================================================
# CONFIGURACION
# =====================================================

BASE = Path(__file__).resolve().parent

GUIONES = BASE / "guiones"
VIDEOS = BASE / "videos"

DESTINO = VIDEOS / "revision_alerta.html"

AUDITORIAS = (
    (
        "Editorial",
        GUIONES / "informe_editorial_alerta.json",
        "apto_editorialmente",
    ),
    (
        "Presentación",
        VIDEOS / "auditoria_presentacion_alerta.json",
        "apto_presentacion",
    ),
    (
        "Técnica",
        VIDEOS / "control_calidad_alerta.json",
        "apto_tecnicamente",
    ),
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
        return "[Archivo no disponible]"


def leer_informe(ruta):

    try:
        datos = json.loads(
            ruta.read_text(
                encoding="utf-8"
            )
        )

        return (
            datos
            if isinstance(datos, dict)
            else {}
        )

    except (OSError, ValueError, UnicodeError):
        return {}


# =====================================================
# PROTEGER CONTENIDO HTML
# =====================================================

def seguro(texto):
    return html.escape(
        str(texto),
        quote=True
    )


def escapar_parrafos(texto):

    return seguro(texto).replace(
        "\n",
        "<br>\n"
    )


# =====================================================
# RESULTADOS DE AUDITORIAS
# =====================================================

def tarjeta_auditoria(
    nombre,
    ruta,
    esperado
):

    datos = leer_informe(ruta)

    estado = datos.get(
        "estado",
        "no_disponible"
    )

    errores = datos.get(
        "errores",
        []
    )

    if not isinstance(errores, list):
        errores = [str(errores)]

    aprobada = (
        datos.get("canal") == "alerta_binaria"
        and estado == esperado
        and not errores
    )

    clase = (
        "correcto"
        if aprobada
        else "pendiente"
    )

    etiqueta = (
        "APROBADA"
        if aprobada
        else "NO APROBADA / SIN INFORME"
    )

    if aprobada:
        detalle = "Sin errores declarados."

    elif errores:
        detalle = "<br>".join(
            seguro(error)
            for error in errores
        )

    else:
        detalle = (
            "Estado: " + seguro(estado)
        )

    return (
        f'<article class="tarjeta {clase}">'
        f'<h3>{seguro(nombre)}</h3>'
        f'<p><strong>{etiqueta}</strong></p>'
        f'<p>{detalle}</p>'
        '</article>'
    )


# =====================================================
# GENERAR INFORME
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=["alerta_binaria"],
        required=True
    )

    parser.parse_args()

    # ======================================
    # LEER CONTENIDO
    # ======================================

    tema = leer_texto(
        GUIONES / "tema_actual.txt"
    )

    titulo = leer_texto(
        GUIONES / "titulo.txt"
    )

    descripcion = leer_texto(
        GUIONES / "descripcion.txt"
    )

    guion = leer_texto(
        GUIONES / "guion.txt"
    )

    # ======================================
    # PREPARAR MINIATURA
    # ======================================

    ruta_imagen = (
        VIDEOS / "miniatura.jpg"
    )

    imagen = ""

    if (
        ruta_imagen.is_file()
        and ruta_imagen.stat().st_size
    ):

        imagen = (
            "data:image/jpeg;base64,"
            + base64.b64encode(
                ruta_imagen.read_bytes()
            ).decode("ascii")
        )

    if imagen:

        vista_miniatura = (
            '<img class="portada" src="'
            + imagen
            + '" alt="Miniatura generada">'
        )

    else:

        vista_miniatura = (
            '<p class="aviso">'
            'Miniatura no disponible.'
            '</p>'
        )

    # ======================================
    # PREPARAR REPRODUCTOR
    # ======================================

    ruta_video = (
        VIDEOS / "short.mp4"
    )

    if (
        ruta_video.is_file()
        and ruta_video.stat().st_size
    ):

        vista_video = (
            '<video controls playsinline '
            'preload="metadata" src="short.mp4">'
            'Tu navegador no puede reproducir '
            'este vídeo. '
            '<a href="short.mp4">Abrir el MP4</a>.'
            '</video>'
        )

    else:

        vista_video = (
            '<p class="aviso">'
            'Vídeo no disponible.'
            '</p>'
        )

    # ======================================
    # CREAR TARJETAS DE AUDITORIA
    # ======================================

    tarjetas = "\n".join(
        tarjeta_auditoria(
            nombre,
            ruta,
            esperado
        )
        for nombre, ruta, esperado in AUDITORIAS
    )

    # ======================================
    # PLANTILLA HTML
    # ======================================

    plantilla = Template("""
<!doctype html>
<html lang="es">

<head>

<meta charset="utf-8">

<meta name="viewport"
content="width=device-width, initial-scale=1">

<title>Revisión del Short - Alerta Binaria</title>

<style>

:root {
    color-scheme: dark;
}

body {
    margin: 0;
    font: 16px/1.6 system-ui, sans-serif;
    background: #0a1521;
    color: #f2f8fa;
}

main {
    max-width: 1100px;
    margin: auto;
    padding: 28px 18px 56px;
}

h1 {
    color: #68f7b3;
    line-height: 1.2;
}

h2 {
    color: #b2f2e1;
    margin-top: 0;
}

.sub {
    color: #b7c9d4;
}

.aviso {
    padding: 14px 18px;
    border-radius: 12px;
    color: #ffe1a3;
    background: #382a12;
    border: 1px solid #8f6c35;
}

.grid {
    display: grid;
    grid-template-columns:
        repeat(2, minmax(0, 1fr));
    gap: 18px;
    align-items: start;
}

.panel,
.tarjeta {
    background: #142634;
    border: 1px solid #294653;
    border-radius: 16px;
    padding: 18px;
    margin: 16px 0;
}

video,
.portada {
    display: block;
    max-width: 100%;
    width: 100%;
    max-height: 560px;
    object-fit: contain;
    border-radius: 9px;
    background: #040a11;
}

.auditorias {
    display: grid;
    grid-template-columns:
        repeat(3, minmax(0, 1fr));
    gap: 12px;
}

.tarjeta {
    margin: 0;
}

.correcto {
    border-color: #27845d;
}

.pendiente {
    border-color: #aa7838;
}

.texto {
    overflow-wrap: anywhere;
    white-space: normal;
}

summary {
    cursor: pointer;
    font-weight: 700;
}

a {
    color: #68f7b3;
}

@media (max-width: 760px) {

    .grid,
    .auditorias {
        grid-template-columns: 1fr;
    }

}

</style>

</head>

<body>

<main>

<h1>
Alerta Binaria - Revisión del Short
</h1>

<p class="sub">
Generado: $fecha
</p>

<p class="aviso">
<strong>PENDIENTE DE REVISIÓN HUMANA.</strong>
Las auditorías automáticas no garantizan
la precisión del guion, la legibilidad
visual, la calidad de la voz ni que la
portada aparezca en YouTube Shorts.
</p>

<section class="panel">

<h2>Tema y título</h2>

<p>
<strong>Tema:</strong> $tema
</p>

<p>
<strong>Título:</strong> $titulo
</p>

</section>

<section class="grid">

<div class="panel">

<h2>Vídeo generado</h2>

$video

<p class="sub">
Para reproducirlo, mantén este archivo
HTML junto a short.mp4.
</p>

</div>

<div class="panel">

<h2>Miniatura</h2>

$miniatura

</div>

</section>

<section class="panel">

<h2>Resultados automáticos</h2>

<div class="auditorias">
$auditorias
</div>

</section>

<section class="panel">

<h2>Descripción definitiva</h2>

<div class="texto">
$descripcion
</div>

</section>

<details class="panel" open>

<summary>Guion completo</summary>

<p class="texto">
$guion
</p>

</details>

<p class="sub">
Este documento no publica el vídeo
ni modifica los archivos originales.
</p>

</main>

</body>

</html>
""")

    # ======================================
    # RELLENAR PLANTILLA
    # ======================================

    contenido = plantilla.substitute(

        fecha=seguro(
            datetime.now(
                timezone.utc
            ).strftime(
                "%Y-%m-%d %H:%M UTC"
            )
        ),

        tema=seguro(
            tema
        ),

        titulo=seguro(
            titulo
        ),

        descripcion=escapar_parrafos(
            descripcion
        ),

        guion=escapar_parrafos(
            guion
        ),

        video=vista_video,

        miniatura=vista_miniatura,

        auditorias=tarjetas,

    )

    # ======================================
    # GUARDAR HTML
    # ======================================

    DESTINO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    DESTINO.write_text(
        contenido,
        encoding="utf-8"
    )

    # ======================================
    # CONFIRMACION
    # ======================================

    print(
        "AB-34.7: ficha de revisión "
        "generada en",
        DESTINO
    )

    print(
        "Revisión humana: pendiente"
    )


if __name__ == "__main__":
    main()
