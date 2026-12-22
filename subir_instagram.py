
import json
import os
import sys
import time
from pathlib import Path

import requests


RAIZ = Path(__file__).resolve().parent
DESCRIPCION = RAIZ / "guiones/descripcion.txt"
RESULTADO = RAIZ / "guiones/instagram_resultado.json"
ESTADO = RAIZ / "guiones/instagram_estado.json"

API = "https://graph.instagram.com/v24.0"

CANALES = {
    "dato_nebular": "Dato Nebular",
    "alerta_binaria": "Alerta Binaria",
}


def secreto(nombre):
    valor = os.environ.get(nombre, "").strip()
    if not valor:
        raise RuntimeError(f"Falta la variable {nombre}")
    return valor


def guardar_json(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(
        json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def peticion(metodo, ruta, token, datos=None):
    respuesta = requests.request(
        metodo,
        API + ruta,
        headers={"Authorization": f"Bearer {token}"},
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
        error = contenido.get("error", {})
        mensaje = error.get("message", "Error desconocido")
        raise RuntimeError(f"Error de Instagram: {mensaje}")

    return contenido


def verificar_cuenta(token, cuenta_esperada, canal):
    print("Verificando cuenta de Instagram...", flush=True)

    respuesta = peticion(
        "GET",
        "/me",
        token,
        {"fields": "id,username"},
    )

    cuenta_real = str(respuesta.get("id", ""))
    usuario_real = respuesta.get("username", "")

    usuario_esperado = secreto(
        "INSTAGRAM_USERNAME_" + canal.upper()
    ).lstrip("@")

    print("Usuario autorizado:", usuario_real)
    print("ID autorizado:", cuenta_real)

    if cuenta_real != cuenta_esperada:
        raise RuntimeError(
            "SEGURIDAD: ID de Instagram incorrecto. "
            "Publicación cancelada."
        )

    if usuario_real.casefold() != usuario_esperado.casefold():
        raise RuntimeError(
            "SEGURIDAD: usuario de Instagram incorrecto. "
            "Publicación cancelada."
        )

    print("Identidad de Instagram verificada.")


def crear_contenedor(token, cuenta_id, video_url, texto):
    raise RuntimeError("SEGURIDAD: ruta externa deshabilitada hasta validar evidencia y destino")
    print("Creando Reel...", flush=True)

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

    if not contendor_valido(contenedor_id):
        raise RuntimeError(
            "Instagram no devolvió ID del contenedor."
        )

    return str(contenedor_id)


def contendor_valido(valor):
    return isinstance(valor, (str, int)) and bool(str(valor))


def esperar_procesamiento(token, contenedor_id):
    print("Esperando procesamiento...", flush=True)

    for intento in range(1, 31):
        respuesta = peticion(
            "GET",
            f"/{contenedor_id}",
            token,
            {"fields": "status_code,status"},
        )

        estado = respuesta.get("status_code", "")

        print(
            f"Comprobación {intento}/30: {estado}",
            flush=True,
        )

        if estado == "FINISHED":
            return

        if estado in ("ERROR", "EXPIRED"):
            raise RuntimeError(
                "Error de procesamiento: "
                + str(respuesta.get("status", estado))
            )

        if intento < 30:
            time.sleep(10)

    raise TimeoutError(
        "Instagram tardó demasiado en procesar el Reel."
    )


def publicar_reel(token, cuenta_id, contenedor_id):
    raise RuntimeError("SEGURIDAD: ruta externa deshabilitada hasta validar evidencia y destino")
    print("Publicando Reel...", flush=True)

    respuesta = peticion(
        "POST",
        f"/{cuenta_id}/media_publish",
        token,
        {"creation_id": contenedor_id},
    )

    publicacion_id = respuesta.get("id")

    if not contendor_valido(publicacion_id):
        raise RuntimeError(
            "Instagram no confirmó la publicación."
        )

    return str(publicacion_id)


def main():
    canal = os.environ.get("CANAL", "").strip()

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
        raise RuntimeError("La descripción está vacía.")

    token = secreto("INSTAGRAM_ACCESS_TOKEN")
    cuenta_id = secreto("INSTAGRAM_USER_ID")

    print("==============================")
    print("PUBLICACIÓN EN INSTAGRAM")
    print("Canal:", CANALES[canal])
    print("==============================")

    # La cuenta se comprueba antes de crear
    # cualquier contenido en Instagram.
    verificar_cuenta(token, cuenta_id, canal)

    # Si ya hay una publicación confirmada
    # para este vídeo, el orquestador debe
    # omitir la llamada a este script.
    if RESULTADO.exists():
        datos = json.loads(
            RESULTADO.read_text(encoding="utf-8")
        )

        if (
            datos.get("canal") == canal
            and datos.get("publicado") is True
            and datos.get("publicacion_id")
        ):
            print(
                "Ya existe una publicación confirmada "
                "en los resultados actuales."
            )
            return

        raise RuntimeError(
            "Existe un resultado anterior no válido. "
            "Revisa los archivos antes de reintentar."
        )

    estado_anterior = None
    if ESTADO.exists():
        estado_anterior = json.loads(
            ESTADO.read_text(encoding="utf-8")
        )

    if estado_anterior:
        if estado_anterior.get("canal") != canal:
            raise RuntimeError(
                "Existe un estado de otro canal."
            )

        contenedor_id = estado_anterior.get("contenedor_id")

        if not contenedor_id:
            raise RuntimeError(
                "Estado anterior incompleto."
            )

        if estado_anterior.get("video_url") != video_url:
            raise RuntimeError(
                "El contenedor existente pertenece "
                "a otra URL de vídeo."
            )

        print("Reutilizando contenedor existente.")

    else:
        contenedor_id = crear_contenedor(
            token,
            cuenta_id,
            video_url,
            descripcion[:2200],
        )

        guardar_json(
            ESTADO,
            {
                "canal": canal,
                "video_url": video_url,
                "contenedor_id": contenedor_id,
                "fase": "contenedor_creado",
            },
        )

    esperar_procesamiento(token, contenedor_id)

    # Si el envío anterior pudo haber llegado
    # a Instagram, no repetimos media_publish
    # sin comprobar manualmente el resultado.
    if (
        estado_anterior
        and estado_anterior.get("fase")
        == "publicacion_iniciada"
    ):
        raise RuntimeError(
            "La publicación anterior podría haberse "
            "completado. Comprueba Instagram antes "
            "de reintentar."
        )

    guardar_json(
        ESTADO,
        {
            "canal": canal,
            "video_url": video_url,
            "contenedor_id": contenedor_id,
            "fase": "publicacion_iniciada",
        },
    )

    publicacion_id = publicar_reel(
        token,
        cuenta_id,
        contenedor_id,
    )

    guardar_json(
        RESULTADO,
        {
            "canal": canal,
            "publicacion_id": publicacion_id,
            "publicado": True,
        },
    )

    guardar_json(
        ESTADO,
        {
            "canal": canal,
            "video_url": video_url,
            "contenedor_id": contenedor_id,
            "publicacion_id": publicacion_id,
            "fase": "publicado",
        },
    )

    print("Reel publicado correctamente.")
    print("ID:", publicacion_id)


if __name__ == "__main__":
    main()
