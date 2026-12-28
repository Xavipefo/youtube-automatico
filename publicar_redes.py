
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import cloudinary
import cloudinary.uploader


# ==========================================
# CONFIGURACION GENERAL
# ==========================================

RAIZ = Path(__file__).resolve().parent

VIDEO = RAIZ / "videos" / "short.mp4"
GUIONES = RAIZ / "guiones"

RESULTADOS = GUIONES / "resultado_publicacion.json"
RESULTADO_YOUTUBE = GUIONES / "youtube_resultado.json"
RESULTADO_INSTAGRAM = GUIONES / "instagram_resultado.json"
MARCA = GUIONES / "publicacion_realizada.txt"


# ==========================================
# CONFIGURACION DE CANALES
# ==========================================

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


# ==========================================
# CONFIGURACION DE INSTAGRAM
# ==========================================

# False = publicar solo en YouTube.
# True = publicar en YouTube e Instagram.
#
# Mientras Meta tenga problemas,
# mantenemos Instagram desactivado.
#
# Esta configuracion afecta a ambos canales.

ACTIVAR_INSTAGRAM = False


# ==========================================
# COMPROBAR CREDENCIALES
# ==========================================

def comprobar_credenciales():

    necesarias = [
        "YOUTUBE_TOKEN",
        "YOUTUBE_CHANNEL_ID",
        "YOUTUBE_CLIENT_SECRET",
    ]

    # Solo comprobar Instagram y Cloudinary
    # cuando se encuentre activada su publicacion.

    if ACTIVAR_INSTAGRAM:

        necesarias += [
            "INSTAGRAM_ACCESS_TOKEN",
            "INSTAGRAM_USER_ID",
            "CLOUDINARY_CLOUD_NAME",
            "CLOUDINARY_API_KEY",
            "CLOUDINARY_API_SECRET",
        ]

    faltantes = [
        nombre
        for nombre in necesarias
        if not os.environ.get(
            nombre, ""
        ).strip()
    ]

    if faltantes:
        raise RuntimeError(
            "Faltan credenciales: "
            + ", ".join(faltantes)
        )


# ==========================================
# IDENTIFICAR VIDEO
# ==========================================

def huella_video():

    calculo = hashlib.sha256()

    with VIDEO.open("rb") as archivo:

        while True:

            bloque = archivo.read(
                1024 * 1024
            )

            if not bloque:
                break

            calculo.update(
                bloque
            )

    return calculo.hexdigest()


# ==========================================
# LEER JSON
# ==========================================

def leer_json(ruta):

    if not ruta.is_file():
        return None

    try:
        return json.loads(
            ruta.read_text(
                encoding="utf-8"
            )
        )

    except (
        ValueError,
        OSError
    ):
        return None


# ==========================================
# GUARDAR JSON
# ==========================================

def guardar_json(
    ruta,
    contenido
):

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


# ==========================================
# EJECUTAR PUBLICADOR
# ==========================================

def ejecutar(
    nombre,
    comando,
    variables=None
):

    print(
        f"\nIniciando {nombre}...",
        flush=True,
    )

    entorno = os.environ.copy()

    if variables:
        entorno.update(
            variables
        )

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


# ==========================================
# CLOUDINARY
# ==========================================

def subir_a_cloudinary(canal):
    raise RuntimeError("SEGURIDAD: ruta externa deshabilitada hasta validar evidencia y destino")

    # Esta funcion solo se ejecutara
    # si Instagram vuelve a activarse.

    print(
        "Preparando vídeo para Instagram...",
        flush=True,
    )

    cloudinary.config(
        cloud_name=os.environ[
            "CLOUDINARY_CLOUD_NAME"
        ],
        api_key=os.environ[
            "CLOUDINARY_API_KEY"
        ],
        api_secret=os.environ[
            "CLOUDINARY_API_SECRET"
        ],
        secure=True,
    )

    respuesta = cloudinary.uploader.upload(
        str(VIDEO),
        resource_type="video",
        folder=CANALES[canal][
            "cloudinary"
        ],
        overwrite=False,
    )

    url = respuesta.get(
        "secure_url"
    )

    if (
        not url
        or not url.startswith("https://")
    ):
        raise RuntimeError(
            "Cloudinary no devolvió "
            "una URL HTTPS."
        )

    return url


# ==========================================
# COMPROBAR YOUTUBE
# ==========================================

def comprobar_youtube(canal):

    datos = leer_json(
        RESULTADO_YOUTUBE
    )

    if not datos:
        return False

    if datos.get("canal") != canal:
        return False

    return bool(
        datos.get("subido")
        and datos.get("video_id")
    )


# ==========================================
# COMPROBAR INSTAGRAM
# ==========================================

def comprobar_instagram(canal):

    datos = leer_json(
        RESULTADO_INSTAGRAM
    )

    if not datos:
        return False

    if datos.get("canal") != canal:
        return False

    return bool(
        datos.get("publicado")
        and datos.get("publicacion_id")
    )


# ==========================================
# GUARDAR ESTADO DE PUBLICACION
# ==========================================

def guardar_estado(
    canal,
    huella,
    resultados
):

    youtube_ok = bool(
        resultados["youtube"]
    )

    instagram_ok = bool(
        resultados["instagram"]
    )

    # Si Instagram esta desactivado,
    # YouTube es suficiente para considerar
    # la publicacion completada.

    completada = (
        youtube_ok
        and (
            not ACTIVAR_INSTAGRAM
            or instagram_ok
        )
    )

    contenido = {
        "canal": canal,
        "huella_video": huella,
        "youtube": youtube_ok,
        "instagram": instagram_ok,
        "instagram_habilitado": ACTIVAR_INSTAGRAM,
        "instagram_omitido": not ACTIVAR_INSTAGRAM,
        "completada": completada,
    }

    guardar_json(
        RESULTADOS,
        contenido,
    )

    # Registrar el tema cuando exista
    # alguna publicacion confirmada.

    if any(resultados.values()):

        MARCA.write_text(
            "true\n",
            encoding="utf-8",
        )

    elif MARCA.exists():

        MARCA.unlink()


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        required=True,
        choices=list(CANALES),
    )

    args = parser.parse_args()

    canal = args.canal

    # ======================================
    # SEGURIDAD DEL CANAL
    # ======================================

    if os.environ.get(
        "CANAL", ""
    ).strip() != canal:

        raise RuntimeError(
            "SEGURIDAD: el canal del workflow "
            "no coincide con el solicitado."
        )

    print("==============================")
    print("PUBLICACIÓN EN REDES")
    print(
        "Canal:",
        CANALES[canal]["nombre"]
    )

    print(
        "Instagram:",
        (
            "ACTIVADO"
            if ACTIVAR_INSTAGRAM
            else "PAUSADO"
        )
    )

    print("==============================")


    # ======================================
    # COMPROBAR VIDEO
    # ======================================

    if (
        not VIDEO.is_file()
        or VIDEO.stat().st_size == 0
    ):

        raise RuntimeError(
            "No existe un vídeo válido."
        )

    # ======================================
    # COMPROBAR CREDENCIALES
    # ======================================

    comprobar_credenciales()

    GUIONES.mkdir(
        parents=True,
        exist_ok=True,
    )

    huella = huella_video()

    anterior = leer_json(
        RESULTADOS
    )

    # ======================================
    # COMPROBAR PUBLICACIONES ANTERIORES
    # ======================================

    misma_ejecucion_video = bool(
        anterior
        and anterior.get("canal") == canal
        and anterior.get(
            "huella_video"
        ) == huella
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

        if ACTIVAR_INSTAGRAM:

            resultados["instagram"] = bool(
                anterior.get("instagram")
                and comprobar_instagram(canal)
            )

    else:

        # Evitar reutilizar resultados
        # de un video anterior.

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


    # ======================================
    # PASO 1. PUBLICAR EN YOUTUBE
    # ======================================

    if resultados["youtube"]:

        print(
            "YouTube ya figura como publicado "
            "para este vídeo. Se omite.",
            flush=True,
        )

    else:

        correcto = ejecutar(
            "YouTube",
            [
                sys.executable,
                str(
                    RAIZ / "subir_youtube.py"
                ),
                "--canal",
                canal,
            ],
        )

        resultados["youtube"] = (
            correcto
            and comprobar_youtube(canal)
        )

        guardar_estado(
            canal,
            huella,
            resultados,
        )


    # ======================================
    # PASO 2. INSTAGRAM
    # ======================================

    # Temporalmente suspendido
    # debido a los problemas de Meta.

    if not ACTIVAR_INSTAGRAM:

        print(
            "Instagram OMITIDO voluntariamente: "
            "no se llama a Meta ni a Cloudinary.",
            flush=True,
        )

    elif resultados["instagram"]:

        print(
            "Instagram ya figura como publicado "
            "para este vídeo. Se omite.",
            flush=True,
        )

    else:

        # Este bloque quedara disponible
        # para cuando se reactive Instagram.

        try:

            url = subir_a_cloudinary(
                canal
            )

            correcto = ejecutar(
                "Instagram",
                [
                    sys.executable,
                    str(
                        RAIZ / "subir_instagram.py"
                    ),
                    url,
                ],
                {
                    "INSTAGRAM_PUBLICAR": "true",
                },
            )

            resultados["instagram"] = (
                correcto
                and comprobar_instagram(canal)
            )

        except Exception as error:

            print(
                "ERROR en Instagram:",
                str(error),
                flush=True,
            )

    # ======================================
    # ACTUALIZAR ESTADO
    # ======================================

    guardar_estado(
        canal,
        huella,
        resultados,
    )


    # ======================================
    # RESULTADOS FINALES
    # ======================================

    print(
        "\n=============================="
    )

    print("RESULTADOS")

    print("==============================")

    print(
        "YOUTUBE",
        (
            "CORRECTO"
            if resultados["youtube"]
            else "ERROR"
        ),
    )

    if ACTIVAR_INSTAGRAM:

        print(
            "INSTAGRAM",
            (
                "CORRECTO"
                if resultados["instagram"]
                else "ERROR"
            ),
        )

    else:

        print(
            "INSTAGRAM",
            "OMITIDO (pausa temporal)"
        )


    # ======================================
    # COMPROBAR RESULTADO DE YOUTUBE
    # ======================================

    if not resultados["youtube"]:

        raise RuntimeError(
            "No se completó la publicación "
            "en YouTube. Revisa "
            "youtube_resultado.json "
            "antes de repetir."
        )


    # ======================================
    # COMPROBAR INSTAGRAM SI ESTA ACTIVO
    # ======================================

    if (
        ACTIVAR_INSTAGRAM
        and not resultados["instagram"]
    ):

        raise RuntimeError(
            "YouTube correcto, "
            "pero Instagram falló. "
            "Consulta los resultados "
            "antes de repetir."
        )


    # ======================================
    # CONFIRMACION
    # ======================================

    if ACTIVAR_INSTAGRAM:

        print(
            "Publicación completada "
            "en YouTube e Instagram.",
            flush=True,
        )

    else:

        print(
            "Publicación en YouTube "
            "completada correctamente.",
            flush=True,
        )

        print(
            "Instagram permanece "
            "temporalmente desactivado.",
            flush=True,
        )


if __name__ == "__main__":
    main()
