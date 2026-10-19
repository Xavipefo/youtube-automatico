
import os
import sys
import time
import requests

API_VERSION = "v25.0"
BASE_URL = f"https://graph.instagram.com/{API_VERSION}"

TOKEN = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
USER_ID = os.environ.get("INSTAGRAM_USER_ID", "").strip()


def consultar_api(metodo, ruta, datos=None):
    url = f"{BASE_URL}/{ruta}"
    cabeceras = {"Authorization": f"Bearer {TOKEN}"}

    if metodo == "POST":
        respuesta = requests.post(
            url, headers=cabeceras, data=datos, timeout=90
        )
    else:
        respuesta = requests.get(
            url, headers=cabeceras, params=datos, timeout=90
        )

    try:
        resultado = respuesta.json()
    except ValueError:
        raise RuntimeError(
            f"Instagram devolvio HTTP {respuesta.status_code}"
        )

    if not respuesta.ok:
        error = resultado.get("error", {})
        mensaje = error.get("message", "Error desconocido")
        codigo = error.get("code", "?")
        raise RuntimeError(
            f"Instagram API, codigo {codigo}: {mensaje}"
        )

    return resultado


def obtener_descripcion():
    ruta_descripcion = "guiones/descripcion.txt"

    if os.path.isfile(ruta_descripcion):
        with open(
            ruta_descripcion,
            "r",
            encoding="utf-8",
        ) as archivo:
            descripcion = archivo.read().strip()

        if descripcion:
            print(
                "Usando descripcion automatica de IA.",
                flush=True,
            )
            return descripcion[:2200]

    ruta_titulo = "guiones/titulo.txt"

    if os.path.isfile(ruta_titulo):
        with open(
            ruta_titulo,
            "r",
            encoding="utf-8",
        ) as archivo:
            titulo = archivo.read().strip()
    else:
        titulo = "Un nuevo dato sorprendente"

    print(
        "AVISO: Usando descripcion tradicional.",
        flush=True,
    )

    return (
        f"🌌 {titulo}\n\n"
        "Descubre mas curiosidades sobre ciencia, "
        "naturaleza y el universo.\n\n"
        "🚀 Siguenos en @datonebular para descubrir "
        "algo nuevo cada dia.\n\n"
        "#DatoNebular #Ciencia #Curiosidades "
        "#Divulgacion #SabiasQue #Reels"
    )


def crear_contenedor(url_video):
    print("Creando Reel en Instagram...", flush=True)

    resultado = consultar_api(
        "POST",
        f"{USER_ID}/media",
        {
            "media_type": "REELS",
            "video_url": url_video,
            "caption": obtener_descripcion(),
            "share_to_feed": "true",
        },
    )

    contenedor_id = resultado.get("id")

    if not contenedor_id:
        raise RuntimeError("No se recibio ID del contenedor.")

    print("Contenedor:", contenedor_id, flush=True)
    return contenedor_id


def esperar_procesamiento(contenedor_id):
    for intento in range(1, 11):
        resultado = consultar_api(
            "GET",
            contenedor_id,
            {"fields": "status_code,status"},
        )

        estado = resultado.get("status_code", "UNKNOWN")
        print(f"Procesamiento {intento}/10: {estado}", flush=True)

        if estado == "FINISHED":
            return

        if estado in ("ERROR", "EXPIRED"):
            raise RuntimeError(
                "Instagram no pudo procesar el Reel: "
                + str(resultado.get("status", estado))
            )

        if intento < 10:
            time.sleep(30)

    raise RuntimeError(
        "Tiempo de procesamiento agotado. "
        f"Contenedor pendiente: {contenedor_id}"
    )


def publicar(contenedor_id):
    print("Publicando Reel en Instagram...", flush=True)

    resultado = consultar_api(
        "POST",
        f"{USER_ID}/media_publish",
        {"creation_id": contenedor_id},
    )

    reel_id = resultado.get("id")

    if not reel_id:
        raise RuntimeError(
            "Instagram no confirmo la publicacion."
        )

    print("Reel publicado. ID:", reel_id, flush=True)

    try:
        detalles = consultar_api(
            "GET",
            reel_id,
            {"fields": "permalink"},
        )
        enlace = detalles.get("permalink")
        if enlace:
            print("Enlace:", enlace, flush=True)
    except Exception as error:
        print("No se pudo obtener el enlace:", error)

    return reel_id


def main():
    if not TOKEN or not USER_ID:
        raise RuntimeError(
            "Faltan los secretos de Instagram."
        )

    if len(sys.argv) < 2:
        raise RuntimeError(
            "Uso: python subir_instagram.py URL_VIDEO"
        )

    url_video = sys.argv[1].strip()

    if not url_video.startswith("https://"):
        raise RuntimeError(
            "La URL debe comenzar por https://"
        )

    contenedor_id = crear_contenedor(url_video)
    esperar_procesamiento(contenedor_id)

    if os.environ.get("INSTAGRAM_PUBLICAR") != "true":
        print(
            "MODO PRUEBA: Reel procesado, no publicado.",
            flush=True,
        )
        return

    publicar(contenedor_id)
    print(
        "Proceso de Instagram finalizado.",
        flush=True,
    )


if __name__ == "__main__":
    main()
