
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import cloudinary
import cloudinary.uploader


RAIZ = Path(__file__).resolve().parent
VIDEO = RAIZ / "videos" / "short.mp4"
GUIONES = RAIZ / "guiones"

RESULTADOS = GUIONES / "resultado_publicacion.json"
RESULTADO_YOUTUBE = GUIONES / "youtube_resultado.json"
RESULTADO_INSTAGRAM = GUIONES / "instagram_resultado.json"
MARCA = GUIONES / "publicacion_realizada.txt"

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
        nombre
        for nombre in necesarias
        if not os.environ.get(nombre, "").strip()
    ]

    if faltantes:
        raise RuntimeError(
            "Faltan credenciales: "
            + ", ".join(faltantes)
        )


def huella_video():
    calculo = hashlib.sha256()

    with VIDEO.open("rb") as archivo:
        while True:
            bloque = archivo.read(1024 * 1024)
            if not bloque:
                break
            calculo.update(bloque)

    return calculo.hexdigest()


def leer_json(ruta):
    if not ruta.is_file():
        return None

    try:
        return json.loads(
            ruta.read_text(encoding="utf-8")
        )
    except (ValueError, OSError):
        return None


def guardar_json(ruta, contenido):
    ruta.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    ruta.write_text(
        json.dumps(
            contenido,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )


def ejecutar(nombre, comando, variables=None):
    print(
        f"\nIniciando {nombre}...",
        flush=True,
    )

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
        f"{nombre} completado.",
        flush=True,
    )

    return True


def subir_a_cloudinary(canal):
    print(
        "Preparando vídeo para Instagram...",
        flush=True,
    )

    cloudinary.config(
        cloud_name=os.environ["CLOUDINARY_CLOUD_NAME"],
        api_key=os.environ["CLOUDINARY_API_KEY"],
        api_secret=os.environ["CLOUDINARY_API_SECRET"],
        secure=True,
    )

    respuesta = cloudinary.uploader.upload(
        str(VIDEO),
        resource_type="video",
        folder=CANALES[canal]["cloudinary"],
        overwrite=False,
    )

    url = respuesta.get("secure_url")

    if not url or not url.startswith("https://"):
        raise RuntimeError(
            "Cloudinary no devolvió una URL HTTPS."
        )

    return url


def comprobar_youtube(canal):
    datos = leer_json(RESULTADO_YOUTUBE)

    if not datos:
        return False

    if datos.get("canal") != canal:
        return False

    return bool(
        datos.get("subido")
        and datos.get("video_id")
    )


def comprobar_instagram(canal):
    datos = leer_json(RESULTADO_INSTAGRAM)

    if not datos:
        return False

    if datos.get("canal") != canal:
        return False

    return bool(
        datos.get("publicado")
        and datos.get("publicacion_id")
    )


def guardar_estado(canal, huella, resultados):
    contenido = {
        "canal": canal,
        "huella_video": huella,
        "youtube": resultados["youtube"],
        "instagram": resultados["instagram"],
        "completada": all(resultados.values()),
    }

    guardar_json(
        RESULTADOS,
        contenido,
    )

    if any(resultados.values()):
        MARCA.write_text(
            "true\n",
            encoding="utf-8",
        )
    elif MARCA.exists():
        MARCA.unlink()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        required=True,
        choices=list(CANALES),
    )

    args = parser.parse_args()
    canal = args.canal

    if os.environ.get("CANAL", "").strip() != canal:
        raise RuntimeError(
            "SEGURIDAD: el canal del workflow "
            "no coincide con el solicitado."
        )

    print("==============================")
    print("PUBLICACIÓN EN REDES")
    print("Canal:", CANALES[canal]["nombre"])
    print("==============================")

    if not VIDEO.is_file() or VIDEO.stat().st_size == 0:
        raise RuntimeError(
            "No existe un vídeo válido."
        )

    comprobar_credenciales()

    GUIONES.mkdir(
        parents=True,
        exist_ok=True,
    )

    huella = huella_video()
    anterior = leer_json(RESULTADOS)

    # Solo reutilizamos resultados cuando podemos
    # comprobar que pertenecen al mismo vídeo.
    misma_ejecucion_video = bool(
        anterior
        and anterior.get("canal") == canal
        and anterior.get("huella_video") == huella
    )

    resultados = {
        "youtube": False,
        "instagram": False,
    }

    if misma_ejecucion_video:
        resultados["youtube"] = bool(
            anterior.get("youtube")
            and comprobar_youtube(canal)
        )

        resultados["instagram"] = bool(
            anterior.get("instagram")
            and comprobar_instagram(canal)
        )

    else:
        # Evitar confundir los resultados de un
        # vídeo anterior con el vídeo actual.
        for ruta in [
            RESULTADO_YOUTUBE,
            RESULTADO_INSTAGRAM,
            MARCA,
        ]:
            if ruta.exists():
                ruta.unlink()

    guardar_estado(
        canal,
        huella,
        resultados,
    )

    # PASO 1: YOUTUBE
    if resultados["youtube"]:
        print(
            "YouTube ya figura como publicado "
            "para este vídeo. Se omite."
        )

    else:
        correcto = ejecutar(
            "YouTube",
            [
                sys.executable,
                str(RAIZ / "subir_youtube.py"),
                "--canal",
                canal,
            ],
        )

        resultados["youtube"] = (
            correcto and comprobar_youtube(canal)
        )

        guardar_estado(
            canal,
            huella,
            resultados,
        )

    # PASO 2: INSTAGRAM
    if resultados["instagram"]:
        print(
            "Instagram ya figura como publicado "
            "para este vídeo. Se omite."
        )

    else:
        try:
            url = subir_a_cloudinary(canal)

            correcto = ejecutar(
                "Instagram",
                [
                    sys.executable,
                    str(RAIZ / "subir_instagram.py"),
                    url,
                ],
                {
                    "INSTAGRAM_PUBLICAR": "true",
                },
            )

            resultados["instagram"] = (
                correcto and comprobar_instagram(canal)
            )

        except Exception as error:
            print(
                "ERROR en Instagram:",
                str(error),
                flush=True,
            )

        guardar_estado(
            canal,
            huella,
            resultados,
        )

    print("\n==============================")
    print("RESULTADOS")
    print("==============================")

    for plataforma, correcto in resultados.items():
        print(
            plataforma.upper(),
            "CORRECTO" if correcto else "ERROR",
        )

    if not all(resultados.values()):
        raise RuntimeError(
            "No se completaron ambas publicaciones. "
            "Consulta los archivos de resultados "
            "antes de ejecutar otra vez."
        )

    print(
        "Publicación completada en ambas plataformas."
    )


if __name__ == "__main__":
    main()
