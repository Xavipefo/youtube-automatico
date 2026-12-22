
import os
import sys
import cloudinary
import cloudinary.uploader

def configurar_cloudinary():
    variables = [
        "CLOUDINARY_CLOUD_NAME",
        "CLOUDINARY_API_KEY",
        "CLOUDINARY_API_SECRET",
    ]

    for variable in variables:
        if not os.environ.get(variable):
            raise RuntimeError(
                f"Falta el secreto: {variable}"
            )

    cloudinary.config(
        cloud_name=os.environ["CLOUDINARY_CLOUD_NAME"],
        api_key=os.environ["CLOUDINARY_API_KEY"],
        api_secret=os.environ["CLOUDINARY_API_SECRET"],
        secure=True,
    )

def subir_video(ruta):
    raise RuntimeError("SEGURIDAD: ruta externa deshabilitada hasta validar evidencia y destino")
    if not os.path.isfile(ruta):
        raise FileNotFoundError(
            f"No existe el vídeo: {ruta}"
        )

    print("Subiendo vídeo a Cloudinary...")

    resultado = cloudinary.uploader.upload(
        ruta,
        resource_type="video",
        folder="dato_nebular/reels",
        overwrite=False,
    )

    url = resultado.get("secure_url")

    if not url:
        raise RuntimeError(
            "Cloudinary no devolvió una URL HTTPS."
        )

    print("Vídeo subido correctamente.")
    print("URL del vídeo:", url)

    return url

if __name__ == "__main__":
    configurar_cloudinary()

    ruta_video = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "videos/short.mp4"
    )

    subir_video(ruta_video)
