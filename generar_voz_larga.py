"""
Narracion para documentales de Dato Nebular (10-15 minutos).
Independiente de la automatizacion de Shorts.

Entrada:
    videos_largos/trabajo/guion.txt
    videos_largos/trabajo/capitulos.json
    voz/es_ES-sharvard-medium.onnx
    voz/es_ES-sharvard-medium.onnx.json

Salida:
    videos_largos/trabajo/audio/narracion.wav
    videos_largos/trabajo/audio/secciones/*.wav
    videos_largos/trabajo/audio/timeline.json
    videos_largos/trabajo/capitulos_youtube.txt
    videos_largos/trabajo/control_calidad.json (actualizado)

No sube videos, no modifica Shorts ni historiales.
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import wave

from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACION
# ==========================================

RAIZ = Path(__file__).resolve().parent

TRABAJO = (
    RAIZ
    / "videos_largos"
    / "trabajo"
)

CAPITULOS = TRABAJO / "capitulos.json"

GUION = TRABAJO / "guion.txt"

CONTROL = TRABAJO / "control_calidad.json"

MODELO_VOZ = (
    RAIZ
    / "voz"
    / "es_ES-sharvard-medium.onnx"
)

CONFIG_VOZ = (
    RAIZ
    / "voz"
    / "es_ES-sharvard-medium.onnx.json"
)

CARPETA_AUDIO = TRABAJO / "audio"

CARPETA_SECCIONES = (
    CARPETA_AUDIO
    / "secciones"
)

AUDIO_FINAL = (
    CARPETA_AUDIO
    / "narracion.wav"
)

TIMELINE = (
    CARPETA_AUDIO
    / "timeline.json"
)

CAPITULOS_YOUTUBE = (
    TRABAJO
    / "capitulos_youtube.txt"
)

# ==========================================
# DURACION DEL DOCUMENTAL
# ==========================================

MIN_SEGUNDOS = 600

MAX_SEGUNDOS = 900

# Pausas naturales entre secciones.

PAUSA_CAPITULO = 0.40

# Tiempo maximo por seccion.

TIMEOUT_PIPER = 360


# ==========================================
# COMPROBAR ARCHIVOS DE ENTRADA
# ==========================================

def leer_entrada():

    archivos = (
        GUION,
        CAPITULOS,
        MODELO_VOZ,
        CONFIG_VOZ
    )

    for ruta in archivos:

        if (
            not ruta.is_file()
            or ruta.stat().st_size == 0
        ):

            raise FileNotFoundError(
                "Falta un archivo necesario: "
                f"{ruta}"
            )

    # Comprobar que Piper esta disponible.

    if shutil.which("piper") is None:

        raise RuntimeError(
            "No se encuentra Piper. "
            "Instala piper-tts en el workflow."
        )

    # Leer informacion de capitulos.

    capitulos = json.loads(
        CAPITULOS.read_text(
            encoding="utf-8"
        )
    )

    # Introduccion + 7 capitulos + cierre.

    if (
        not isinstance(capitulos, list)
        or len(capitulos) != 9
    ):

        raise ValueError(
            "Se esperan 9 secciones: "
            "apertura, 7 capitulos y cierre."
        )

    # ======================================
    # VALIDAR ORDEN
    # ======================================

    tipos = [
        seccion.get("tipo")
        for seccion in capitulos
        if isinstance(seccion, dict)
    ]

    estructura = (
        ["apertura"]
        + ["capitulo"] * 7
        + ["cierre"]
    )

    if tipos != estructura:

        raise ValueError(
            "Orden de secciones incorrecto "
            "en capitulos.json."
        )

    # ======================================
    # VALIDAR CADA SECCION
    # ======================================

    for indice, seccion in enumerate(
        capitulos
    ):

        texto = seccion.get(
            "texto"
        )

        titulo = seccion.get(
            "titulo"
        )

        if (
            not isinstance(texto, str)
            or len(texto.split()) < 20
        ):

            raise ValueError(
                "Texto vacio o incompleto "
                f"en seccion {indice + 1}."
            )

        if (
            not isinstance(titulo, str)
            or not titulo.strip()
        ):

            raise ValueError(
                "Falta el titulo "
                f"de la seccion {indice + 1}."
            )

    # ======================================
    # COMPROBAR COHERENCIA DEL GUION
    # ======================================

    guion_completo = GUION.read_text(
        encoding="utf-8"
    ).strip()

    guion_capitulos = "\n\n".join(
        seccion["texto"]
        for seccion in capitulos
    )

    guion_completo = re.sub(
        r"\s+",
        " ",
        guion_completo
    )

    guion_capitulos = re.sub(
        r"\s+",
        " ",
        guion_capitulos
    )

    if guion_completo != guion_capitulos:

        raise ValueError(
            "guion.txt y capitulos.json "
            "no contienen el mismo texto."
        )

    return capitulos


# ==========================================
# GENERAR AUDIO CON PIPER
# ==========================================

def generar_fragmento(
    texto,
    destino
):

    comando = [
        "piper",
        "--model",
        str(MODELO_VOZ),
        "--output_file",
        str(destino)
    ]

    resultado = subprocess.run(
        comando,
        input=texto.strip() + "\n",
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=RAIZ,
        timeout=TIMEOUT_PIPER,
        check=False
    )

    # ======================================
    # COMPROBAR RESULTADO
    # ======================================

    if resultado.returncode != 0:

        raise RuntimeError(
            "Piper no pudo generar "
            "una seccion: "
            + resultado.stderr[-1200:]
        )

    if (
        not destino.is_file()
        or destino.stat().st_size < 1024
    ):

        raise RuntimeError(
            "Piper genero un audio "
            "vacio o invalido: "
            + destino.name
        )


# ==========================================
# ANALIZAR ARCHIVOS WAV
# ==========================================

def informacion_wav(ruta):

    with wave.open(
        str(ruta),
        "rb"
    ) as wav:

        if (
            wav.getcomptype() != "NONE"
            or wav.getframerate() <= 0
        ):

            raise ValueError(
                "Formato WAV no admitido: "
                + ruta.name
            )

        if (
            wav.getnchannels() not in (1, 2)
            or wav.getsampwidth() != 2
        ):

            raise ValueError(
                "Se necesita WAV PCM "
                "de 16 bits: "
                + ruta.name
            )

        if wav.getnframes() == 0:

            raise ValueError(
                "Audio sin muestras: "
                + ruta.name
            )

        return {
            "frecuencia": wav.getframerate(),
            "canales": wav.getnchannels(),
            "bytes_muestra": wav.getsampwidth(),
            "frames": wav.getnframes(),
            "segundos": (
                wav.getnframes()
                / wav.getframerate()
            )
        }


# ==========================================
# CONVERTIR TIEMPO A FORMATO YOUTUBE
# ==========================================

def timestamp_youtube(segundos):

    total = max(
        0,
        int(segundos)
    )

    horas, resto = divmod(
        total,
        3600
    )

    minutos, segundos = divmod(
        resto,
        60
    )

    if horas:

        return (
            f"{horas:02d}:"
            f"{minutos:02d}:"
            f"{segundos:02d}"
        )

    return (
        f"{minutos:02d}:"
        f"{segundos:02d}"
    )


# ==========================================
# UNIR LAS NARRACIONES
# ==========================================

def componer_audio(
    secciones,
    carpeta_temporal
):

    rutas = []

    parametros = None

    carpeta_fragmentos = (
        carpeta_temporal
        / "secciones"
    )

    carpeta_fragmentos.mkdir(
        parents=True
    )

    # ======================================
    # GENERAR LOS NUEVE AUDIOS
    # ======================================

    for indice, seccion in enumerate(
        secciones
    ):

        nombre = (
            f"{indice:02d}_"
            f"{seccion['tipo']}.wav"
        )

        ruta = (
            carpeta_fragmentos
            / nombre
        )

        print(
            f"Narrando {indice + 1}/9: "
            f"{seccion['titulo']}",
            flush=True
        )

        generar_fragmento(
            seccion["texto"],
            ruta
        )

        info = informacion_wav(
            ruta
        )

        formato = (
            info["frecuencia"],
            info["canales"],
            info["bytes_muestra"]
        )

        if parametros is None:

            parametros = formato

        elif parametros != formato:

            raise ValueError(
                "Piper genero fragmentos "
                "con distintos formatos WAV."
            )

        rutas.append((
            ruta,
            info
        ))

        print(
            "Duracion:",
            f"{info['segundos']:.1f}",
            "segundos",
            flush=True
        )

    # ======================================
    # PREPARAR PAUSAS
    # ======================================

    frecuencia, canales, bytes_muestra = (
        parametros
    )

    frames_pausa = round(
        frecuencia * PAUSA_CAPITULO
    )

    silencio = (
        b"\x00"
        * (
            frames_pausa
            * canales
            * bytes_muestra
        )
    )

    narracion_temporal = (
        carpeta_temporal
        / "narracion.wav"
    )

    linea_tiempo = []

    frames_acumulados = 0

    # ======================================
    # CREAR AUDIO DEFINITIVO
    # ======================================

    with wave.open(
        str(narracion_temporal),
        "wb"
    ) as salida:

        salida.setnchannels(
            canales
        )

        salida.setsampwidth(
            bytes_muestra
        )

        salida.setframerate(
            frecuencia
        )

        for indice, (
            seccion,
            (ruta, info)
        ) in enumerate(
            zip(secciones, rutas)
        ):

            inicio = (
                frames_acumulados
                / frecuencia
            )

            # ==================================
            # AÑADIR NARRACION
            # ==================================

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

            frames_acumulados += (
                info["frames"]
            )

            fin_voz = (
                frames_acumulados
                / frecuencia
            )

            # ==================================
            # AÑADIR PAUSA ENTRE CAPITULOS
            # ==================================

            if indice < len(secciones) - 1:

                salida.writeframesraw(
                    silencio
                )

                frames_acumulados += (
                    frames_pausa
                )

            fin_seccion = (
                frames_acumulados
                / frecuencia
            )

            # ==================================
            # REGISTRAR TIEMPOS
            # ==================================

            linea_tiempo.append({

                "indice": indice,

                "tipo": seccion["tipo"],

                "titulo": seccion["titulo"],

                "texto": seccion["texto"],

                "palabras": len(
                    seccion["texto"].split()
                ),

                "archivo_audio": str(
                    (
                        CARPETA_SECCIONES
                        / ruta.name
                    ).relative_to(RAIZ)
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
                    info["segundos"],
                    3
                ),

                "marca_youtube": (
                    timestamp_youtube(inicio)
                )

            })

    # ======================================
    # COMPROBAR AUDIO COMPLETO
    # ======================================

    duracion = informacion_wav(
        narracion_temporal
    )["segundos"]

    duracion_calculada = (
        frames_acumulados
        / frecuencia
    )

    if abs(
        duracion - duracion_calculada
    ) > 0.01:

        raise RuntimeError(
            "La duracion final del WAV "
            "no coincide con el montaje."
        )

    return (
        narracion_temporal,
        carpeta_fragmentos,
        linea_tiempo,
        duracion
    )


# ==========================================
# GUARDAR JSON
# ==========================================

def escribir_json(
    ruta,
    datos
):

    temporal = ruta.with_suffix(
        ruta.suffix + ".tmp"
    )

    temporal.write_text(
        json.dumps(
            datos,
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
# GUARDAR RESULTADOS
# ==========================================

def guardar_resultados(
    fragmentos,
    audio,
    secciones,
    duracion
):

    CARPETA_AUDIO.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # GUARDAR AUDIOS POR CAPITULOS
    # ======================================

    if CARPETA_SECCIONES.exists():

        shutil.rmtree(
            CARPETA_SECCIONES
        )

    shutil.copytree(
        fragmentos,
        CARPETA_SECCIONES
    )

    # ======================================
    # GUARDAR AUDIO COMPLETO
    # ======================================

    os.replace(
        audio,
        AUDIO_FINAL
    )

    # ======================================
    # GENERAR MARCAS DE TIEMPO
    # ======================================

    capitulos_texto = "\n".join(

        (
            f"{item['marca_youtube']} "
            f"{item['titulo']}"
        )

        for item in secciones

    ) + "\n"

    CAPITULOS_YOUTUBE.write_text(
        capitulos_texto,
        encoding="utf-8"
    )

    # ======================================
    # GUARDAR TIMELINE
    # ======================================

    escribir_json(
        TIMELINE,
        {

            "canal": "dato_nebular",

            "formato": "documental_largo",

            "archivo_audio": str(
                AUDIO_FINAL.relative_to(RAIZ)
            ),

            "duracion_total_segundos": round(
                duracion,
                3
            ),

            "duracion_total_minutos": round(
                duracion / 60,
                2
            ),

            "pausa_entre_secciones_segundos": (
                PAUSA_CAPITULO
            ),

            "secciones": secciones

        }
    )

    # ======================================
    # ACTUALIZAR CONTROL DE CALIDAD
    # ======================================

    control = {}

    if CONTROL.is_file():

        control = json.loads(
            CONTROL.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(
            control,
            dict
        ):

            raise ValueError(
                "control_calidad.json debe "
                "contener un objeto JSON."
            )

    control.update({

        "duracion_real_segundos": round(
            duracion,
            3
        ),

        "duracion_real_minutos": round(
            duracion / 60,
            2
        ),

        "audio_validado": True,

        "estado": (
            "audio_generado_pendiente_"
            "montaje_y_revision"
        ),

        "audio_generado_utc": (
            datetime.now(
                timezone.utc
            ).isoformat()
        ),

        "archivo_audio": str(
            AUDIO_FINAL.relative_to(RAIZ)
        ),

        "archivo_timeline": str(
            TIMELINE.relative_to(RAIZ)
        )

    })

    escribir_json(
        CONTROL,
        control
    )

    # ======================================
    # MOSTRAR RESULTADO
    # ======================================

    print(
        "\nNARRACION COMPLETA GENERADA",
        flush=True
    )

    print(
        f"Duracion: "
        f"{duracion / 60:.2f} minutos",
        flush=True
    )

    print(
        "Audio:",
        AUDIO_FINAL.relative_to(RAIZ),
        flush=True
    )

    print(
        "Capitulos de YouTube:\n"
        + capitulos_texto,
        flush=True
    )

    print(
        "No se ha publicado ningun video.",
        flush=True
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    # ======================================
    # LEER GUION Y CAPITULOS
    # ======================================

    secciones = leer_entrada()

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # GENERAR AUDIO TEMPORAL
    # ======================================

    with tempfile.TemporaryDirectory(
        prefix="voz_larga_",
        dir=TRABAJO
    ) as carpeta:

        (
            audio,
            fragmentos,
            timeline,
            duracion
        ) = componer_audio(
            secciones,
            Path(carpeta)
        )

        # ==================================
        # COMPROBAR DURACION
        # ==================================

        if not (
            MIN_SEGUNDOS
            <= duracion
            <= MAX_SEGUNDOS
        ):

            total_palabras = sum(
                seccion["palabras"]
                for seccion in timeline
            )

            ritmo = (
                total_palabras
                / (duracion / 60)
            )

            raise RuntimeError(

                f"Narracion de "
                f"{duracion / 60:.2f} minutos: "

                "fuera del objetivo "
                "de 10 a 15 minutos. "

                f"Ritmo medido: "
                f"{ritmo:.1f} palabras/minuto. "

                "Habra que ajustar la longitud "
                "del guion antes de montar "
                "o subir el documental. "

                "No se guarda un audio "
                "fuera del rango."

            )

        # ==================================
        # VALIDAR DURACION POR SECCION
        # ==================================

        if any(

            (
                seccion["fin_seccion_segundos"]
                - seccion["inicio_segundos"]
            ) < 10

            for seccion in timeline

        ):

            raise RuntimeError(
                "Hay una seccion de menos "
                "de 10 segundos."
            )

        # ==================================
        # GUARDAR RESULTADO FINAL
        # ==================================

        guardar_resultados(
            fragmentos,
            audio,
            timeline,
            duracion
        )


if __name__ == "__main__":
    main()
