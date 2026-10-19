
import json
import os
import re
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
]

VIDEO = Path("videos/short.mp4")
MINIATURA = Path("videos/miniatura.jpg")
GUION = Path("guiones/guion.txt")
TITULO = Path("guiones/titulo.txt")


def leer_secreto(nombre):
    valor = os.environ.get(nombre, "").strip()

    if not valor:
        raise RuntimeError(
            f"Falta el secreto {nombre} en GitHub Actions."
        )

    return valor


def main():
    if not VIDEO.is_file() or VIDEO.stat().st_size == 0:
        raise RuntimeError("No existe un video valido.")

    datos_cliente = json.loads(
        leer_secreto("YOUTUBE_CLIENT_SECRET")
    )

    datos_token = json.loads(
        leer_secreto("YOUTUBE_TOKEN")
    )

    canal_esperado = leer_secreto("YOUTUBE_CHANNEL_ID")

    cliente = (
        datos_cliente.get("installed")
        or datos_cliente.get("web")
    )

    if not cliente:
        raise RuntimeError("Cliente OAuth no valido.")

    credenciales = Credentials.from_authorized_user_info(
        datos_token,
        scopes=SCOPES
    )

    if not credenciales.valid:
        if not credenciales.refresh_token:
            raise RuntimeError("Falta el refresh token.")

        credenciales.refresh(Request())

    youtube = build(
        "youtube",
        "v3",
        credentials=credenciales,
        cache_discovery=False
    )

    respuesta = youtube.channels().list(
        part="snippet",
        mine=True
    ).execute()

    canales = respuesta.get("items", [])

    if not canales:
        raise RuntimeError("No se encontro el canal.")

    canal = canales[0]
    nombre = canal["snippet"]["title"]
    canal_real = canal["id"]

    print("Canal autorizado:", nombre)
    print("ID del canal:", canal_real)

    if canal_real != canal_esperado:
        raise RuntimeError(
            "SEGURIDAD: canal incorrecto. Subida cancelada."
        )

    guion = (
        GUION.read_text(encoding="utf-8").strip()
        if GUION.is_file()
        else ""
    )

    if TITULO.is_file():
        titulo = TITULO.read_text(
            encoding="utf-8"
        ).strip()
    else:
        primera_frase = re.split(
            r"[.!?\n]", guion, maxsplit=1
        )[0].strip()

        titulo = (
            primera_frase
            if 12 <= len(primera_frase) <= 75
            else "Una curiosidad cientifica sorprendente"
        )

    titulo = titulo[:90].strip()

    if not titulo:
        raise RuntimeError("El titulo esta vacio.")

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
                "shorts"
            ]
        },
        "status": {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": False
        }
    }

    print("Titulo:", titulo)
    print("Privacidad: private")
    print("Iniciando subida...")

    media = MediaFileUpload(
        str(VIDEO),
        mimetype="video/mp4",
        chunksize=5 * 1024 * 1024,
        resumable=True
    )

    solicitud = youtube.videos().insert(
        part="snippet,status",
        body=cuerpo,
        media_body=media
    )

    respuesta_subida = None

    while respuesta_subida is None:
        progreso, respuesta_subida = solicitud.next_chunk()

        if progreso:
            print(
                f"Subida: {progreso.progress() * 100:.1f}%"
            )

    video_id = respuesta_subida["id"]

    print("Video subido correctamente.")
    print("Enlace: https://www.youtube.com/watch?v=" + video_id)

    # Intentar establecer miniatura personalizada.
    if MINIATURA.is_file():
        try:
            media_miniatura = MediaFileUpload(
                str(MINIATURA),
                mimetype="image/jpeg",
                resumable=False
            )

            youtube.thumbnails().set(
                videoId=video_id,
                media_body=media_miniatura
            ).execute()

            print("Miniatura subida correctamente.")

        except HttpError as error:
            print(
                "AVISO: YouTube no ha permitido "
                "establecer la miniatura."
            )
            print("Detalle:", str(error)[:1500])
            print(
                "El video ya esta subido; "
                "no se repetira la subida."
            )
    else:
        print("AVISO: No se encontro miniatura.")

    print("Proceso de subida finalizado.")


if __name__ == "__main__":
    main()
