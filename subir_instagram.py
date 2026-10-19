
import os
import sys
import time
import requests

API_VERSION = "v25.0"
BASE_URL = f"https://graph.instagram.com/{API_VERSION}"

TOKEN = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
USER_ID = os.environ.get("INSTAGRAM_USER_ID", "").strip()


def comprobar_configuracion():
    if not TOKEN:
        raise RuntimeError("Falta INSTAGRAM_ACCESS_TOKEN")

    if not USER_ID:
        raise RuntimeError("Falta INSTAGRAM_USER_ID")


def consultar_api(metodo, ruta, datos=None):
    url = f"{BASE_URL}/{ruta}"

    cabeceras = {
        "Authorization": f"Bearer {TOKEN}"
    }

    if metodo == "POST":
        respuesta = requests.post(
            url,
            headers=cabeceras,
            data=datos,
            timeout=60
        )
    else:
        respuesta = requests.get(
            url,
            headers=cabeceras,
            params=datos,
            timeout=60
        )

    try:
        resultado = respuesta.json()
    except ValueError:
        raise RuntimeError(
            f"Respuesta no válida de Instagram: HTTP {respuesta.status_code}"
        )

    if not respuesta.ok:
        error = resultado.get("error", {})
        mensaje = error.get("message", str(resultado))
        codigo = error.get("code", "desconocido")

        raise RuntimeError(
            f"Error de Instagram ({codigo}): {mensaje}"
        )

    return resultado


def crear_contenedor(url_video):
    print("Creando contenedor de Instagram Reels...")

    resultado = consultar_api(
        "POST",
        f"{USER_ID}/media",
        {
            "media_type": "REELS",
            "video_url": url_video,
            "caption": "Dato Nebular | Ciencia y curiosidades #DatoNebular #Ciencia #Curiosidades",
            "share_to_feed": "true"
        }
    )

    contenedor_id = resultado.get("id")

    if not contenedor_id:
        raise RuntimeError(
            "Instagram no devolvió un ID de contenedor."
        )

    print("Contenedor creado:", contenedor_id)
    return contenedor_id


def esperar_procesamiento(contenedor_id):
    for intento in range(1, 7):
        resultado = consultar_api(
            "GET",
            contenedor_id,
            {"fields": "status_code,status"}
        )

        estado = resultado.get("status_code", "DESCONOCIDO")
        print(f"Comprobación {intento}/6: {estado}")

        if estado == "FINISHED":
            print("Instagram ha procesado el Reel correctamente.")
            print("El Reel está preparado, pero NO se ha publicado.")
            return

        if estado in ("ERROR", "EXPIRED"):
            raise RuntimeError(
                "Instagram no ha podido procesar el Reel: "
                + str(resultado.get("status", estado))
            )

        if intento < 6:
            time.sleep(60)

    raise RuntimeError(
        "Instagram no terminó de procesar el Reel "
        "durante el tiempo de espera."
    )


def main():
    comprobar_configuracion()

    if len(sys.argv) < 2:
        raise RuntimeError(
            "Debes indicar la URL HTTPS del vídeo."
        )

    url_video = sys.argv[1].strip()

    if not url_video.startswith("https://"):
        raise RuntimeError(
            "La URL del vídeo debe comenzar por https://"
        )

    contenedor_id = crear_contenedor(url_video)
    esperar_procesamiento(contenedor_id)

    print("PRUEBA FINALIZADA CORRECTAMENTE.")
    print("No se ha publicado ningún Reel.")


if __name__ == "__main__":
    main()
