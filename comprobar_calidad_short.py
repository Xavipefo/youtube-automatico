"""
DATO NEBULAR — CONTROL DE CALIDAD DE SHORTS

Corrección de compatibilidad de créditos.

Compatible con:
- Créditos estructurados de las primeras fases.
- Créditos de Wikimedia Commons en una línea.
- Créditos de clips de Wikimedia.
- Créditos de Pexels.
- Fotografías creadas localmente sin licencia externa.

Mantiene:
- Comprobación de guion.
- Comprobación de título.
- Comprobación de descripción.
- Comprobación de audio.
- Comprobación del MP4.
- Comprobación de resolución.
- Comprobación de sincronización.
- Bloqueo por licencias incompletas.

No modifica la privacidad ni publica vídeos.
"""

import argparse
import json
import re
import subprocess
import wave

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


BASE = Path(__file__).resolve().parent

DIR = BASE / "guiones"

VIDEOS = BASE / "videos"

RESULTADO = DIR / "control_calidad_short.json"


# =====================================================
# LEER ARCHIVOS
# =====================================================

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


# =====================================================
# LEER JSON OPCIONAL
# =====================================================

def leer_json_si_existe(ruta):

    if ruta.is_file():

        return json.loads(
            ruta.read_text(
                encoding="utf-8"
            )
        )

    return None


# =====================================================
# ANALIZAR VÍDEO
# =====================================================

def analizar_video(ruta):

    if (
        not ruta.is_file()
        or ruta.stat().st_size < 200_000
    ):

        raise ValueError(
            "El MP4 no existe o parece incompleto"
        )

    proceso = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            (
                "format=duration:"
                "stream=codec_type,codec_name,"
                "width,height,r_frame_rate"
            ),
            "-of",
            "json",
            str(ruta)
        ],
        capture_output=True,
        text=True,
        timeout=40,
        check=False
    )

    if proceso.returncode:

        raise ValueError(
            "ffprobe no pudo inspeccionar el MP4: "
            + proceso.stderr[-300:]
        )

    datos = json.loads(
        proceso.stdout
    )

    pistas = datos.get(
        "streams",
        []
    )

    video = next(
        (
            p for p in pistas
            if p.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            p for p in pistas
            if p.get("codec_type") == "audio"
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


# =====================================================
# VALIDAR LICENCIA
# =====================================================

def licencia_permitida(texto):

    limpia = re.sub(
        r"[^a-z0-9]",
        "",
        texto.casefold()
    )

    if (
        limpia.startswith("cc0")
        or limpia in (
            "publicdomain",
            "pd",
            "pdold",
            "pdus",
            "pdukgov"
        )
    ):

        return True

    if limpia == "pexelslicense":

        return True

    if limpia.startswith("ccby"):

        return not any(
            s in limpia
            for s in (
                "nc",
                "nd",
                "sa"
            )
        )

    return False


# =====================================================
# INTERPRETAR CRÉDITOS
# =====================================================

def interpretar_creditos(texto, errores):

    entradas = []

    anterior = {}

    def guardar_anterior():

        nonlocal anterior

        if anterior:

            entradas.append({
                "proveedor": "commons",

                "titulo": anterior.get(
                    "archivo",
                    ""
                ),

                "autor": anterior.get(
                    "autor",
                    ""
                ),

                "licencia": anterior.get(
                    "licencia",
                    ""
                ),

                "licencia_url": anterior.get(
                    "licencia url",
                    ""
                ),

                "fuente": anterior.get(
                    "fuente",
                    ""
                )
            })

            anterior = {}

    for original in texto.splitlines():

        linea = original.strip()

        if not linea:

            guardar_anterior()

            continue

        # ==================================
        # SIN IMÁGENES EXTERNAS
        # ==================================

        if (
            linea.casefold().startswith(
                (
                    "sin imágenes externas",
                    "sin imagenes externas",
                    "sin recursos externos"
                )
            )
            or linea.casefold() in (
                "recursos fase 17",
                "clips de vídeo",
                "clips de video",
                "recursos audiovisuales",
                "imágenes utilizadas:",
                "imagenes utilizadas:"
            )
        ):

            guardar_anterior()

            continue

        # ==================================
        # FORMATO ANTIGUO
        # ==================================

        clave, separador, valor = (
            linea.partition(": ")
        )

        if (
            separador
            and clave.casefold() in (
                "archivo",
                "autor",
                "licencia",
                "licencia url",
                "fuente"
            )
        ):

            if (
                clave.casefold() == "archivo"
                and anterior.get("archivo")
            ):

                guardar_anterior()

            anterior[
                clave.casefold()
            ] = valor.strip()

            continue

        # ==================================
        # FORMATO WIKIMEDIA NUEVO
        # ==================================

        if linea.startswith(
            "Wikimedia Commons: "
        ):

            guardar_anterior()

            campos = linea[
                len("Wikimedia Commons: "):
            ].rsplit(
                " — ",
                4
            )

            if len(campos) != 5:

                errores.append(
                    "Crédito Wikimedia incompleto: "
                    + linea[:140]
                )

                continue

            (
                nombre,
                autor,
                licencia,
                licencia_url,
                fuente
            ) = campos

            entradas.append({
                "proveedor": "commons",

                "titulo": nombre,

                "autor": autor,

                "licencia": licencia,

                "licencia_url": licencia_url,

                "fuente": fuente
            })

            continue

        # ==================================
        # FORMATO DE CLIPS WIKIMEDIA
        # ==================================

        if linea.startswith(
            "Wikimedia Commons — "
        ):

            guardar_anterior()

            resto = linea[
                len("Wikimedia Commons — "):
            ]

            match = re.search(
                r":\s*(https://commons\.wikimedia\.org/\S+)",
                resto
            )

            if not match:

                errores.append(
                    "Crédito Wikimedia sin enlace "
                    "de fuente: "
                    + linea[:140]
                )

                continue

            partes = [
                p.strip()
                for p in resto[
                    :match.start()
                ].rsplit(
                    ";",
                    2
                )
            ]

            if len(partes) != 3:

                errores.append(
                    "Crédito Wikimedia sin autor "
                    "o licencia: "
                    + linea[:140]
                )

                continue

            (
                nombre,
                autor,
                licencia
            ) = partes

            lic_match = re.fullmatch(
                r"(.*?)\s*\((https?://[^)]+)\)",
                licencia
            )

            if lic_match:

                licencia = (
                    lic_match.group(1)
                )

                licencia_url = (
                    lic_match.group(2)
                )

            else:

                licencia = licencia.replace(
                    "()",
                    ""
                ).strip()

                licencia_url = ""

            entradas.append({
                "proveedor": "commons",

                "titulo": nombre,

                "autor": autor,

                "licencia": licencia,

                "licencia_url": licencia_url,

                "fuente": match.group(1)
            })

            continue

        # ==================================
        # CRÉDITOS PEXELS
        # ==================================

        if linea.startswith(
            "Pexels — "
        ):

            guardar_anterior()

            match = re.fullmatch(
                r"Pexels — (.+?):\s*(https://\S+)",
                linea
            )

            if not match:

                errores.append(
                    "Crédito Pexels incompleto: "
                    + linea[:140]
                )

                continue

            entradas.append({
                "proveedor": "pexels",

                "titulo": "Clip de Pexels",

                "autor": match.group(1),

                "licencia": "Pexels License",

                "licencia_url": (
                    "https://www.pexels.com/license/"
                ),

                "fuente": match.group(2)
            })

            continue

        # ==================================
        # FORMATO NO RECONOCIDO
        # ==================================

        guardar_anterior()

        errores.append(
            "Formato de créditos desconocido: "
            + linea[:140]
        )

    guardar_anterior()

    return entradas


# =====================================================
# VERIFICAR CRÉDITOS
# =====================================================

def verificar_entrada(
    entrada,
    errores
):

    titulo = (
        entrada.get("titulo")
        or "recurso sin nombre"
    )

    licencia = entrada.get(
        "licencia",
        ""
    ).strip()

    fuente = entrada.get(
        "fuente",
        ""
    ).strip()

    autor = entrada.get(
        "autor",
        ""
    ).strip()

    url_licencia = entrada.get(
        "licencia_url",
        ""
    ).strip()

    proveedor = entrada.get(
        "proveedor",
        "commons"
    )

    # ==================================
    # FUENTE Y LICENCIA OBLIGATORIAS
    # ==================================

    if not fuente or not licencia:

        errores.append(
            "Atribución incompleta: "
            "falta fuente o licencia "
            "de una imagen: "
            + titulo[:80]
        )

        return False

    # ==================================
    # COMPROBAR DOMINIO DE ORIGEN
    # ==================================

    uri = urlsplit(
        fuente
    )

    host = (
        uri.hostname or ""
    ).lower()

    if (
        uri.scheme != "https"
        or (
            proveedor == "commons"
            and host != "commons.wikimedia.org"
        )
        or (
            proveedor == "pexels"
            and host not in (
                "www.pexels.com",
                "pexels.com"
            )
        )
    ):

        errores.append(
            "Fuente de imagen no verificable: "
            + fuente[:120]
        )

        return False

    # ==================================
    # LICENCIA ADMITIDA
    # ==================================

    if not licencia_permitida(
        licencia
    ):

        errores.append(
            "Licencia no admitida "
            "o no identificada: "
            + licencia[:80]
        )

        return False

    # ==================================
    # ATRIBUCIÓN CC BY
    # ==================================

    id_licencia = re.sub(
        r"[^a-z0-9]",
        "",
        licencia.casefold()
    )

    if (
        id_licencia.startswith("ccby")
        and (
            not autor
            or not url_licencia.startswith(
                "https://"
            )
        )
    ):

        errores.append(
            "Crédito CC BY incompleto: "
            "falta autor o enlace "
            "a la licencia: "
            + titulo[:80]
        )

        return False

    return True


# =====================================================
# INCORPORAR ATRIBUCIONES
# =====================================================

def agregar_atribuciones(
    descripcion,
    avisos,
    errores
):

    archivo = (
        VIDEOS / "creditos.txt"
    )

    formato = (
        VIDEOS / "formato_nebular.json"
    )

    informe = (
        VIDEOS / "informe_clips_nebular.json"
    )

    # ==================================
    # LEER CRÉDITOS
    # ==================================

    if archivo.is_file():

        bruto = archivo.read_text(
            encoding="utf-8"
        ).strip()

        entradas = (
            interpretar_creditos(
                bruto,
                errores
            )
            if bruto
            else []
        )

    else:

        entradas = []

        avisos.append(
            "No existe videos/creditos.txt"
        )

    # ==================================
    # CONTRASTAR NÚMERO DE IMÁGENES
    # ==================================

    datos_formato = leer_json_si_existe(
        formato
    )

    if isinstance(
        datos_formato,
        dict
    ):

        esperadas = datos_formato.get(
            "imagenes_externas"
        )

        if (
            esperadas is not None
            and int(esperadas) > 0
            and len(entradas) < int(esperadas)
        ):

            errores.append(
                "Hay fotografías externas "
                "sin créditos suficientes."
            )

    # ==================================
    # VERIFICAR Y EVITAR DUPLICADOS
    # ==================================

    sin_repetir = []

    fuentes = set()

    for entrada in entradas:

        if verificar_entrada(
            entrada,
            errores
        ):

            if entrada["fuente"] not in fuentes:

                sin_repetir.append(
                    entrada
                )

                fuentes.add(
                    entrada["fuente"]
                )

    # ==================================
    # CONTRASTAR CON INFORME DE CLIPS
    # ==================================

    datos_clips = leer_json_si_existe(
        informe
    )

    if isinstance(
        datos_clips,
        dict
    ):

        for clase in (
            "clips",
            "fotografias"
        ):

            for recurso in datos_clips.get(
                clase,
                []
            ):

                if not isinstance(
                    recurso,
                    dict
                ):
                    continue

                origen = recurso.get(
                    "fuente",
                    ""
                )

                if (
                    recurso.get(
                        "requiere_atribucion"
                    )
                    and origen not in fuentes
                ):

                    errores.append(
                        "Falta crédito obligatorio de "
                        + clase
                        + ": "
                        + origen[:110]
                    )

    # ==================================
    # NO OCULTAR ERRORES DE LICENCIAS
    # ==================================

    if errores:

        return descripcion

    # ==================================
    # ENCONTRAR CRÉDITOS PENDIENTES
    # ==================================

    pendientes = [
        e
        for e in sin_repetir
        if e["fuente"] not in descripcion
    ]

    if not pendientes:

        if not sin_repetir:

            avisos.append(
                "Sin imágenes externas "
                "con créditos pendientes."
            )

        return descripcion

    # ==================================
    # PREPARAR BLOQUE DE CRÉDITOS
    # ==================================

    lineas = []

    for e in pendientes:

        texto = (
            f"{e['titulo']} "
            f"| Autor: "
            f"{e['autor'] or 'no indicado'} "
            f"| Licencia: {e['licencia']}"
        )

        if e["licencia_url"]:

            texto += (
                " | " + e["licencia_url"]
            )

        lineas.append(
            texto
            + " | Fuente: "
            + e["fuente"]
        )

    nuevo = (
        descripcion.rstrip()
        + "\n\nCréditos de imágenes y clips:\n"
        + "\n".join(lineas)
    )

    # ==================================
    # LÍMITE DE DESCRIPCIÓN
    # ==================================

    if len(nuevo) > 5000:

        errores.append(
            "Los créditos exceden "
            "5000 caracteres. "
            "Requiere revisión manual."
        )

        return descripcion

    # ==================================
    # GUARDAR DESCRIPCIÓN CORREGIDA
    # ==================================

    (
        DIR / "descripcion.txt"
    ).write_text(
        nuevo.rstrip() + "\n",
        encoding="utf-8"
    )

    avisos.append(
        f"Añadidos los créditos "
        f"de {len(pendientes)} recursos."
    )

    return nuevo


# =====================================================
# CONTROL PRINCIPAL
# =====================================================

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
        # GUION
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

        # ==================================
        # COMPROBAR ATRIBUCIONES
        # ==================================

        descripcion = agregar_atribuciones(
            descripcion,
            avisos,
            errores
        )

        # ==================================
        # CONTAR PALABRAS
        # ==================================

        n_palabras = len(
            guion.split()
        )

        datos.update({
            "tema": tema,

            "titulo": titulo,

            "palabras_guion": n_palabras
        })

        if not 55 <= n_palabras <= 110:

            errores.append(
                "El guion debe contener "
                "55-110 palabras"
            )

        # ==================================
        # VALIDAR TÍTULO
        # ==================================

        if not 12 <= len(titulo) <= 100:

            errores.append(
                "El título debe contener "
                "12-100 caracteres"
            )

        # ==================================
        # VALIDAR DESCRIPCIÓN
        # ==================================

        if not 30 <= len(descripcion) <= 5000:

            errores.append(
                "Descripción demasiado "
                "larga o corta"
            )

        # ==================================
        # DETECTAR INICIOS GENÉRICOS
        # ==================================

        if re.search(
            (
                r"(?i)\b"
                r"(sab[ií]as que|"
                r"hoy vamos a|"
                r"en este v[ií]deo)\b"
            ),
            guion[:140]
        ):

            avisos.append(
                "El inicio utiliza "
                "una fórmula genérica: revisarlo"
            )

        # ==================================
        # DETECTAR RESTOS DE IA
        # ==================================

        if re.search(
            (
                r"(?i)<think>|"
                r"<\|im_start\|>|"
                r"loading model|"
                r"truncated"
            ),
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
            p in titulo.lower()
            for p in (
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
        # HASHTAGS
        # ==================================

        if "#shorts" not in descripcion.lower():

            avisos.append(
                "La descripción no contiene "
                "#Shorts (no es obligatorio)"
            )

        # ==================================
        # FOTOGRAFÍAS DE RESPALDO
        # ==================================

        creditos = (
            VIDEOS / "creditos.txt"
        )

        if (
            creditos.is_file()
            and "Sin imágenes externas"
            in creditos.read_text(
                encoding="utf-8"
            )
        ):

            avisos.append(
                "Revisar relevancia visual: "
                "puede haber solo imágenes "
                "de respaldo"
            )

        # ==================================
        # AUDIO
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
                str(audio),
                "rb"
            ) as wav:

                duracion_audio = (
                    wav.getnframes()
                    / wav.getframerate()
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
        # VÍDEO FINAL
        # ==================================

        try:

            video = analizar_video(
                VIDEOS / "short.mp4"
            )

            datos["video"] = video

            # ==================================
            # FORMATO VERTICAL
            # ==================================

            if video["ancho"] >= video["alto"]:

                errores.append(
                    "El Short debe ser vertical"
                )

            # ==================================
            # RESOLUCIÓN
            # ==================================

            if (
                video["ancho"] < 540
                or video["alto"] < 960
            ):

                errores.append(
                    "La resolución es inferior "
                    "a 540x960"
                )

            # ==================================
            # DURACIÓN
            # ==================================

            if not 8 <= video["duracion"] <= 180:

                errores.append(
                    "El MP4 está fuera del "
                    "rango admitido (8-180 s)"
                )

            # ==================================
            # CÓDECS
            # ==================================

            if (
                video["codec_video"] != "h264"
                or video["codec_audio"] != "aac"
            ):

                avisos.append(
                    "Códecs distintos de "
                    "H.264/AAC: comprobar "
                    "compatibilidad"
                )

            # ==================================
            # SINCRONIZACIÓN AUDIO/VÍDEO
            # ==================================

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

            # ==================================
            # RESOLUCIÓN RECOMENDADA
            # ==================================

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
                "Inspección del MP4: "
                + str(error)
            )

    except (
        OSError,
        ValueError,
        wave.Error,
        ZeroDivisionError,
        json.JSONDecodeError
    ) as error:

        errores.append(
            str(error)
        )

    # ==================================
    # RESULTADO FINAL
    # ==================================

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

    # ==================================
    # BLOQUEAR SI HAY ERRORES
    # ==================================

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
