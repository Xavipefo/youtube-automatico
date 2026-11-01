"""
ALERTA BINARIA - FASE AB-8

Control de calidad mejorado.

Correcciones:
- Permite creditos vacios cuando todos los recursos son locales.
- Comprueba las licencias de imagenes externas.
- Comprueba que los informes visuales esten completos.
- Mantiene los controles de audio, video y sincronizacion.
- Genera una hoja de fotogramas para revision humana.

No publica videos.
No modifica la privacidad.
No afecta a Dato Nebular.
"""

import argparse
import io
import json
import os
import re
import subprocess
import wave

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageDraw, ImageStat


# =====================================================
# CONFIGURACION
# =====================================================

ROOT = Path(__file__).resolve().parent

GUIONES = ROOT / "guiones"
VIDEOS = ROOT / "videos"

AUDIO = ROOT / "audio/narracion.wav"

INFORME = VIDEOS / "control_calidad_alerta.json"

CONTACTO = VIDEOS / "contacto_calidad_alerta.jpg"


# =====================================================
# LEER ARCHIVOS
# =====================================================

def leer(ruta, errores):

    if (
        not ruta.is_file()
        or ruta.stat().st_size == 0
    ):

        errores.append(
            f"Falta o está vacío: "
            f"{ruta.relative_to(ROOT)}"
        )

        return ""

    try:

        return ruta.read_text(
            encoding="utf-8"
        ).strip()

    except (UnicodeError, OSError) as error:

        errores.append(
            f"No se puede leer {ruta.name}: {error}"
        )

        return ""


# =====================================================
# LEER INFORMES JSON
# =====================================================

def leer_json(ruta, errores):

    texto = leer(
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
                "El JSON no contiene un objeto válido"
            )

        return datos

    except (ValueError, TypeError) as error:

        errores.append(
            f"JSON inválido en {ruta.name}: {error}"
        )

        return {}


# =====================================================
# IDENTIFICAR LICENCIAS
# =====================================================

def licencia_tipo(nombre):

    clave = re.sub(
        r"[^a-z0-9]",
        "",
        str(nombre).casefold()
    )

    # Dominio publico

    if (
        clave.startswith("cc0")
        or clave in {
            "publicdomain",
            "pd",
            "pdold",
            "pdus",
            "pdusgov",
            "pdusgovnasa",
            "pdnasa",
            "pdself",
            "pdart",
            "pdukgov",
        }
    ):

        return "dominio_publico"

    # Creative Commons BY

    if (
        clave.startswith("ccby")
        and not any(
            x in clave
            for x in ("nc", "nd", "sa")
        )
    ):

        return "atribucion"

    # Pexels

    if clave == "pexelslicense":

        return "pexels"

    return None


# =====================================================
# COMPROBAR URL DE PROCEDENCIA
# =====================================================

def url_origen_correcta(url, proveedor):

    try:

        parsed = urlsplit(
            str(url).strip()
        )

        if (
            parsed.scheme != "https"
            or parsed.username
            or parsed.password
        ):

            return False

        if proveedor == "pexels":

            return parsed.hostname in (
                "pexels.com",
                "www.pexels.com"
            )

        return (
            parsed.hostname
            == "commons.wikimedia.org"
        )

    except ValueError:

        return False


# =====================================================
# INTERPRETAR CREDITOS
# =====================================================

def parsear_creditos(texto, errores):

    registros = []

    actual = {}

    def cerrar():

        nonlocal actual

        if actual:

            registros.append({
                "proveedor": "commons",
                **actual
            })

            actual = {}

    ignorar = {
        "recursos audiovisuales:",
        "imágenes utilizadas:",
        "imagenes utilizadas:",
        "créditos de imágenes y clips:",
        "creditos de imagenes y clips:",
        "recursos fase 17",
    }

    for numero, bruto in enumerate(
        texto.splitlines(),
        1
    ):

        linea = bruto.strip()

        # ==================================
        # LINEAS SIN ATRIBUCION EXTERNA
        # ==================================

        if (
            not linea
            or linea.casefold() in ignorar
            or linea.casefold().startswith(
                (
                    "sin imágenes externas",
                    "sin imagenes externas",
                    "sin recursos externos",
                )
            )
        ):

            cerrar()
            continue

        # ==================================
        # FORMATO CLASICO
        # ==================================

        coincidencia = re.fullmatch(
            (
                r"(Archivo|File|Autor|"
                r"Licencia URL|Licencia|Fuente)"
                r"\s*:\s*(.*)"
            ),

            linea,

            re.I
        )

        if coincidencia:

            campo = coincidencia.group(
                1
            ).casefold()

            if (
                campo in ("archivo", "file")
                and actual
            ):

                cerrar()

            equivalencias = {
                "archivo": "titulo",
                "file": "titulo",
                "autor": "autor",
                "licencia": "licencia",
                "licencia url": "licencia_url",
                "fuente": "fuente",
            }

            actual[
                equivalencias[campo]
            ] = coincidencia.group(
                2
            ).strip()

            continue

        cerrar()

        # ==================================
        # WIKIMEDIA EN UNA SOLA LINEA
        # ==================================

        if linea.startswith(
            "Wikimedia Commons: "
        ):

            partes = linea[
                len("Wikimedia Commons: "):
            ].rsplit(
                " — ",
                4
            )

            if len(partes) != 5:

                errores.append(
                    "Crédito Wikimedia incompleto "
                    f"en línea {numero}"
                )

                continue

            (
                titulo,
                autor,
                licencia,
                licencia_url,
                fuente
            ) = map(
                str.strip,
                partes
            )

            registros.append({
                "proveedor": "commons",
                "titulo": titulo,
                "autor": autor,
                "licencia": licencia,
                "licencia_url": licencia_url,
                "fuente": fuente
            })

        # ==================================
        # PEXELS
        # ==================================

        elif linea.startswith(
            "Pexels — "
        ):

            coincidencia = re.fullmatch(
                (
                    r"Pexels — (.+?):\s*"
                    r"(https://\S+)"
                ),
                linea
            )

            if not coincidencia:

                errores.append(
                    "Crédito Pexels incompleto "
                    f"en línea {numero}"
                )

                continue

            registros.append({
                "proveedor": "pexels",
                "titulo": "Clip Pexels",

                "autor": coincidencia.group(
                    1
                ).strip(),

                "licencia": "Pexels License",

                "licencia_url": (
                    "https://www.pexels.com/license/"
                ),

                "fuente": coincidencia.group(
                    2
                ).strip()
            })

        else:

            errores.append(
                "Formato de crédito desconocido "
                f"(línea {numero}): "
                + linea[:85]
            )

    cerrar()

    return registros


# =====================================================
# COMPROBAR CREDITOS Y RECURSOS
# =====================================================

def revisar_creditos(
    creditos,
    descripcion,
    visuales,
    errores,
    avisos
):

    registros = parsear_creditos(
        creditos,
        errores
    )

    fuentes = {}

    # ======================================
    # VALIDAR REGISTROS EXTERNOS
    # ======================================

    for item in registros:

        nombre = str(
            item.get("titulo")
            or "recurso sin nombre"
        )[:80]

        proveedor = str(
            item.get("proveedor")
            or "commons"
        )

        fuente = str(
            item.get("fuente")
            or ""
        ).strip()

        licencia = str(
            item.get("licencia")
            or ""
        ).strip()

        autor = str(
            item.get("autor")
            or ""
        ).strip()

        licencia_url = str(
            item.get("licencia_url")
            or ""
        ).strip()

        # ==================================
        # FUENTE Y LICENCIA
        # ==================================

        if (
            not fuente
            or not licencia
            or not url_origen_correcta(
                fuente,
                proveedor
            )
        ):

            errores.append(
                "Fuente o licencia incompleta: "
                + nombre
            )

            continue

        tipo_licencia = licencia_tipo(
            licencia
        )

        if tipo_licencia is None:

            errores.append(
                "Licencia no autorizada "
                "o desconocida: "
                + nombre
                + " ("
                + licencia
                + ")"
            )

            continue

        # ==================================
        # COHERENCIA DE PROVEEDOR
        # ==================================

        if (
            proveedor == "pexels"
            and tipo_licencia != "pexels"
        ):

            errores.append(
                "Licencia Pexels inconsistente: "
                + nombre
            )

            continue

        if (
            proveedor == "commons"
            and tipo_licencia == "pexels"
        ):

            errores.append(
                "Licencia Wikimedia inconsistente: "
                + nombre
            )

            continue

        # ==================================
        # ATRIBUCION OBLIGATORIA
        # ==================================

        if (
            tipo_licencia == "atribucion"
            and (
                not autor
                or not licencia_url.startswith(
                    "https://"
                )
            )
        ):

            errores.append(
                "CC BY sin autor "
                "o URL de licencia: "
                + nombre
            )

            continue

        # ==================================
        # REGISTRAR FUENTE
        # ==================================

        if fuente in fuentes:

            avisos.append(
                "Fuente repetida en créditos: "
                + nombre
            )

        fuentes[fuente] = item

        # ==================================
        # COMPROBAR DESCRIPCION
        # ==================================

        if fuente not in descripcion:

            errores.append(
                "Falta la fuente en descripción: "
                + nombre
            )

    # ======================================
    # VERIFICAR ESCENAS
    # ======================================

    escenas = visuales.get(
        "escenas",
        []
    )

    if not isinstance(
        escenas,
        list
    ):

        errores.append(
            "El informe visual no contiene "
            "una lista válida de escenas"
        )

        return len(
            fuentes
        )

    for indice, escena in enumerate(
        escenas,
        1
    ):

        if not isinstance(
            escena,
            dict
        ):

            errores.append(
                f"Escena {indice} inválida "
                "en el informe visual"
            )

            continue

        fuente = str(
            escena.get("fuente")
            or ""
        )

        tipo = escena.get(
            "tipo"
        )

        if tipo not in (
            "clip",
            "foto",
            "animacion"
        ):

            errores.append(
                "Tipo de recurso desconocido "
                f"en escena {indice}"
            )

        # ==================================
        # COMPROBAR RECURSOS EXTERNOS
        # ==================================

        if (
            fuente != "generado_localmente"
            and fuente not in fuentes
        ):

            errores.append(
                f"Escena externa {indice} "
                "sin crédito completo: "
                + fuente[:90]
            )

        # ==================================
        # COMPROBAR TIEMPOS
        # ==================================

        try:

            inicio = float(
                escena["inicio"]
            )

            duracion = float(
                escena["duracion"]
            )

            if (
                inicio < 0
                or duracion <= 0
            ):

                raise ValueError()

        except (
            KeyError,
            ValueError,
            TypeError
        ):

            errores.append(
                "Tiempos inválidos "
                f"de la escena {indice}"
            )

    # ======================================
    # COMPROBAR CONTADORES
    # ======================================

    categorias = (
        ("clip", "clips"),
        ("foto", "fotos"),
        ("animacion", "animaciones")
    )

    for tipo, etiqueta in categorias:

        reales = sum(
            escena.get("tipo") == tipo

            for escena in escenas

            if isinstance(escena, dict)
        )

        if visuales.get(etiqueta) != reales:

            errores.append(
                "Conteo incorrecto de "
                + etiqueta
                + " en el informe visual"
            )

    # ======================================
    # AVISOS NO BLOQUEANTES
    # ======================================

    if not escenas:

        avisos.append(
            "El montaje no informa de "
            "escenas adicionales"
        )

    if len(fuentes) == 0:

        avisos.append(
            "Sin recursos externos: "
            "revisar que las escenas "
            "se generaron localmente"
        )

    return len(
        fuentes
    )


# =====================================================
# COMPROBAR VIDEO
# =====================================================

def info_mp4(ruta):

    if (
        not ruta.is_file()
        or ruta.stat().st_size < 30_000
    ):

        raise ValueError(
            "Falta el MP4 final "
            "o está demasiado pequeño"
        )

    resultado = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",

            "-show_entries",
            (
                "format=duration:"
                "stream=codec_type,"
                "codec_name,width,height"
            ),

            "-of",
            "json",

            str(ruta)
        ],

        capture_output=True,
        text=True,
        timeout=30
    )

    if resultado.returncode:

        raise ValueError(
            "FFprobe no puede analizar "
            "el vídeo: "
            + resultado.stderr[-200:]
        )

    datos = json.loads(
        resultado.stdout
    )

    pistas = datos.get(
        "streams",
        []
    )

    video = next(
        (
            pista
            for pista in pistas
            if pista.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            pista
            for pista in pistas
            if pista.get("codec_type") == "audio"
        ),
        None
    )

    if not video or not audio:

        raise ValueError(
            "El MP4 debe contener "
            "vídeo y audio"
        )

    return {
        "duracion": round(
            float(
                datos["format"]["duration"]
            ),
            3
        ),

        "ancho": video.get(
            "width"
        ),

        "alto": video.get(
            "height"
        ),

        "codec_video": video.get(
            "codec_name"
        ),

        "codec_audio": audio.get(
            "codec_name"
        )
    }


# =====================================================
# GENERAR HOJA DE FOTOGRAMAS
# =====================================================

def generar_contacto(
    ruta,
    duracion,
    avisos
):

    instantes = [
        0.15,

        min(
            1.2,
            duracion * 0.07
        ),

        duracion * 0.3,

        duracion * 0.65,

        max(
            0.2,
            duracion - 0.7
        )
    ]

    cuadros = []

    for instante in instantes:

        try:

            resultado = subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",

                    "-ss",
                    f"{instante:.3f}",

                    "-i",
                    str(ruta),

                    "-frames:v",
                    "1",

                    "-f",
                    "image2pipe",

                    "-vcodec",
                    "png",

                    "-"
                ],

                capture_output=True,
                timeout=30
            )

            if (
                resultado.returncode
                or not resultado.stdout
            ):

                raise RuntimeError(
                    resultado.stderr.decode(
                        "utf-8",
                        "replace"
                    )[-150:]
                )

            with Image.open(
                io.BytesIO(
                    resultado.stdout
                )
            ) as imagen:

                cuadro = imagen.convert(
                    "RGB"
                )

            luminosidad = ImageStat.Stat(
                cuadro.convert("L")
            ).mean[0]

            if luminosidad < 5:

                avisos.append(
                    "Fotograma casi negro "
                    f"en {instante:.1f}s"
                )

            cuadros.append(
                (
                    instante,
                    cuadro
                )
            )

        except (
            OSError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            avisos.append(
                "No se pudo extraer "
                "un fotograma en "
                f"{instante:.1f}s: {error}"
            )

    if not cuadros:

        avisos.append(
            "No hay fotogramas "
            "para revisión visual"
        )

        return 0

    # ======================================
    # CREAR COMPOSICION
    # ======================================

    mini_ancho = 180
    mini_alto = 320
    margen = 12

    ancho_hoja = (
        len(cuadros)
        * (mini_ancho + margen)
        + margen
    )

    alto_hoja = (
        mini_alto + 50
    )

    hoja = Image.new(
        "RGB",
        (
            ancho_hoja,
            alto_hoja
        ),
        "#172337"
    )

    dibujo = ImageDraw.Draw(
        hoja
    )

    for i, (
        instante,
        cuadro
    ) in enumerate(
        cuadros
    ):

        miniatura = cuadro.resize(
            (
                mini_ancho,
                mini_alto
            ),
            Image.Resampling.LANCZOS
        )

        x = (
            margen
            + i * (
                mini_ancho + margen
            )
        )

        hoja.paste(
            miniatura,
            (x, 30)
        )

        dibujo.text(
            (x + 2, 8),

            f"{instante:.1f} s",

            fill="white"
        )

    hoja.save(
        CONTACTO,
        quality=88
    )

    return len(
        cuadros
    )


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",

        required=True,

        choices=[
            "alerta_binaria"
        ]
    )

    args = parser.parse_args()

    # ======================================
    # PROTEGER OTROS CANALES
    # ======================================

    if os.environ.get(
        "CANAL",
        "alerta_binaria"
    ) != args.canal:

        raise RuntimeError(
            "El canal del entorno "
            "no coincide"
        )

    VIDEOS.mkdir(
        parents=True,
        exist_ok=True
    )

    errores = []
    avisos = []

    informe = {
        "canal": args.canal,

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "estado": "pendiente",

        "errores": errores,

        "avisos": avisos,

        "revision_humana_obligatoria": True
    }

    try:

        # ==================================
        # ARCHIVOS OBLIGATORIOS
        # ==================================

        guion = leer(
            GUIONES / "guion.txt",
            errores
        )

        titulo = leer(
            GUIONES / "titulo.txt",
            errores
        )

        tema = leer(
            GUIONES / "tema_actual.txt",
            errores
        )

        descripcion = leer(
            GUIONES / "descripcion.txt",
            errores
        )

        # ==================================
        # CREDITOS: NUEVA CORRECCION
        # ==================================

        ruta_creditos = (
            VIDEOS / "creditos.txt"
        )

        if not ruta_creditos.is_file():

            errores.append(
                "Falta videos/creditos.txt"
            )

            creditos = ""

        else:

            try:

                creditos = ruta_creditos.read_text(
                    encoding="utf-8"
                ).strip()

                # Puede estar vacio si solo
                # hay recursos locales.

            except (
                UnicodeError,
                OSError
            ) as error:

                errores.append(
                    "No se pueden leer "
                    "los créditos: "
                    + str(error)
                )

                creditos = ""

        # ==================================
        # INFORMES VISUALES
        # ==================================

        visuales = leer_json(
            VIDEOS / "informe_visuales_alerta.json",
            errores
        )

        presentacion = leer_json(
            VIDEOS / "informe_presentacion_alerta.json",
            errores
        )

        informe["tema"] = tema
        informe["titulo"] = titulo

        informe["palabras_guion"] = len(
            guion.split()
        )

        # ==================================
        # RESTOS DE IA
        # ==================================

        for nombre, texto in (
            ("guion", guion),
            ("titulo", titulo),
            ("descripcion", descripcion)
        ):

            if re.search(
                (
                    r"(?i)<think>|"
                    r"<\|im_start\|>|"
                    r"loading model|"
                    r"\btruncated\b"
                ),
                texto
            ):

                errores.append(
                    "Restos de IA o registro "
                    f"técnico en {nombre}"
                )

        # ==================================
        # LONGITUD DEL GUION
        # ==================================

        if guion:

            palabras = len(
                guion.split()
            )

            if not 40 <= palabras <= 160:

                errores.append(
                    "Guion fuera del margen "
                    "de seguridad "
                    "(40-160 palabras)"
                )

            elif not 70 <= palabras <= 105:

                avisos.append(
                    "Longitud de guion distinta "
                    "del objetivo de 70-95 palabras"
                )

        # ==================================
        # TITULO
        # ==================================

        if (
            titulo
            and not 12 <= len(titulo) <= 100
        ):

            errores.append(
                "Título fuera del margen "
                "de 12-100 caracteres"
            )

        # ==================================
        # DESCRIPCION
        # ==================================

        if (
            descripcion
            and not 30 <= len(descripcion) <= 5000
        ):

            errores.append(
                "Descripción fuera del margen "
                "de 30-5000 caracteres"
            )

        # ==================================
        # INFORME DE RECURSOS
        # ==================================

        if not visuales:

            errores.append(
                "El informe visual está "
                "vacío o incompleto"
            )

        else:

            if visuales.get(
                "canal"
            ) != "alerta_binaria":

                errores.append(
                    "El informe de visuales "
                    "pertenece a otro canal"
                )

            revisar_creditos(
                creditos,
                descripcion,
                visuales,
                errores,
                avisos
            )

        # ==================================
        # INFORME DE PRESENTACION
        # ==================================

        if not presentacion:

            errores.append(
                "El informe de presentación "
                "está vacío o incompleto"
            )

        else:

            if presentacion.get(
                "canal"
            ) != "alerta_binaria":

                errores.append(
                    "El informe de presentación "
                    "pertenece a otro canal"
                )

            gancho = presentacion.get(
                "gancho",
                {}
            )

            subtitulos = presentacion.get(
                "subtitulos",
                {}
            )

            if (
                not isinstance(
                    gancho,
                    dict
                )
                or not str(
                    gancho.get(
                        "texto",
                        ""
                    )
                ).strip()
            ):

                errores.append(
                    "No se registró "
                    "el gancho visual inicial"
                )

            if (
                not isinstance(
                    subtitulos,
                    dict
                )
                or not isinstance(
                    subtitulos.get(
                        "bloques"
                    ),
                    int
                )
                or subtitulos[
                    "bloques"
                ] < 1
            ):

                errores.append(
                    "No se registraron "
                    "subtítulos válidos"
                )

            if presentacion.get(
                "privacidad_modificada"
            ) is not False:

                avisos.append(
                    "Revisar si la fase "
                    "de presentación cambió "
                    "su configuración declarada"
                )

        # ==================================
        # NARRACION
        # ==================================

        if not AUDIO.is_file():

            errores.append(
                "Falta audio/narracion.wav"
            )

        else:

            with wave.open(
                str(AUDIO),
                "rb"
            ) as wav:

                duracion_audio = (
                    wav.getnframes()
                    / wav.getframerate()
                )

            informe[
                "duracion_audio"
            ] = round(
                duracion_audio,
                3
            )

            if not 8 <= duracion_audio <= 180:

                errores.append(
                    "Duración de narración "
                    "fuera de 8-180 segundos"
                )

        # ==================================
        # VIDEO FINAL
        # ==================================

        video = info_mp4(
            VIDEOS / "short.mp4"
        )

        informe["video"] = video

        # ==================================
        # RESOLUCION
        # ==================================

        if (
            video["ancho"],
            video["alto"]
        ) != (
            540,
            960
        ):

            errores.append(
                "Resolución inesperada "
                "del Short: 540x960"
            )

        # ==================================
        # CODECS
        # ==================================

        if (
            video["codec_video"] != "h264"
            or video["codec_audio"] != "aac"
        ):

            errores.append(
                "Códecs incorrectos: "
                "se requiere H.264 y AAC"
            )

        # ==================================
        # DURACION
        # ==================================

        if not 8 <= video["duracion"] <= 180:

            errores.append(
                "Duración final fuera "
                "de 8-180 segundos"
            )

        # ==================================
        # SINCRONIZACION
        # ==================================

        if (
            "duracion_audio" in informe
            and abs(
                video["duracion"]
                - informe["duracion_audio"]
            ) > 0.75
        ):

            errores.append(
                "Diferencia excesiva "
                "entre duración del WAV "
                "y del MP4"
            )

        # ==================================
        # AVISO DE RESOLUCION
        # ==================================

        if video["ancho"] < 720:

            avisos.append(
                "Resolución 540x960: "
                "considerar 720x1280 "
                "cuando sea viable"
            )

        # ==================================
        # CREAR FOTOGRAMAS
        # ==================================

        informe[
            "fotogramas_extraidos"
        ] = generar_contacto(
            VIDEOS / "short.mp4",
            video["duracion"],
            avisos
        )

        avisos.append(
            "Revisar manualmente texto, "
            "imágenes, minijuego "
            "y relevancia de las escenas"
        )

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        wave.Error,
        json.JSONDecodeError,
        subprocess.TimeoutExpired
    ) as error:

        errores.append(
            "Fallo de auditoría técnica: "
            + str(error)
        )

    # ======================================
    # RESULTADO FINAL
    # ======================================

    informe["estado"] = (
        "bloqueado"
        if errores
        else "apto_tecnicamente"
    )

    INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ),
        flush=True
    )

    if errores:

        raise SystemExit(
            "Short de Alerta Binaria "
            "bloqueado por control "
            "de calidad"
        )

    print(
        "Control técnico superado. "
        "Pendiente revisión editorial humana.",
        flush=True
    )


if __name__ == "__main__":
    main()
