"""Fase 9 — voz alternativa opcional para documentales Dato Nebular.

Se ejecuta DESPUÉS de generar_voz_larga.py. No cambia el guion.
Produce una versión con Piper DaveFX y pausas breves entre oraciones.
Solo la adopta si es válida, dura entre 10 y 15 minutos y todas
las marcas de tiempo pueden reconstruirse con las duraciones reales.
Si no es posible, conserva íntegramente la voz original Sharvard.
"""

import json
import os
import shutil
import subprocess
import tempfile
import wave

from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACION
# ==========================================

BASE = Path(__file__).resolve().parent

TRABAJO = BASE / "videos_largos" / "trabajo"

AUDIO = TRABAJO / "audio"

SECCIONES = AUDIO / "secciones"

GUION = TRABAJO / "capitulos.json"

TIMELINE = AUDIO / "timeline.json"

CONTROL = TRABAJO / "control_calidad.json"

NARRACION = AUDIO / "narracion.wav"

MARCAS = TRABAJO / "capitulos_youtube.txt"

INFORME = AUDIO / "voz_configuracion.json"

MODELO_ALT = (
    BASE / "voz" / "es_ES-davefx-medium.onnx"
)

CONFIG_ALT = (
    BASE / "voz" / "es_ES-davefx-medium.onnx.json"
)

MIN_SEG = 600
MAX_SEG = 900

PAUSA = 0.55

SILENCIO_ORACIONES = 0.16

LONGITUD_FONEMAS = 1.02

TIMEOUT = 360


# ==========================================
# LEER JSON
# ==========================================

def leer_json(ruta):

    return json.loads(
        ruta.read_text(
            encoding="utf-8"
        )
    )


# ==========================================
# GUARDAR JSON
# ==========================================

def escribir_json(ruta, contenido):

    temporal = ruta.with_name(
        ruta.name + ".tmp"
    )

    temporal.write_text(
        json.dumps(
            contenido,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    os.replace(
        temporal,
        ruta
    )


# ==========================================
# INFORMACION WAV
# ==========================================

def informacion_wav(ruta):

    with wave.open(
        str(ruta),
        "rb"
    ) as w:

        formato = (
            w.getnchannels(),
            w.getsampwidth(),
            w.getframerate()
        )

        fotogramas = w.getnframes()

        if (
            formato[0] != 1
            or formato[1] != 2
            or formato[2] <= 0
            or fotogramas <= 0
        ):

            raise ValueError(
                f"WAV mono PCM16 no válido: "
                f"{ruta.name}"
            )

    return formato, fotogramas


# ==========================================
# FORMATO DE TIEMPO YOUTUBE
# ==========================================

def tiempo_youtube(segundos):

    total = int(segundos)

    horas, resto = divmod(
        total,
        3600
    )

    minutos, seg = divmod(
        resto,
        60
    )

    if horas:

        return (
            f"{horas:02d}:"
            f"{minutos:02d}:"
            f"{seg:02d}"
        )

    return (
        f"{minutos:02d}:"
        f"{seg:02d}"
    )


# ==========================================
# GENERAR VOCES DAVEFX
# ==========================================

def generar_voces(secciones, carpeta):

    archivos = []

    for indice, seccion in enumerate(
        secciones
    ):

        ruta = carpeta / (
            f"{indice:02d}_"
            f"{seccion['tipo']}.wav"
        )

        comando = [
            "piper",

            "--model",
            str(MODELO_ALT),

            "--output_file",
            str(ruta),

            "--speaker",
            "0",

            "--length-scale",
            str(LONGITUD_FONEMAS),

            "--sentence-silence",
            str(SILENCIO_ORACIONES),
        ]

        resultado = subprocess.run(
            comando,
            input=(
                seccion["texto"].strip()
                + "\n"
            ),
            text=True,
            capture_output=True,
            check=False,
            cwd=BASE,
            timeout=TIMEOUT
        )

        if resultado.returncode:

            raise RuntimeError(
                "Piper DaveFX, sección "
                f"{indice + 1}: "
                + resultado.stderr[-500:]
            )

        if not ruta.is_file():

            raise RuntimeError(
                "No se generó el audio: "
                + ruta.name
            )

        archivos.append(
            ruta
        )

        print(
            f"DaveFX: sección "
            f"{indice + 1}/9 lista.",
            flush=True
        )

    return archivos


# ==========================================
# CONSTRUIR NUEVA NARRACION
# ==========================================

def construir_narracion(
    secciones,
    rutas,
    carpeta
):

    destino = (
        carpeta / "narracion_davefx.wav"
    )

    infos = [
        informacion_wav(ruta)
        for ruta in rutas
    ]

    formatos = {
        info[0]
        for info in infos
    }

    if len(formatos) != 1:

        raise RuntimeError(
            "Los nueve WAV tienen "
            "diferentes formatos"
        )

    (
        canales,
        ancho,
        frecuencia
    ) = infos[0][0]

    pausa_frames = round(
        PAUSA * frecuencia
    )

    pausa_pcm = bytes(
        pausa_frames
        * canales
        * ancho
    )

    transcurridos = 0

    posiciones = []

    # ======================================
    # MONTAR AUDIO
    # ======================================

    with wave.open(
        str(destino),
        "wb"
    ) as salida:

        salida.setnchannels(
            canales
        )

        salida.setsampwidth(
            ancho
        )

        salida.setframerate(
            frecuencia
        )

        for indice, (
            seccion,
            ruta,
            (_, frames)
        ) in enumerate(
            zip(
                secciones,
                rutas,
                infos
            )
        ):

            inicio = (
                transcurridos
                / frecuencia
            )

            with wave.open(
                str(ruta),
                "rb"
            ) as entrada:

                while True:

                    bloque = entrada.readframes(
                        65536
                    )

                    if not bloque:
                        break

                    salida.writeframesraw(
                        bloque
                    )

            transcurridos += frames

            fin_voz = (
                transcurridos
                / frecuencia
            )

            # ==================================
            # PAUSA ENTRE CAPITULOS
            # ==================================

            if indice < len(secciones) - 1:

                salida.writeframesraw(
                    pausa_pcm
                )

                transcurridos += (
                    pausa_frames
                )

            fin_seccion = (
                transcurridos
                / frecuencia
            )

            # ==================================
            # GUARDAR SINCRONIZACION
            # ==================================

            posiciones.append({

                "indice": indice,

                "tipo": seccion["tipo"],

                "titulo": seccion["titulo"],

                "texto": seccion["texto"],

                "palabras": len(
                    seccion["texto"].split()
                ),

                "archivo_audio": str(
                    (
                        SECCIONES / ruta.name
                    ).relative_to(BASE)
                ),

                "inicio_segundos": round(
                    inicio,
                    3
                ),

                "fin_voz_segundos": round(
                    fin_voz,
                    3
                ),

                "fin_seccion_segundos": round(
                    fin_seccion,
                    3
                ),

                "duracion_voz_segundos": round(
                    frames / frecuencia,
                    3
                ),

                "marca_youtube": tiempo_youtube(
                    inicio
                ),
            })

    # ======================================
    # COMPROBAR DURACION FINAL
    # ======================================

    duracion = (
        transcurridos
        / frecuencia
    )

    _, frames_finales = informacion_wav(
        destino
    )

    diferencia = abs(
        frames_finales / frecuencia
        - duracion
    )

    if diferencia > 0.01:

        raise RuntimeError(
            "La duración calculada no "
            "coincide con el WAV"
        )

    return (
        destino,
        posiciones,
        duracion
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    if os.environ.get(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "Solo se permite Dato Nebular"
        )

    # ======================================
    # CARGAR INFORMACION ORIGINAL
    # ======================================

    secciones = leer_json(
        GUION
    )

    anterior = leer_json(
        TIMELINE
    )

    control = leer_json(
        CONTROL
    )

    if (
        not isinstance(secciones, list)
        or len(secciones) != 9
    ):

        raise ValueError(
            "Se esperan nueve secciones"
        )

    if control.get("canal") != "dato_nebular":

        raise ValueError(
            "No coincide el canal"
        )

    if len(
        anterior.get("secciones", [])
    ) != 9:

        raise ValueError(
            "La narración original "
            "no tiene nueve secciones"
        )

    if not NARRACION.is_file():

        raise FileNotFoundError(
            "Primero debe generarse "
            "la narración Sharvard"
        )

    duracion_original = float(
        anterior["duracion_total_segundos"]
    )

    if not (
        MIN_SEG
        <= duracion_original
        <= MAX_SEG
    ):

        raise RuntimeError(
            "El audio original "
            "no cumple los límites"
        )

    # ======================================
    # PREPARAR INFORME
    # ======================================

    commit_started = False

    decision = {

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "canal": "dato_nebular",

        "modelo_original": (
            "es_ES-sharvard-medium"
        ),

        "voz_utilizada": (
            "es_ES-sharvard-medium"
        ),

        "duracion_original_segundos": (
            duracion_original
        ),

        "audio_original_conservado": True,

        "revision_humana_obligatoria": True,
    }

    # ======================================
    # INTENTAR GENERAR NUEVA VOZ
    # ======================================

    try:

        if not (
            MODELO_ALT.is_file()
            and CONFIG_ALT.is_file()
        ):

            raise FileNotFoundError(
                "DaveFX no está descargada; "
                "se conserva Sharvard"
            )

        if shutil.which("piper") is None:

            raise RuntimeError(
                "No se encuentra piper"
            )

        with tempfile.TemporaryDirectory(
            prefix="davefx_",
            dir=TRABAJO
        ) as temporal:

            carpeta = Path(
                temporal
            )

            rutas = generar_voces(
                secciones,
                carpeta
            )

            (
                wav_nuevo,
                marcas,
                duracion
            ) = construir_narracion(
                secciones,
                rutas,
                carpeta
            )

            decision[
                "duracion_alternativa_segundos"
            ] = round(
                duracion,
                3
            )

            # ==================================
            # COMPROBAR LOS 10-15 MINUTOS
            # ==================================

            if not (
                MIN_SEG
                <= duracion
                <= MAX_SEG
            ):

                raise RuntimeError(
                    f"DaveFX dura "
                    f"{duracion / 60:.2f} "
                    "minutos: fuera de 10–15"
                )

            # ==================================
            # ADOPTAR NUEVA NARRACION
            # ==================================

            # Desde este punto, un error debe
            # detener el workflow.

            commit_started = True

            SECCIONES.mkdir(
                parents=True,
                exist_ok=True
            )

            for ruta in rutas:

                shutil.copy2(
                    ruta,
                    SECCIONES / ruta.name
                )

            os.replace(
                wav_nuevo,
                NARRACION
            )

            # ==================================
            # ACTUALIZAR LINEA TEMPORAL
            # ==================================

            anterior["secciones"] = marcas

            anterior[
                "duracion_total_segundos"
            ] = round(
                duracion,
                3
            )

            anterior[
                "duracion_total_minutos"
            ] = round(
                duracion / 60,
                2
            )

            anterior[
                "pausa_entre_secciones_segundos"
            ] = PAUSA

            escribir_json(
                TIMELINE,
                anterior
            )

            # ==================================
            # ACTUALIZAR CAPITULOS YOUTUBE
            # ==================================

            MARCAS.write_text(
                "\n".join(
                    (
                        f"{p['marca_youtube']} "
                        f"{p['titulo']}"
                    )
                    for p in marcas
                ) + "\n",
                encoding="utf-8"
            )

            # ==================================
            # ACTUALIZAR CONTROL DE CALIDAD
            # ==================================

            control[
                "duracion_real_segundos"
            ] = round(
                duracion,
                3
            )

            control[
                "duracion_real_minutos"
            ] = round(
                duracion / 60,
                2
            )

            control[
                "voz_documental"
            ] = "es_ES-davefx-medium"

            escribir_json(
                CONTROL,
                control
            )

            # ==================================
            # REGISTRAR VOZ UTILIZADA
            # ==================================

            decision[
                "voz_utilizada"
            ] = "es_ES-davefx-medium"

            decision[
                "audio_original_conservado"
            ] = False

            decision[
                "pausa_secciones_segundos"
            ] = PAUSA

            decision[
                "pausa_oraciones_segundos"
            ] = SILENCIO_ORACIONES

            decision[
                "length_scale"
            ] = LONGITUD_FONEMAS

    # ======================================
    # RECUPERAR VOZ ORIGINAL
    # ======================================

    except (
        OSError,
        ValueError,
        RuntimeError,
        subprocess.TimeoutExpired
    ) as error:

        if commit_started:
            raise

        decision[
            "motivo_respaldo"
        ] = str(error)

        print(
            "Se conserva narración Sharvard:",
            error,
            flush=True
        )

    # ======================================
    # GUARDAR INFORME FINAL
    # ======================================

    escribir_json(
        INFORME,
        decision
    )

    print(
        "Voz documental seleccionada:",
        decision["voz_utilizada"],
        flush=True
    )

    print(
        "Informe:",
        INFORME,
        flush=True
    )


if __name__ == "__main__":

    main()
