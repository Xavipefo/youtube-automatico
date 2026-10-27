"""Puerta de calidad para Shorts antes de subirlos a YouTube.

Se ejecuta sin conexión a Analytics y no publica ni altera el vídeo.
Se activa exclusivamente para Dato Nebular.
"""

import argparse
import json
import re
import subprocess
import wave

from datetime import datetime, timezone
from pathlib import Path


BASE = Path(__file__).resolve().parent
DIR = BASE / "guiones"
RESULTADO = DIR / "control_calidad_short.json"


# ==========================================
# LEER ARCHIVOS
# ==========================================

def leer(nombre):

    ruta = DIR / nombre

    if not ruta.is_file():
        raise ValueError(
            f"No se encuentra {ruta.relative_to(BASE)}"
        )

    texto = ruta.read_text(
        encoding="utf-8"
    ).strip()

    if not texto:
        raise ValueError(
            f"Archivo vacío: {ruta.relative_to(BASE)}"
        )

    return texto


# ==========================================
# ANALIZAR CALIDAD DEL VIDEO
# ==========================================

def analizar_video(ruta):

    if (
        not ruta.is_file()
        or ruta.stat().st_size < 200_000
    ):
        raise ValueError(
            "El MP4 no existe o parece incompleto"
        )

    comando = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate",
        "-of", "json",
        str(ruta),
    ]

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        timeout=40,
        check=False
    )

    if resultado.returncode:
        raise ValueError(
            "ffprobe no pudo inspeccionar el MP4: "
            + resultado.stderr[-300:]
        )

    datos = json.loads(
        resultado.stdout
    )

    pistas = datos.get(
        "streams", []
    )

    video = next(
        (
            x for x in pistas
            if x.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            x for x in pistas
            if x.get("codec_type") == "audio"
        ),
        None
    )

    if not video or not audio:
        raise ValueError(
            "El MP4 debe contener vídeo y audio"
        )

    return {
        "duracion": float(
            datos["format"]["duration"]
        ),
        "ancho": int(
            video.get("width", 0)
        ),
        "alto": int(
            video.get("height", 0)
        ),
        "codec_video": video.get(
            "codec_name"
        ),
        "codec_audio": audio.get(
            "codec_name"
        )
    }


# ==========================================
# AÑADIR CREDITOS DE IMAGENES
# ==========================================

def agregar_atribuciones(
    descripcion,
    avisos,
    errores
):

    archivo = (
        BASE / "videos" / "creditos.txt"
    )

    if not archivo.is_file():
        avisos.append(
            "No hay archivo de créditos visuales"
        )
        return descripcion

    bruto = archivo.read_text(
        encoding="utf-8"
    ).strip()

    if (
        not bruto
        or "Sin imágenes externas" in bruto
    ):
        return descripcion

    MARCADOR = (
        "Créditos de imágenes "
        "(Wikimedia Commons):"
    )

    if MARCADOR in descripcion:
        return descripcion

    entradas = []

    for grupo in re.split(
        r"\n\s*\n",
        bruto
    ):

        claves = {}

        for linea in grupo.splitlines():

            clave, separador, valor = (
                linea.partition(": ")
            )

            if separador:

                claves[clave.strip()] = (
                    re.sub(
                        r"\s+",
                        " ",
                        valor
                    ).strip()
                )

        if not claves:
            continue

        licencia = claves.get(
            "Licencia", ""
        )

        autor = claves.get(
            "Autor", ""
        )

        origen = claves.get(
            "Fuente", ""
        )

        nombre = claves.get(
            "Archivo", ""
        )

        url_licencia = claves.get(
            "Licencia URL", ""
        )

        if not origen or not licencia:

            errores.append(
                "Atribución incompleta: "
                "falta fuente o licencia "
                "de una imagen"
            )

            continue

        if (
            "cc by" in licencia.lower()
            and not autor
        ):

            avisos.append(
                "Imagen Creative Commons "
                "sin autor declarado; "
                "revisar la fuente"
            )

        partes = [
            nombre,
            "Autor: " + (
                autor or "no indicado"
            ),
            "Licencia: " + licencia,
            origen
        ]

        if url_licencia:
            partes.append(
                url_licencia
            )

        entradas.append(
            " | ".join(partes)
        )

    if not entradas:
        return descripcion

    nuevo = (
        descripcion.rstrip()
        + "\n\n"
        + MARCADOR
        + "\n"
        + "\n".join(entradas)
    )

    if len(nuevo) > 5000:

        errores.append(
            "Los créditos superan "
            "los 5000 caracteres: "
            "requiere revisión manual"
        )

        return descripcion

    (
        DIR / "descripcion.txt"
    ).write_text(
        nuevo.rstrip() + "\n",
        encoding="utf-8"
    )

    avisos.append(
        f"Se añadieron créditos y "
        f"licencias de {len(entradas)} "
        f"imágenes"
    )

    return nuevo


# ==========================================
# CONTROL PRINCIPAL DE CALIDAD
# ==========================================

def principal():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=["dato_nebular"],
        required=True
    )

    args = parser.parse_args()

    errores = []
    avisos = []

    datos = {
        "canal": args.canal,
        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "estado": "pendiente",
        "errores": errores,
        "avisos": avisos
    }

    try:

        # ==================================
        # COMPROBAR GUION Y METADATOS
        # ==================================

        guion = leer(
            "guion.txt"
        )

        tema = leer(
            "tema_actual.txt"
        )

        titulo = leer(
            "titulo.txt"
        )

        descripcion = leer(
            "descripcion.txt"
        )

        descripcion = agregar_atribuciones(
            descripcion,
            avisos,
            errores
        )

        palabras = len(
            guion.split()
        )

        datos.update({
            "tema": tema,
            "titulo": titulo,
            "palabras_guion": palabras
        })

        # ==================================
        # VALIDAR EXTENSION DEL GUION
        # ==================================

        if not 55 <= palabras <= 110:

            errores.append(
                "El guion debe contener "
                "55-110 palabras"
            )

        # ==================================
        # VALIDAR TITULO
        # ==================================

        if (
            len(titulo) > 100
            or len(titulo) < 12
        ):

            errores.append(
                "El título debe contener "
                "12-100 caracteres"
            )

        # ==================================
        # VALIDAR DESCRIPCION
        # ==================================

        if (
            len(descripcion) > 5000
            or len(descripcion) < 30
        ):

            errores.append(
                "Descripción demasiado "
                "larga o corta"
            )

        # ==================================
        # DETECTAR INICIOS GENERICOS
        # ==================================

        if re.search(
            r"(?i)\b(sab[ií]as que|hoy vamos a|en este v[ií]deo)\b",
            guion[:140]
        ):

            avisos.append(
                "El inicio utiliza una "
                "fórmula genérica: revisarlo"
            )

        # ==================================
        # DETECTAR ERRORES DE GENERACION IA
        # ==================================

        if re.search(
            r"(?i)<think>|<\|im_start\|>|loading model|truncated",
            guion
        ):

            errores.append(
                "Se detectaron restos "
                "de instrucciones técnicas"
            )

        # ==================================
        # DETECTAR PROMESAS EXAGERADAS
        # ==================================

        if any(
            expresion in titulo.lower()
            for expresion in (
                "100%",
                "garantizado",
                "infalible"
            )
        ):

            avisos.append(
                "Revisar promesa "
                "potencialmente exagerada"
            )

        # ==================================
        # COMPROBAR HASHTAGS
        # ==================================

        if "#shorts" not in descripcion.lower():

            avisos.append(
                "La descripción no contiene "
                "#Shorts (no es obligatorio)"
            )

        # ==================================
        # COMPROBAR IMAGENES
        # ==================================

        creditos = (
            BASE / "videos" / "creditos.txt"
        )

        if (
            creditos.is_file()
            and "Sin imágenes externas"
            in creditos.read_text(
                encoding="utf-8"
            )
        ):

            avisos.append(
                "Se usaron únicamente "
                "imágenes de respaldo; "
                "revisar relevancia visual"
            )

        # ==================================
        # COMPROBAR AUDIO
        # ==================================

        audio = (
            BASE / "audio" / "narracion.wav"
        )

        if not audio.is_file():

            errores.append(
                "No existe audio/narracion.wav"
            )

        else:

            with wave.open(
                str(audio), "rb"
            ) as archivo:

                duracion_audio = (
                    archivo.getnframes()
                    / archivo.getframerate()
                )

            datos["duracion_audio"] = round(
                duracion_audio,
                2
            )

            if not 8 <= duracion_audio <= 180:

                errores.append(
                    "Narración fuera del "
                    "rango admitido (8-180 s)"
                )

        # ==================================
        # COMPROBAR VIDEO FINAL
        # ==================================

        mp4 = (
            BASE / "videos" / "short.mp4"
        )

        try:

            video = analizar_video(
                mp4
            )

            datos["video"] = video

            # COMPROBAR FORMATO VERTICAL

            if video["ancho"] >= video["alto"]:

                errores.append(
                    "El Short debe ser vertical"
                )

            # COMPROBAR RESOLUCION

            if (
                video["ancho"] < 540
                or video["alto"] < 960
            ):

                errores.append(
                    "La resolución del Short "
                    "es inferior a 540x960"
                )

            # COMPROBAR DURACION

            if not 8 <= video["duracion"] <= 180:

                errores.append(
                    "El MP4 está fuera del "
                    "rango admitido (8-180 s)"
                )

            # COMPROBAR CODECS

            if (
                video["codec_video"] != "h264"
                or video["codec_audio"] != "aac"
            ):

                avisos.append(
                    "Códecs distintos de "
                    "H.264/AAC; comprobar "
                    "compatibilidad"
                )

            # COMPROBAR SINCRONIZACION

            if "duracion_audio" in datos:

                diferencia = abs(
                    video["duracion"]
                    - datos["duracion_audio"]
                )

                if diferencia > 1.8:

                    errores.append(
                        "Audio y MP4 no tienen "
                        "duraciones coherentes"
                    )

            # COMPROBAR CALIDAD VISUAL

            if video["ancho"] < 720:

                avisos.append(
                    "Mejorar a 720x1280 "
                    "o 1080x1920 si el "
                    "rendimiento lo permite"
                )

        except (
            ValueError,
            FileNotFoundError,
            subprocess.TimeoutExpired,
            KeyError,
            TypeError,
            json.JSONDecodeError
        ) as error:

            errores.append(
                f"Inspección del MP4: {error}"
            )

    except (
        OSError,
        ValueError,
        wave.Error,
        ZeroDivisionError
    ) as error:

        errores.append(
            str(error)
        )

    # ======================================
    # GUARDAR RESULTADO
    # ======================================

    datos["estado"] = (
        "bloqueado"
        if errores
        else "apto_tecnicamente"
    )

    DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    RESULTADO.write_text(
        json.dumps(
            datos,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        json.dumps(
            datos,
            ensure_ascii=False,
            indent=2
        )
    )

    # ======================================
    # BLOQUEAR PUBLICACION SI HAY ERRORES
    # ======================================

    if errores:

        raise SystemExit(
            "Short bloqueado "
            "por errores técnicos"
        )

    print(
        "Comprobación técnica superada. "
        "NO garantiza rigor científico."
    )


if __name__ == "__main__":
    principal()
