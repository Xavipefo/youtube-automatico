#!/usr/bin/env python3
"""DN-37.7: ajuste prudente del ritmo visual en Shorts de Dato Nebular.

Delega el montaje a generar_video_nebular.py sin editar el motor original.
La duración de escena solo afecta a su formato «cientifico».
No invoca modelos, no publica y no modifica documentales ni otros canales.
"""

import argparse
import json
import math
import os
import subprocess
import sys
import wave

from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACION
# ==========================================

BASE = Path(__file__).resolve().parent

AUDIO = BASE / "audio/narracion.wav"

FORMATO = BASE / "videos/formato_nebular.json"

INFORME = BASE / "videos/ritmo_dn377.json"

ESCENA_ORIGINAL = 4.3


# ==========================================
# SELECCIONAR DURACION DE ESCENA
# ==========================================

def elegir_intervalo(duracion):

    duracion = float(duracion)

    if (
        not math.isfinite(duracion)
        or not 8 <= duracion <= 180
    ):

        raise ValueError(
            "DN-37.7: duración del audio fuera de rango"
        )

    if duracion <= 20:
        return 2.65

    if duracion <= 40:
        return 2.95

    if duracion <= 65:
        return 3.25

    return 3.55


# ==========================================
# LEER DURACION DE LA NARRACION
# ==========================================

def leer_duracion_wav(ruta):

    if not ruta.is_file():

        raise FileNotFoundError(
            f"DN-37.7: falta {ruta}"
        )

    with wave.open(
        str(ruta),
        "rb"
    ) as archivo:

        frecuencia = archivo.getframerate()

        fotogramas = archivo.getnframes()

        if (
            frecuencia <= 0
            or fotogramas <= 0
        ):

            raise ValueError(
                "DN-37.7: narración WAV vacía"
            )

        duracion = (
            fotogramas / frecuencia
        )

    elegir_intervalo(duracion)

    return duracion


# ==========================================
# AUTOPRUEBA SIN GENERAR VIDEOS
# ==========================================

def autoprueba():

    ejemplos = (
        (18, 2.65),
        (30, 2.95),
        (55, 3.25),
        (90, 3.55),
    )

    for duracion, esperado in ejemplos:

        resultado = elegir_intervalo(
            duracion
        )

        assert resultado == esperado

        antes = math.ceil(
            duracion / ESCENA_ORIGINAL
        )

        despues = math.ceil(
            duracion / resultado
        )

        assert despues >= antes

        print(
            f"DN-37.7: {duracion}s: "
            f"{antes} -> {despues} escenas previstas, "
            f"intervalo {resultado}s"
        )

    # ======================================
    # RECHAZAR DURACIONES INCORRECTAS
    # ======================================

    for invalido in (
        0,
        7.9,
        181,
        float("nan")
    ):

        try:

            elegir_intervalo(
                invalido
            )

        except ValueError:

            pass

        else:

            raise AssertionError(
                "No se rechazó una duración inválida"
            )

    print(
        "DN-37.7: autoprueba correcta. "
        "Sin vídeo ni publicaciones."
    )


# ==========================================
# GUARDAR INFORME DE RITMO
# ==========================================

def guardar_informe(
    duracion,
    intervalo
):

    try:

        datos = json.loads(
            FORMATO.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(
            datos,
            dict
        ):

            raise ValueError(
                "formato_nebular.json no es un objeto"
            )

        formato_real = datos.get(
            "formato",
            "desconocido"
        )

        escenas = datos.get(
            "escenas",
            []
        )

        cantidad_real = (
            len(escenas)
            if isinstance(escenas, list)
            else None
        )

        # ==================================
        # CREAR INFORME
        # ==================================

        informe = {

            "fase": "DN-37.7",

            "canal": "dato_nebular",

            "fecha_utc": datetime.now(
                timezone.utc
            ).isoformat(),

            "formato_real": formato_real,

            "duracion_audio_s": round(
                duracion,
                3
            ),

            "intervalo_original_s": (
                ESCENA_ORIGINAL
            ),

            "intervalo_propuesto_s": (
                intervalo
            ),

            "escenas_antes_estimadas": (
                math.ceil(
                    duracion
                    / ESCENA_ORIGINAL
                )
            ),

            "escenas_despues_estimadas": (
                math.ceil(
                    duracion
                    / intervalo
                )
            ),

            "escenas_en_informe_del_motor": (
                cantidad_real
            ),

            "aplicado_al_formato_cientifico": (
                formato_real == "cientifico"
            ),

            "guion_modificado": False,

            "narracion_modificada": False,

            "publicacion_realizada": False,

            "nota": (
                "Ajuste experimental de duración "
                "de escenas. No demuestra una "
                "mejora de retención. En formato "
                "clásico el intervalo del motor "
                "no se modifica."
            ),
        }

        # ==================================
        # GUARDAR JSON
        # ==================================

        INFORME.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporal = INFORME.with_suffix(
            ".json.tmp"
        )

        temporal.write_text(
            json.dumps(
                informe,
                ensure_ascii=False,
                indent=2
            ) + "\n",
            encoding="utf-8"
        )

        os.replace(
            temporal,
            INFORME
        )

        print(
            "DN-37.7: informe guardado; "
            f"formato real: {formato_real}; "
            f"escenas: {cantidad_real}",
            flush=True
        )

    except (
        OSError,
        ValueError,
        TypeError
    ) as error:

        # El informe es opcional.
        # Si falla, no invalida el vídeo.

        print(
            "::warning::DN-37.7: "
            "no se pudo guardar el informe: "
            + str(error)[:180],
            file=sys.stderr,
            flush=True
        )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--canal",
        choices=("dato_nebular",),
        required=True
    )

    parser.add_argument(
        "--autoprueba",
        action="store_true"
    )

    args = parser.parse_args()

    # ======================================
    # COMPROBAR IDENTIDAD DEL CANAL
    # ======================================

    if os.environ.get(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "DN-37.7: solo puede ejecutarse "
            "para Dato Nebular"
        )

    # ======================================
    # AUTOPRUEBA
    # ======================================

    if args.autoprueba:

        autoprueba()

        return

    # ======================================
    # CALCULAR RITMO
    # ======================================

    duracion = leer_duracion_wav(
        AUDIO
    )

    intervalo = elegir_intervalo(
        duracion
    )

    # ======================================
    # IMPORTAR MOTOR ORIGINAL
    # ======================================

    import generar_video_nebular as motor

    valor_anterior = (
        motor.TIEMPO_ESCENA
    )

    if (
        not isinstance(
            valor_anterior,
            (int, float)
        )
        or valor_anterior <= 0
    ):

        raise RuntimeError(
            "DN-37.7: intervalo del motor no válido"
        )

    print(
        "DN-37.7: preparando montaje. "
        f"Escena base: {valor_anterior}s; "
        f"escena ajustada: {intervalo}s. "
        "Solo cambia el formato científico.",
        flush=True
    )

    # ======================================
    # EJECUTAR MOTOR CON NUEVO RITMO
    # ======================================

    try:

        motor.TIEMPO_ESCENA = (
            intervalo
        )

        # Conserva el montaje, subtítulos,
        # narración y controles originales.

        motor.main()

    finally:

        # Restaurar siempre la configuración
        # original del generador.

        motor.TIEMPO_ESCENA = (
            valor_anterior
        )

    # ======================================
    # DN-42: EXPORTAR EN 720x1280
    # ======================================
    # El dibujo original permanece a 540x960: esta normalización
    # mejora compatibilidad, NO crea nuevos detalles nativos.
    # Solo en modo científico; vídeos largos no afectados.
    datos_visual = json.loads(FORMATO.read_text(encoding="utf-8"))
    if datos_visual.get("formato") == "cientifico":
        entrada = motor.VIDEO
        temporal = entrada.with_name("short_dn42_720.tmp.mp4")
        try:
            subprocess.run([
                "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
                "-y", "-i", str(entrada),
                "-vf", "scale=720:1280:flags=lanczos,setsar=1",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                "-pix_fmt", "yuv420p", "-c:a", "copy",
                "-movflags", "+faststart", str(temporal),
            ], check=True, timeout=90)
            if not temporal.is_file() or temporal.stat().st_size < 20000:
                raise RuntimeError("DN-42: exportación 720x1280 vacía")
            os.replace(temporal, entrada)
            print("DN-42: MP4 normalizado a 720x1280 (escalado).", flush=True)
        finally:
            temporal.unlink(missing_ok=True)

    # ======================================
    # GUARDAR INFORME
    # ======================================

    guardar_informe(
        duracion,
        intervalo
    )


if __name__ == "__main__":

    main()
