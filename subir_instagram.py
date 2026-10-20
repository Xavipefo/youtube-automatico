
import json
import os
import sys
import time
from pathlib import Path

import requests


RAIZ = Path(__file__).resolve().parent

DESCRIPCION = RAIZ / "guiones/descripcion.txt"
RESULTADO = RAIZ / "guiones/instagram_resultado.json"

API = "https://graph.instagram.com/v24.0"

CANALES = {
    "dato_nebular": "Dato Nebular",
    "alerta_binaria": "Alerta Binaria",
}


def secreto(nombre):
    valor = os.environ.get(nombre, "").strip()

    if not valor:
        raise RuntimeError(
            f"Falta la variable {nombre}"
        )

    return valor


def peticion(metodo, ruta, token, datos=None):
    url = API + ruta

    cabeceras = {
        "Authorization": f"Bearer {token}"
    }

    respuesta = requests.request(
        metodo,
        url,
        headers=cabeceras,
        data=datos if metodo == "POST" else None,
        params=datos if metodo == "GET" else None,
        timeout=60,
    )

    try:
        contenido = respuesta.json()
    except ValueError:
        raise RuntimeError(
            "Instagram devolvió una respuesta no válida."
        )

    if not respuesta.ok or "error" in contenido:
        detalle = contenido.get("error", {})
        mensaje = detalle.get(
            "message",
            "Error desconocido"
        )

        raise RuntimeError(
            f"Error de Instagram: {mensaje}"
        )

    return contenido


def verificar_cuenta(token, cuenta_esperada, canal):
    print("Verificando cuenta de Instagram...")

    respuesta = peticion(
        "GET",
        "/me",
        token,
        {
            "fields": "id,username"
        },
    )

    cuenta_real = str(
        respuesta.get("id", "")
    )

    usuario = respuesta.get(
        "username", ""
    )

    print("Usuario autorizado:", usuario)
    print("ID autorizado:", cuenta_real)

    if cuenta_real != cuenta_esperada:
        raise RuntimeError(
            "SEGURIDAD: la cuenta de Instagram "
            "no coincide. Publicación cancelada."
        )

    # Protección adicional: vincular cada canal
    # a su nombre de usuario esperado.
    variable_usuario = (
        "INSTAGRAM_USERNAME_"
        + canal.upper()
    )

    usuario_esperado = os.environ.get(
        variable_usuario, ""
    ).strip().lstrip("@")

    if not usuario_esperado:
        raise RuntimeError(
            "Falta el nombre de usuario esperado: "
            + variable_usuario
        )

    if usuario.casefold() != usuario_esperado.casefold():
        raise RuntimeError(
            "SEGURIDAD: nombre de usuario "
            "de Instagram incorrecto."
        )

    print("Identidad de Instagram verificada.")


def crear_contenedor(token, cuenta_id, video_url, texto):
    print("Creando Reel en Instagram...")

    respuesta = peticion(
        "POST",
        f"/{cuenta_id}/media",
        token,
        {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": texto,
            "share_to_feed": "true",
        },
    )

    contenedor_id = respuesta.get("id")

    if not contenedor_id:
        raise RuntimeError(
            "Instagram no devolvió ID del contenedor."
        )

    return contenedor_id


def esperar_procesamiento(token, contenedor_id):
    print("Esperando procesamiento del vídeo...")

    for intento in range(1, 31):
        respuesta = peticion(
            "GET",
            f"/{contenedor_id}",
            token,
            {
                "fields": "status_code,status"
            },
        )

        estado = respuesta.get(
            "status_code", ""
        )

        print(
            f"Comprobación {intento}/30: {estado}",
            flush=True,
        )

        if estado == "FINISHED":
            return

        if estado in ("ERROR", "EXPIRED"):
            raise RuntimeError(
                "Instagram no pudo procesar el vídeo: "
                + str(respuesta.get("status", estado))
            )

        time.sleep(10)

    raise TimeoutError(
        "Instagram tardó demasiado en procesar el Reel."
    )


def publicar_reel(token, cuenta_id, contenedor_id):
    print("Publicando Reel...")

    respuesta = peticion(
        "POST",
        f"/{cuenta_id}/media_publish",
        token,
        {
            "creation_id": contenedor_id
        },
    )

    publicacion_id = respuesta.get("id")

    if not publicacion_id:
        raise RuntimeError(
            "Instagram no confirmó la publicación."
        )

    return publicacion_id


def guardar_resultado(canal, publicacion_id):
    RESULTADO.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    RESULTADO.write_text(
        json.dumps(
            {
                "canal": canal,
                "publicacion_id": publicacion_id,
                "publicado": True,
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )


def main():
    canal = os.environ.get(
        "CANAL", ""
    ).strip()

    if canal not in CANALES:
        raise RuntimeError(
            "No se ha configurado un canal válido."
        )

    if len(sys.argv) != 2:
        raise RuntimeError(
            "Uso: python subir_instagram.py URL_DEL_VIDEO"
        )

    video_url = sys.argv[1].strip()

    if not video_url.startswith("https://"):
        raise RuntimeError(
            "Instagram necesita una URL HTTPS."
        )

    if not DESCRIPCION.is_file():
        raise FileNotFoundError(
            "Falta guiones/descripcion.txt"
        )

    descripcion = DESCRIPCION.read_text(
        encoding="utf-8"
    ).strip()

    if not descripcion:
        raise RuntimeError(
            "La descripción está vacía."
        )

    token = secreto("INSTAGRAM_ACCESS_TOKEN")
    cuenta_id = secreto("INSTAGRAM_USER_ID")

    if RESULTADO.exists():
        RESULTADO.unlink()

    print("==============================")
    print("PUBLICACIÓN EN INSTAGRAM")
    print("Canal:", CANALES[canal])
    print("==============================")

    verificar_cuenta(
        token,
        cuenta_id,
        canal,
    )

    contenedor_id = crear_contenedor(
        token,
        cuenta_id,
        video_url,
        descripcion[:2200],
    )

    esperar_procesamiento(
        token,
        contenedor_id,
    )

    publicacion_id = publicar_reel(
        token,
        cuenta_id,
        contenedor_id,
    )

    guardar_resultado(
        canal,
        publicacion_id,
    )

    print("Reel publicado correctamente.")
    print("ID:", publicacion_id)


if __name__ == "__main__":
    main()
