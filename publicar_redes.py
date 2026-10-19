
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import cloudinary
import cloudinary.uploader


def subir_a_cloudinary():
    print("Preparando vídeo para Instagram...", flush=True)

    cloudinary.config(
        cloud_name=os.environ["CLOUDINARY_CLOUD_NAME"],
        api_key=os.environ["CLOUDINARY_API_KEY"],
        api_secret=os.environ["CLOUDINARY_API_SECRET"],
        secure=True,
    )

    resultado = cloudinary.uploader.upload(
        "videos/short.mp4",
        resource_type="video",
        folder="dato_nebular/reels",
        overwrite=False,
    )

    url = resultado.get("secure_url")

    if not url or not url.startswith("https://"):
        raise RuntimeError(
            "Cloudinary no devolvió una URL válida."
        )

    print("Vídeo disponible para Instagram.", flush=True)
    return url


def ejecutar(nombre, comando, variables=None):
    print(f"Iniciando {nombre}...", flush=True)

    entorno = os.environ.copy()

    if variables:
        entorno.update(variables)

    resultado = subprocess.run(
        comando,
        env=entorno,
        check=False,
    )

    if resultado.returncode != 0:
        print(
            f"ERROR en {nombre}: código {resultado.returncode}",
            flush=True,
        )
        return False

    print(f"{nombre} finalizado correctamente.", flush=True)
    return True


def main():
    if not os.path.isfile("videos/short.mp4"):
        raise FileNotFoundError(
            "No existe videos/short.mp4"
        )

    # Preparar Instagram sin impedir la subida a YouTube.
    url_instagram = None

    try:
        url_instagram = subir_a_cloudinary()
    except Exception as error:
        print(
            f"ERROR al preparar Cloudinary: {error}",
            flush=True,
        )

    tareas = {
        "youtube": (
            "YouTube",
            [sys.executable, "subir_youtube.py"],
            None,
        )
    }

    if url_instagram:
        tareas["instagram"] = (
            "Instagram",
            [
                sys.executable,
                "subir_instagram.py",
                url_instagram,
            ],
            {"INSTAGRAM_PUBLICAR": "true"},
        )

    resultados = {
        "youtube": False,
        "instagram": False,
    }

    with ThreadPoolExecutor(max_workers=2) as executor:
        pendientes = {}

        for plataforma, (nombre, comando, variables) in tareas.items():
            pendientes[plataforma] = executor.submit(
                ejecutar,
                nombre,
                comando,
                variables,
            )

        for plataforma, tarea in pendientes.items():
            try:
                resultados[plataforma] = tarea.result()
            except Exception as error:
                print(
                    f"ERROR inesperado en {plataforma}: {error}",
                    flush=True,
                )

    print("\nRESUMEN DE PUBLICACIONES", flush=True)

    for plataforma, correcto in resultados.items():
        estado = "CORRECTO" if correcto else "ERROR"
        print(f"{plataforma.upper()}: {estado}", flush=True)

    # Se registra el tema si al menos una plataforma
    # ha conseguido publicar o subir el contenido.
    if any(resultados.values()):
        with open(
            "guiones/publicacion_realizada.txt",
            "w",
            encoding="utf-8",
        ) as archivo:
            archivo.write("true\n")

    if not all(resultados.values()):
        raise RuntimeError(
            "Una o más plataformas no completaron la publicación."
        )


if __name__ == "__main__":
    main()
