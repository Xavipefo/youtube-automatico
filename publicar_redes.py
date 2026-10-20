
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cloudinary
import cloudinary.uploader


RAIZ = Path(__file__).resolve().parent
VIDEO = RAIZ / "videos" / "short.mp4"
CARPETA_GUIONES = RAIZ / "guiones"

CANALES = {
    "dato_nebular": {
        "nombre": "Dato Nebular",
        "cloudinary": "dato_nebular/reels",
    },
    "alerta_binaria": {
        "nombre": "Alerta Binaria",
        "cloudinary": "alerta_binaria/reels",
    },
}


def comprobar_credenciales():
    necesarias = [
        "YOUTUBE_TOKEN",
        "YOUTUBE_CHANNEL_ID",
        "YOUTUBE_CLIENT_SECRET",
        "INSTAGRAM_ACCESS_TOKEN",
        "INSTAGRAM_USER_ID",
        "CLOUDINARY_CLOUD_NAME",
        "CLOUDINARY_API_KEY",
        "CLOUDINARY_API_SECRET",
    ]

    faltantes = [
        variable
        for variable in necesarias
        if not os.environ.get(variable)
    ]

    if faltantes:
        raise RuntimeError(
            "Faltan variables de entorno: "
            + ", ".join(faltantes)
        )


def subir_a_cloudinary(canal):
    print(
        f"Preparando vídeo de {canal} para Instagram...",
        flush=True,
    )

    cloudinary.config(
        cloud_name=os.environ["CLOUDINARY_CLOUD_NAME"],
        api_key=os.environ["CLOUDINARY_API_KEY"],
        api_secret=os.environ["CLOUDINARY_API_SECRET"],
        secure=True,
    )

    resultado = cloudinary.uploader.upload(
        str(VIDEO),
        resource_type="video",
        folder=CANALES[canal]["cloudinary"],
        overwrite=False,
    )

    url = resultado.get("secure_url")

    if not url or not url.startswith("https://"):
        raise RuntimeError(
            "Cloudinary no devolvió una URL válida."
        )

    print(
        "Vídeo disponible para Instagram.",
        flush=True,
    )

    return url


def ejecutar(nombre, comando, variables=None):
    print(f"Iniciando {nombre}...", flush=True)

    entorno = os.environ.copy()

    if variables:
        entorno.update(variables)

    resultado = subprocess.run(
        comando,
        cwd=str(RAIZ),
        env=entorno,
        check=False,
    )

    if resultado.returncode != 0:
        print(
            f"ERROR en {nombre}: "
            f"código {resultado.returncode}",
            flush=True,
        )
        return False

    print(
        f"{nombre} finalizado correctamente.",
        flush=True,
    )
    return True


def guardar_resultados(canal, resultados):
    CARPETA_GUIONES.mkdir(
        parents=True,
        exist_ok=True,
    )

    ruta = CARPETA_GUIONES / "resultado_publicacion.json"

    contenido = {
        "canal": canal,
        "youtube": resultados["youtube"],
        "instagram": resultados["instagram"],
        "completada": all(resultados.values()),
    }

    ruta.write_text(
        json.dumps(
            contenido,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    marca = CARPETA_GUIONES / "publicacion_realizada.txt"

    if any(resultados.values()):
        marca.write_text(
            "true\n",
            encoding="utf-8",
        )
    elif marca.exists():
        marca.unlink()

    print(
        "Resultados guardados en:",
        ruta,
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        required=True,
        choices=list(CANALES),
    )

    args = parser.parse_args()
    canal = args.canal

    # Defensa adicional frente a configuraciones cruzadas.
    canal_entorno = os.environ.get("CANAL")

    if canal_entorno != canal:
        raise RuntimeError(
            "El canal indicado no coincide "
            "con el canal configurado en el workflow."
        )

    print("==============================")
    print("PUBLICACIÓN AUTOMÁTICA")
    print("Canal:", CANALES[canal]["nombre"])
    print("==============================")

    if not VIDEO.is_file():
        raise FileNotFoundError(
            f"No existe el vídeo: {VIDEO}"
        )

    comprobar_credenciales()

    marca = CARPETA_GUIONES / "publicacion_realizada.txt"
    resultado_anterior = (
        CARPETA_GUIONES / "resultado_publicacion.json"
    )

    # Evitar reutilizar resultados de una ejecución previa.
    if marca.exists():
        marca.unlink()

    if resultado_anterior.exists():
        resultado_anterior.unlink()

    url_instagram = None

    try:
        url_instagram = subir_a_cloudinary(canal)
    except Exception as error:
        print(
            f"ERROR al preparar Cloudinary: {error}",
            flush=True,
        )

    tareas = {
        "youtube": (
            "YouTube",
            [
                sys.executable,
                str(RAIZ / "subir_youtube.py"),
            ],
            None,
        ),
    }

    if url_instagram:
        tareas["instagram"] = (
            "Instagram",
            [
                sys.executable,
                str(RAIZ / "subir_instagram.py"),
                url_instagram,
            ],
            {
                "INSTAGRAM_PUBLICAR": "true",
            },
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

    guardar_resultados(canal, resultados)

    print("\nRESUMEN DE PUBLICACIONES")

    for plataforma, correcto in resultados.items():
        estado = "CORRECTO" if correcto else "ERROR"
        print(f"{plataforma.upper()}: {estado}")

    if not all(resultados.values()):
        raise RuntimeError(
            "Una o más plataformas no completaron "
            "la publicación."
        )

    print(
        "\nPublicación completada en ambas plataformas."
    )


if __name__ == "__main__":
    main()
