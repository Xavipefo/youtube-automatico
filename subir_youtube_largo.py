"""
Subida PRIVADA de documentales de Dato Nebular.

Reutiliza la autenticacion del publicador de Shorts,
pero nunca su sistema de publicacion.

Comprueba el historial y los videos existentes
para reducir el riesgo de subidas duplicadas.
"""

import json
import os
import subprocess
import time

from datetime import datetime, timezone
from pathlib import Path

from googleapiclient.http import MediaFileUpload

from subir_youtube import (
    obtener_cliente_youtube,
    verificar_canal,
)


# ==========================================
# CONFIGURACION
# ==========================================

RAIZ = Path(__file__).resolve().parent

TRABAJO = RAIZ / "videos_largos" / "trabajo"

VIDEO = TRABAJO / "documental.mp4"
TITULO = TRABAJO / "titulo.txt"
DESCRIPCION = TRABAJO / "descripcion.txt"
MINIATURA = TRABAJO / "miniatura.jpg"

TEMA = TRABAJO / "tema.json"
CONTROL = TRABAJO / "control_calidad.json"
PRESENTACION = TRABAJO / "presentacion.json"

RESULTADO = (
    TRABAJO / "youtube_largo_resultado.json"
)

HISTORIAL = (
    RAIZ
    / "canales"
    / "dato_nebular"
    / "historial_largos.json"
)


# ==========================================
# LEER JSON
# ==========================================

def leer_json(ruta, defecto=None):

    if not ruta.is_file():
        return defecto

    return json.loads(
        ruta.read_text(
            encoding="utf-8"
        )
    )


# ==========================================
# GUARDAR RESULTADO
# ==========================================

def guardar_resultado(datos):

    RESULTADO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporal = RESULTADO.with_suffix(
        ".json.tmp"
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
        RESULTADO
    )


# ==========================================
# COMPROBAR ARCHIVOS Y SEGURIDAD
# ==========================================

def verificar_archivos():

    if os.environ.get(
        "CANAL", ""
    ).strip() != "dato_nebular":

        raise RuntimeError(
            "SEGURIDAD: solo se permite Dato Nebular."
        )

    # ======================================
    # COMPROBAR CREDENCIALES
    # ======================================

    for secreto in (
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_TOKEN",
        "YOUTUBE_CHANNEL_ID"
    ):

        if not os.environ.get(
            secreto, ""
        ).strip():

            raise RuntimeError(
                f"Falta la credencial {secreto}."
            )

    # ======================================
    # COMPROBAR ARCHIVOS NECESARIOS
    # ======================================

    archivos = (
        VIDEO,
        TITULO,
        DESCRIPCION,
        MINIATURA,
        TEMA,
        CONTROL,
        PRESENTACION
    )

    for ruta in archivos:

        if (
            not ruta.is_file()
            or not ruta.stat().st_size
        ):

            raise RuntimeError(
                f"Falta un archivo: {ruta}"
            )

    tema = leer_json(TEMA)
    control = leer_json(CONTROL)
    presentacion = leer_json(PRESENTACION)

    if not all(
        isinstance(x, dict)
        for x in (
            tema,
            control,
            presentacion
        )
    ):

        raise RuntimeError(
            "Metadatos incorrectos."
        )

    tema_id = str(
        tema.get("id", "")
    ).strip()

    if (
        not tema_id
        or not all(
            c.isalnum() or c == "-"
            for c in tema_id
        )
    ):

        raise RuntimeError(
            "Identificador de tema no valido."
        )

    # ======================================
    # COMPROBAR PREPARACION
    # ======================================

    if (
        presentacion.get("canal") != "dato_nebular"
        or presentacion.get("tema_id") != tema_id
        or presentacion.get(
            "privacidad_prevista"
        ) != "private"
        or presentacion.get(
            "revision_manual_obligatoria"
        ) is not True
        or control.get(
            "montaje_generado"
        ) is not True
        or control.get(
            "presentacion_generada"
        ) is not True
    ):

        raise RuntimeError(
            "El documental no supera "
            "el control de preparacion."
        )

    # ======================================
    # VALIDAR TITULO Y DESCRIPCION
    # ======================================

    titulo = TITULO.read_text(
        encoding="utf-8"
    ).strip()

    descripcion = DESCRIPCION.read_text(
        encoding="utf-8"
    ).strip()

    if (
        not 10 <= len(titulo) <= 100
        or "\n" in titulo
    ):

        raise RuntimeError(
            "Titulo no valido."
        )

    if (
        not descripcion
        or len(
            descripcion.encode("utf-8")
        ) > 5000
    ):

        raise RuntimeError(
            "Descripcion no valida o excesiva."
        )

    if (
        MINIATURA.stat().st_size
        >= 2 * 1024 * 1024
    ):

        raise RuntimeError(
            "La miniatura supera 2 MB."
        )

    # ======================================
    # VALIDAR VIDEO
    # ======================================

    datos = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                (
                    "format=duration:"
                    "stream=codec_type,codec_name,width,height"
                ),
                "-of",
                "json",
                str(VIDEO),
            ],
            text=True
        )
    )

    duracion = float(
        datos.get(
            "format", {}
        ).get(
            "duration", 0
        )
    )

    videos = [
        s for s in datos.get("streams", [])
        if s.get("codec_type") == "video"
    ]

    audios = [
        s for s in datos.get("streams", [])
        if s.get("codec_type") == "audio"
    ]

    if (
        not 599.5 <= duracion <= 900.5
        or len(videos) != 1
        or len(audios) != 1
        or videos[0].get("codec_name") != "h264"
        or (
            videos[0].get("width"),
            videos[0].get("height")
        ) != (1280, 720)
        or audios[0].get("codec_name") != "aac"
    ):

        raise RuntimeError(
            "Video incorrecto: duracion, "
            "resolucion o codificacion."
        )

    # ======================================
    # COMPROBAR HISTORIAL
    # ======================================

    historial = leer_json(
        HISTORIAL,
        []
    )

    if not isinstance(
        historial,
        list
    ):

        raise RuntimeError(
            "Historial de documentales invalido."
        )

    for elemento in historial:

        if isinstance(
            elemento,
            str
        ):

            identificador = elemento

        elif isinstance(
            elemento,
            dict
        ):

            identificador = elemento.get(
                "id"
            )

        else:

            continue

        if identificador == tema_id:

            raise RuntimeError(
                "Este tema ya esta registrado. "
                "No se subira de nuevo."
            )

    # Identificador interno del documental.

    etiqueta = (
        "dn-largo-" + tema_id
    )

    return (
        tema_id,
        titulo,
        descripcion,
        etiqueta
    )


# ==========================================
# COMPROBAR PRIVACIDAD
# ==========================================

def comprobar_privacidad(
    youtube,
    video_id
):

    for intento in range(3):

        respuesta = youtube.videos().list(
            part="status",
            id=video_id
        ).execute()

        items = respuesta.get(
            "items",
            []
        )

        if len(items) == 1:

            privacidad = (
                items[0]
                .get("status", {})
                .get("privacyStatus")
            )

            if privacidad == "private":
                return True

            if privacidad in (
                "public",
                "unlisted"
            ):

                raise RuntimeError(
                    "ALERTA: YouTube no devuelve "
                    "privacidad PRIVATE. "
                    "Revisar YouTube Studio."
                )

        if intento < 2:
            time.sleep(3)

    raise RuntimeError(
        "No se ha podido verificar que "
        "el video sea privado. "
        "Comprueba YouTube Studio "
        "antes de repetir."
    )


# ==========================================
# BUSCAR PUBLICACIONES ANTERIORES
# ==========================================

def buscar_publicacion_previa(
    youtube,
    etiqueta,
    titulo
):

    # ======================================
    # OBTENER LISTA DE SUBIDAS DEL CANAL
    # ======================================

    canales = youtube.channels().list(
        part="contentDetails",
        mine=True
    ).execute()

    items = canales.get(
        "items",
        []
    )

    if len(items) != 1:

        raise RuntimeError(
            "No se puede verificar "
            "la lista de subidas del canal."
        )

    uploads = (
        items[0]
        .get("contentDetails", {})
        .get("relatedPlaylists", {})
        .get("uploads")
    )

    if not uploads:

        raise RuntimeError(
            "No se encontro la lista "
            "de videos subidos."
        )

    # ======================================
    # EXAMINAR HASTA 500 VIDEOS
    # ======================================

    pagina = None

    for _ in range(10):

        parametros = {
            "part": "contentDetails",
            "playlistId": uploads,
            "maxResults": 50
        }

        if pagina:

            parametros["pageToken"] = (
                pagina
            )

        respuesta = youtube.playlistItems().list(
            **parametros
        ).execute()

        ids = [

            x.get(
                "contentDetails",
                {}
            ).get(
                "videoId"
            )

            for x in respuesta.get(
                "items",
                []
            )

        ]

        ids = [
            x
            for x in ids
            if x
        ]

        # ==================================
        # OBTENER DETALLES DE CADA VIDEO
        # ==================================

        if ids:

            videos = youtube.videos().list(
                part="snippet,status",
                id=",".join(ids)
            ).execute().get(
                "items",
                []
            )

            for video in videos:

                snippet = video.get(
                    "snippet",
                    {}
                )

                etiquetas = [

                    t.casefold()

                    for t in snippet.get(
                        "tags",
                        []
                    )

                ]

                mismo_tema = (
                    etiqueta.casefold()
                    in etiquetas
                )

                mismo_titulo = (
                    snippet.get("title")
                    == titulo
                )

                if (
                    mismo_tema
                    or mismo_titulo
                ):

                    return (
                        video["id"],
                        video.get(
                            "status",
                            {}
                        ).get(
                            "privacyStatus"
                        )
                    )

        pagina = respuesta.get(
            "nextPageToken"
        )

        if not pagina:
            break

    return None, None


# ==========================================
# APLICAR MINIATURA
# ==========================================

def aplicar_miniatura(
    youtube,
    video_id
):

    try:

        from seguridad_multimedia import exigir_miniatura
        exigir_miniatura(VIDEO, MINIATURA, "dato_nebular", "largo")
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(
                str(MINIATURA),
                mimetype="image/jpeg"
            )
        ).execute()

        return True

    except Exception as error:

        print(
            "AVISO: miniatura pendiente "
            "de revision:",
            str(error)[:350],
            flush=True
        )

        return False


# ==========================================
# PUBLICACION PRINCIPAL
# ==========================================

def main():

    (
        tema_id,
        titulo,
        descripcion,
        etiqueta
    ) = verificar_archivos()

    # ======================================
    # AUTENTICACION E IDENTIDAD DEL CANAL
    # ======================================

    youtube = obtener_cliente_youtube()

    verificar_canal(
        youtube,
        "dato_nebular"
    )

    # ======================================
    # COMPROBAR RESULTADOS LOCALES
    # ======================================

    anterior = leer_json(
        RESULTADO,
        {}
    )

    if (
        isinstance(anterior, dict)
        and anterior.get("video_id")
    ):

        raise RuntimeError(
            "Ya existe un ID de subida: "
            + anterior["video_id"]
            + ". Comprueba YouTube Studio."
        )

    # ======================================
    # BUSCAR DUPLICADOS EN YOUTUBE
    # ======================================

    print(
        "Buscando documentales anteriores...",
        flush=True
    )

    (
        previo_id,
        previo_privacidad
    ) = buscar_publicacion_previa(
        youtube,
        etiqueta,
        titulo
    )

    if previo_id:

        # ==================================
        # SI EL VIDEO NO ESTA PRIVADO
        # ==================================

        if previo_privacidad != "private":

            raise RuntimeError(
                "Se encontro un video anterior "
                "con el mismo tema o titulo "
                "que no esta privado. "
                "Revisalo en YouTube Studio: "
                + previo_id
            )

        # ==================================
        # REUTILIZAR SUBIDA PRIVADA EXISTENTE
        # ==================================

        resultado = {

            "canal": "dato_nebular",

            "tema_id": tema_id,

            "video_id": previo_id,

            "url": (
                "https://www.youtube.com/watch?v="
                + previo_id
            ),

            "privacidad_solicitada": "private",

            "privacidad_verificada": True,

            "miniatura_aplicada": (
                aplicar_miniatura(
                    youtube,
                    previo_id
                )
            ),

            "subido_utc": datetime.now(
                timezone.utc
            ).isoformat(),

            "reutilizado_por_duplicado": True

        }

        guardar_resultado(
            resultado
        )

        print(
            "El documental YA EXISTIA "
            "en privado. No se ha duplicado.",
            flush=True
        )

        print(
            resultado["url"],
            flush=True
        )

        return

    # ======================================
    # PREPARAR NUEVA SUBIDA
    # ======================================

    print(
        "NUEVA SUBIDA PRIVADA:",
        titulo,
        flush=True
    )

    cuerpo = {

        "snippet": {

            "title": titulo,

            "description": descripcion,

            "categoryId": "28",

            "defaultLanguage": "es",

            "tags": [
                "Dato Nebular",
                "ciencia",
                "documental",
                etiqueta
            ]

        },

        "status": {

            "privacyStatus": "private",

            "selfDeclaredMadeForKids": False

        }

    }

    # ======================================
    # PREPARAR ARCHIVO DE VIDEO
    # ======================================

    from seguridad_multimedia import exigir_evidencia
    exigir_evidencia(VIDEO, "dato_nebular", "largo")
    from seguridad_multimedia import exigir_miniatura
    exigir_miniatura(VIDEO, MINIATURA, "dato_nebular", "largo")

    media = MediaFileUpload(
        str(VIDEO),
        mimetype="video/mp4",
        chunksize=8 * 1024 * 1024,
        resumable=True
    )

    peticion = youtube.videos().insert(
        part="snippet,status",
        body=cuerpo,
        media_body=media
    )

    # ======================================
    # SUBIR VIDEO
    # ======================================

    respuesta = None

    while respuesta is None:

        progreso, respuesta = (
            peticion.next_chunk(
                num_retries=3
            )
        )

        if progreso:

            print(
                f"Subida: "
                f"{100 * progreso.progress():.1f}%",
                flush=True
            )

    video_id = (
        respuesta.get("id")
        if isinstance(respuesta, dict)
        else None
    )

    if not video_id:

        raise RuntimeError(
            "La API no devolvio el ID. "
            "Antes de repetir, comprueba "
            "YouTube Studio."
        )

    # ======================================
    # GUARDAR ID INMEDIATAMENTE
    # ======================================

    resultado = {

        "canal": "dato_nebular",

        "tema_id": tema_id,

        "video_id": video_id,

        "url": (
            "https://www.youtube.com/watch?v="
            + video_id
        ),

        "privacidad_solicitada": "private",

        "privacidad_verificada": False,

        "miniatura_aplicada": False,

        "subido_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "reutilizado_por_duplicado": False

    }

    guardar_resultado(
        resultado
    )

    print(
        "YouTube ha recibido el video:",
        resultado["url"],
        flush=True
    )

    # ======================================
    # CONFIRMAR PRIVACIDAD
    # ======================================

    comprobar_privacidad(
        youtube,
        video_id
    )

    resultado["privacidad_verificada"] = (
        True
    )

    guardar_resultado(
        resultado
    )

    # ======================================
    # APLICAR MINIATURA
    # ======================================

    resultado["miniatura_aplicada"] = (
        aplicar_miniatura(
            youtube,
            video_id
        )
    )

    guardar_resultado(
        resultado
    )

    # ======================================
    # RESULTADO
    # ======================================

    print(
        "CONFIRMADO: documental PRIVADO, "
        "pendiente de revision manual.",
        flush=True
    )

    print(
        resultado["url"],
        flush=True
    )


if __name__ == "__main__":
    main()
