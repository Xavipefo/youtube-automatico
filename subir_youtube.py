
import json
import os
import re
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

VIDEO = Path("videos/short.mp4")
GUION = Path("guiones/guion.txt")


def leer_secreto(nombre):
    valor = os.environ.get(nombre, "").strip()

    if not valor:
        raise RuntimeError(
            f"Falta el secreto {nombre} en GitHub Actions."
        )

    return valor


def main():
    if not VIDEO.is_file():
        raise FileNotFoundError(
            "No se encuentra videos/short.mp4"
        )

    if VIDEO.stat().st_size == 0:
        raise RuntimeError("El video esta vacio.")

    # Leer secretos de GitHub
    datos_cliente = json.loads(
        leer_secreto("YOUTUBE_CLIENT_SECRET")
    )

    datos_token = json.loads(
        leer_secreto("YOUTUBE_TOKEN")
    )

    canal_esperado = leer_secreto(
        "YOUTUBE_CHANNEL_ID"
    )

    # Validar las credenciales
    cliente = (
        datos_cliente.get("installed")
        or datos_cliente.get("web")
    )

    if not cliente:
        raise RuntimeError(
            "El JSON del cliente OAuth no es valido."
        )

    credenciales = Credentials.from_authorized_user_info(
        datos_token,
        scopes=SCOPES
    )

    # Renovar el token de acceso cuando sea necesario
    if not credenciales.valid:
        if not credenciales.refresh_token:
            raise RuntimeError(
                "Falta el refresh token. "
                "Hay que autorizar YouTube otra vez."
            )

        credenciales.refresh(Request())

    youtube = build(
        "youtube",
        "v3",
        credentials=credenciales,
        cache_discovery=False
    )

    # Comprobar el canal antes de subir
    respuesta = youtube.channels().list(
        part="snippet",
        mine=True
    ).execute()

    canales = respuesta.get("items", [])

    if not canales:
        raise RuntimeError(
            "No se ha encontrado el canal autorizado."
        )

    canal = canales[0]
    nombre = canal["snippet"]["title"]
    canal_real = canal["id"]

    print("Canal autorizado:", nombre)
    print("ID del canal:", canal_real)

    if canal_real != canal_esperado:
        raise RuntimeError(
            "SEGURIDAD: el canal autorizado no coincide "
            "con YOUTUBE_CHANNEL_ID. Subida cancelada."
        )

    # Crear titulo a partir del guion
    if GUION.is_file():
        guion = GUION.read_text(
            encoding="utf-8"
        ).strip()
    else:
        guion = ""

    primera_frase = re.split(
        r"[.!?\n]",
        guion,
        maxsplit=1
    )[0].strip()

    if 12 <= len(primera_frase) <= 75:
        titulo = primera_frase
    else:
        titulo = "Una curiosidad cientifica sorprendente"

    titulo = titulo[:85].strip() + " #Shorts"

    descripcion = (
        "Descubre una nueva curiosidad cientifica "
        "con Dato Nebular.\n\n"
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
    print(
        "Enlace: https://www.youtube.com/watch?v="
        + video_id
    )


if __name__ == "__main__":
    main()
