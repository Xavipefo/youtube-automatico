
import json
import os
import re
import time
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError


# ==========================================
# CONFIGURACION
# ==========================================

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
]

VIDEO = Path("videos/short.mp4")
MINIATURA = Path("videos/miniatura.jpg")
GUION = Path("guiones/guion.txt")
TITULO = Path("guiones/titulo.txt")


# ==========================================
# SECRETOS DE GITHUB
# ==========================================

def leer_secreto(nombre):
    valor = os.environ.get(nombre, "").strip()

    if not valor:
        raise RuntimeError(
            f"Falta el secreto {nombre} en GitHub Actions."
        )

    return valor


# ==========================================
# VERIFICAR MINIATURA
# ==========================================

def verificar_miniatura(youtube, video_id):
    print("Comprobando miniatura en YouTube...")

    # YouTube puede tardar en procesar la imagen.
    for intento in range(1, 4):
        try:
            respuesta = youtube.videos().list(
                part="snippet",
                id=video_id,
            ).execute()

            videos = respuesta.get("items", [])

            if not videos:
                print(
                    "AVISO: El video todavia no aparece "
                    "en la consulta de verificacion."
                )
            else:
                miniaturas = (
                    videos[0]
                    .get("snippet", {})
                    .get("thumbnails", {})
                )

                if miniaturas:
                    print(
                        "YouTube devuelve miniaturas "
                        "para este video:"
                    )

                    for tipo, datos in miniaturas.items():
                        print(
                            f"  {tipo}: "
                            f"{datos.get('url', 'sin URL')}"
                        )

                    print(
                        "AVISO: La API devuelve URLs, "
                        "pero esto no confirma que "
                        "la portada personalizada "
                        "se muestre en Shorts."
                    )

                    return

                print(
                    "AVISO: YouTube aun no devuelve "
                    "miniaturas para este video."
                )

        except HttpError as error:
            print(
                "AVISO: Error al consultar miniatura:",
                str(error)[:1000],
            )

        if intento < 3:
            print("Esperando 10 segundos...")
            time.sleep(10)

    print(
        "AVISO: No se pudo verificar la "
        "disponibilidad de miniaturas."
    )


# ==========================================
# SUBIR MINIATURA
# ==========================================

def subir_miniatura(youtube, video_id):
    if not MINIATURA.is_file():
        print("AVISO: No se encontro miniatura.")
        return

    if MINIATURA.stat().st_size == 0:
        print("AVISO: La miniatura esta vacia.")
        return

    try:
        from PIL import Image

        with Image.open(MINIATURA) as imagen:
            ancho, alto = imagen.size
            formato = imagen.format

        print(
            f"Miniatura local: {ancho} x {alto}, "
            f"formato {formato}"
        )

        if formato != "JPEG":
            print(
                "AVISO: La imagen no tiene "
                "formato JPEG."
            )

        media_miniatura = MediaFileUpload(
            str(MINIATURA),
            mimetype="image/jpeg",
            resumable=False,
        )

        respuesta = youtube.thumbnails().set(
            videoId=video_id,
            media_body=media_miniatura,
        ).execute()

        print(
            "YouTube ha aceptado la solicitud "
            "de subida de miniatura."
        )

        print(
            "Respuesta de thumbnails.set:",
            json.dumps(
                respuesta,
                ensure_ascii=False,
            )[:1500],
        )

        # Consultar las miniaturas que devuelve la API.
        verificar_miniatura(youtube, video_id)

    except HttpError as error:
        print(
            "AVISO: YouTube ha rechazado "
            "la solicitud de miniatura."
        )
        print("Detalle:", str(error)[:1500])
        print(
            "El video ya esta subido; "
            "no se repetira la subida."
        )

    except Exception as error:
        print(
            "AVISO: Error procesando miniatura:",
            str(error)[:1000],
        )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():
    if not VIDEO.is_file() or VIDEO.stat().st_size == 0:
        raise RuntimeError("No existe un video valido.")

    datos_cliente = json.loads(
        leer_secreto("YOUTUBE_CLIENT_SECRET")
    )

    datos_token = json.loads(
        leer_secreto("YOUTUBE_TOKEN")
    )

    canal_esperado = leer_secreto(
        "YOUTUBE_CHANNEL_ID"
    )

    cliente = (
        datos_cliente.get("installed")
        or datos_cliente.get("web")
    )

    if not cliente:
        raise RuntimeError("Cliente OAuth no valido.")

    credenciales = Credentials.from_authorized_user_info(
        datos_token,
        scopes=SCOPES,
    )

    if not credenciales.valid:
        if not credenciales.refresh_token:
            raise RuntimeError(
                "Falta el refresh token."
            )

        credenciales.refresh(Request())

    youtube = build(
        "youtube",
        "v3",
        credentials=credenciales,
        cache_discovery=False,
    )

    # Verificar canal autorizado
    respuesta = youtube.channels().list(
        part="snippet",
        mine=True,
    ).execute()

    canales = respuesta.get("items", [])

    if not canales:
        raise RuntimeError(
            "No se encontro el canal."
        )

    canal = canales[0]
    nombre = canal["snippet"]["title"]
    canal_real = canal["id"]

    print("Canal autorizado:", nombre)
    print("ID del canal:", canal_real)

    if canal_real != canal_esperado:
        raise RuntimeError(
            "SEGURIDAD: canal incorrecto. "
            "Subida cancelada."
        )

    # Leer guion
    guion = (
        GUION.read_text(
            encoding="utf-8"
        ).strip()
        if GUION.is_file()
        else ""
    )

    # Leer titulo generado con IA
    if TITULO.is_file():
        titulo = TITULO.read_text(
            encoding="utf-8"
        ).strip()
    else:
        primera_frase = re.split(
            r"[.!?\n]",
            guion,
            maxsplit=1,
        )[0].strip()

        titulo = (
            primera_frase
            if 12 <= len(primera_frase) <= 75
            else "Una curiosidad cientifica sorprendente"
        )

    titulo = titulo[:90].strip()

    if not titulo:
        raise RuntimeError(
            "El titulo esta vacio."
        )

    # Preparar descripcion
    descripcion = (
        "¿Te apasiona descubrir curiosidades cientificas?\n"
        "Suscribete a Dato Nebular para descubrir algo nuevo.\n\n"
        + guion[:3500]
        + "\n\n#Shorts #Ciencia #Curiosidades"
    )

    cuerpo = {
        "snippet": {
            "title": titulo,
            "description": descripcion,
            "categoryId": "28",
            "tags": [
                "Dato Nebular",
                "ciencia",
                "curiosidades",
                "shorts",
            ],
        },
        "status": {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": False,
        },
    }

    print("Titulo:", titulo)
    print("Privacidad: private")
    print("Iniciando subida...")

    # Subir video
    media = MediaFileUpload(
        str(VIDEO),
        mimetype="video/mp4",
        chunksize=5 * 1024 * 1024,
        resumable=True,
    )

    solicitud = youtube.videos().insert(
        part="snippet,status",
        body=cuerpo,
        media_body=media,
    )

    respuesta_subida = None

    while respuesta_subida is None:
        progreso, respuesta_subida = (
            solicitud.next_chunk()
        )

        if progreso:
            print(
                f"Subida: "
                f"{progreso.progress() * 100:.1f}%"
            )

    video_id = respuesta_subida["id"]

    print("Video subido correctamente.")
    print(
        "Enlace: https://www.youtube.com/watch?v="
        + video_id
    )

    # Subir y comprobar miniatura
    subir_miniatura(youtube, video_id)

    print("Proceso de subida finalizado.")


if __name__ == "__main__":
    main()
