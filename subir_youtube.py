# ARCHIVO COMPLETO: subir_youtube.py
# Dato Nebular: subida PRIVADA y verificacion posterior.
# Alerta Binaria: subida PRIVADA y verificacion posterior.

import argparse
import json
import os
import re
import time
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload


RAIZ = Path(__file__).resolve().parent

VIDEO = RAIZ / 'videos/short.mp4'
MINIATURA = RAIZ / 'videos/miniatura.jpg'
TITULO = RAIZ / 'guiones/titulo.txt'
DESCRIPCION = RAIZ / 'guiones/descripcion.txt'
RESULTADO = RAIZ / 'guiones/youtube_resultado.json'

SCOPES = [
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube.readonly',
    'https://www.googleapis.com/auth/youtube'
]


# ==========================================
# CONFIGURACION DE LOS CANALES
# ==========================================

CANALES = {
    'dato_nebular': {
        'nombre': 'Dato Nebular',
        'privacidad': 'private',
        'tags': [
            'Dato Nebular',
            'ciencia',
            'curiosidades',
            'divulgación científica',
            'shorts'
        ]
    },

    'alerta_binaria': {
        'nombre': 'Alerta Binaria',
        'privacidad': 'private',
        'tags': [
            'Alerta Binaria',
            'ciberseguridad',
            'seguridad digital',
            'privacidad',
            'shorts'
        ]
    }
}


# ==========================================
# LEER SECRETOS
# ==========================================

def leer_secreto(nombre):
    valor = os.environ.get(nombre, '').strip()

    if not valor:
        raise RuntimeError(
            f'Falta la variable {nombre}.'
        )

    return valor


# ==========================================
# LEER ARCHIVOS
# ==========================================

def leer_archivo(ruta):
    if not ruta.is_file():
        raise FileNotFoundError(
            f'No existe {ruta}'
        )

    contenido = ruta.read_text(
        encoding='utf-8'
    ).strip()

    if not contenido:
        raise RuntimeError(
            f'El archivo está vacío: {ruta}'
        )

    return contenido


# ==========================================
# CONECTAR CON YOUTUBE
# ==========================================

def obtener_cliente_youtube():

    datos_cliente = json.loads(
        leer_secreto('YOUTUBE_CLIENT_SECRET')
    )

    datos_token = json.loads(
        leer_secreto('YOUTUBE_TOKEN')
    )

    cliente = (
        datos_cliente.get('installed')
        or datos_cliente.get('web')
    )

    if not cliente:
        raise RuntimeError(
            'El cliente OAuth no es válido.'
        )

    if (
        datos_token.get('client_id')
        != cliente.get('client_id')
    ):
        raise RuntimeError(
            'El token y el cliente OAuth '
            'no corresponden.'
        )

    credenciales = (
        Credentials.from_authorized_user_info(
            datos_token,
            scopes=SCOPES
        )
    )

    if not credenciales.valid:

        if not credenciales.refresh_token:
            raise RuntimeError(
                'Falta el refresh token.'
            )

        credenciales.refresh(
            Request()
        )

    return build(
        'youtube',
        'v3',
        credentials=credenciales,
        cache_discovery=False
    )


# ==========================================
# VERIFICAR CANAL DE YOUTUBE
# ==========================================

def verificar_canal(youtube, canal):

    canal_esperado = leer_secreto(
        'YOUTUBE_CHANNEL_ID'
    )

    respuesta = youtube.channels().list(
        part='snippet',
        mine=True
    ).execute()

    canales = respuesta.get(
        'items',
        []
    )

    if len(canales) != 1:
        raise RuntimeError(
            'No se ha podido identificar '
            'un único canal autorizado.'
        )

    canal_real = canales[0]['id']

    nombre_real = canales[0][
        'snippet'
    ]['title']

    print(
        'Canal autorizado:',
        nombre_real
    )

    print(
        'ID autorizado:',
        canal_real
    )

    if canal_real != canal_esperado:
        raise RuntimeError(
            'SEGURIDAD: el ID del canal '
            'no coincide. Subida cancelada.'
        )

    nombre_esperado = CANALES[
        canal
    ]['nombre']

    if (
        nombre_real.strip().casefold()
        != nombre_esperado.casefold()
    ):
        raise RuntimeError(
            'SEGURIDAD: el nombre del canal '
            'no coincide. Subida cancelada.'
        )

    print(
        'Identidad de YouTube verificada.'
    )


# ==========================================
# VERIFICAR MINIATURA
# ==========================================

def verificar_miniatura(
    youtube,
    video_id
):

    print(
        'Comprobando miniatura...'
    )

    for intento in range(1, 4):

        try:

            respuesta = youtube.videos().list(
                part='snippet',
                id=video_id
            ).execute()

            videos = respuesta.get(
                'items',
                []
            )

            if videos:

                miniaturas = (
                    videos[0]
                    .get('snippet', {})
                    .get('thumbnails', {})
                )

                if miniaturas:

                    print(
                        'YouTube devuelve miniaturas '
                        'para el vídeo.'
                    )

                    print(
                        'Esto no garantiza que '
                        'la portada personalizada '
                        'aparezca en Shorts.'
                    )

                    return

        except HttpError as error:

            print(
                'Aviso al verificar miniatura:',
                str(error)[:500]
            )

        if intento < 3:
            time.sleep(10)


# ==========================================
# SUBIR MINIATURA
# ==========================================

def subir_miniatura(
    youtube,
    video_id
):

    if not MINIATURA.is_file():

        print(
            'Aviso: no existe miniatura.'
        )

        return

    if MINIATURA.stat().st_size == 0:

        print(
            'Aviso: miniatura vacía.'
        )

        return

    try:

        from seguridad_multimedia import exigir_miniatura
        datos = json.loads((VIDEO.parent / "informe_seguridad_multimedia.json").read_text(encoding="utf-8"))
        exigir_miniatura(VIDEO, MINIATURA, datos.get("canal"), "short")
        media = MediaFileUpload(
            str(MINIATURA),
            mimetype='image/jpeg',
            resumable=False
        )

        youtube.thumbnails().set(
            videoId=video_id,
            media_body=media
        ).execute()

        print(
            'YouTube aceptó la solicitud '
            'de miniatura.'
        )

        verificar_miniatura(
            youtube,
            video_id
        )

    except HttpError as error:

        print(
            'Aviso: YouTube rechazó '
            'la miniatura:',
            str(error)[:800]
        )

    except Exception as error:

        print(
            'Aviso: error con la miniatura:',
            str(error)[:500]
        )


# ==========================================
# VERIFICAR PRIVACIDAD REAL
# ==========================================

def verificar_privacidad_youtube(
    youtube,
    video_id,
    esperada
):
    """
    Comprueba la privacidad real en YouTube.

    Se utiliza para ambos canales.

    Si la privacidad no coincide con
    la solicitada, se considera un error.
    """

    ultima = 'sin respuesta'

    for intento in range(1, 6):

        try:

            respuesta = youtube.videos().list(
                part='status',
                id=video_id
            ).execute()

            videos = respuesta.get(
                'items',
                []
            )

            if videos:

                real = (
                    videos[0]
                    .get('status', {})
                    .get('privacyStatus', '')
                )

                ultima = (
                    real
                    or 'sin privacidad en respuesta'
                )

                if real == esperada:

                    print(
                        'Privacidad VERIFICADA '
                        'en YouTube:',
                        real,
                        flush=True
                    )

                    return real

                if real in (
                    'public',
                    'unlisted',
                    'private'
                ):

                    raise RuntimeError(
                        'ALERTA DE PRIVACIDAD: '
                        f'YouTube indica {real!r} '
                        f'pero se solicitó {esperada!r}. '
                        f'Revisar inmediatamente '
                        f'el vídeo {video_id}.'
                    )

        except HttpError as error:

            ultima = str(error)[:250]

            print(
                'Verificación de privacidad '
                f'{intento}/5: {ultima}',
                flush=True
            )

        if intento < 5:
            time.sleep(3)

    raise RuntimeError(
        'No se pudo CONFIRMAR '
        'la privacidad del vídeo '
        f'{video_id}: {ultima}. '
        'Revisar en YouTube Studio.'
    )


# ==========================================
# GUARDAR RESULTADO
# ==========================================

def guardar_resultado(
    canal,
    video_id,
    privacidad_verificada=False,
    privacidad_real=None
):

    RESULTADO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    contenido = {
        'canal': canal,

        'video_id': video_id,

        'url': (
            'https://www.youtube.com/watch?v='
            + video_id
        ),

        'subido': True,

        'privacidad_solicitada': (
            CANALES[canal]['privacidad']
        ),

        'privacidad_real': privacidad_real,

        'privacidad_verificada': (
            privacidad_verificada
        )
    }

    RESULTADO.write_text(
        json.dumps(
            contenido,
            ensure_ascii=False,
            indent=2
        ) + '\n',
        encoding='utf-8'
    )


# ==========================================
# COMPROBAR CONFIGURACION DEL CANAL
# ==========================================

def verificar_permiso_publicacion(canal):
    """
    Dato Nebular:
        Permite sus subidas privadas.

    Alerta Binaria:
        Permite subir borradores privados
        aunque publicacion_habilitada sea false.

    El interruptor publicacion_habilitada
    solo autoriza publicaciones publicas.
    """

    if canal != 'alerta_binaria':
        return

    ruta = (
        RAIZ
        / 'canales'
        / 'alerta_binaria'
        / 'config.json'
    )

    if not ruta.is_file():
        raise RuntimeError(
            'SEGURIDAD: no existe la '
            'configuración de Alerta Binaria. '
            'Subida bloqueada.'
        )

    try:

        datos = json.loads(
            ruta.read_text(
                encoding='utf-8'
            )
        )

    except (
        OSError,
        UnicodeError,
        ValueError
    ) as error:

        raise RuntimeError(
            'SEGURIDAD: configuración '
            'de Alerta Binaria ilegible. '
            'Subida bloqueada.'
        ) from error

    if datos.get('id') != canal:
        raise RuntimeError(
            'SEGURIDAD: identidad '
            'de Alerta Binaria incoherente. '
            'Subida bloqueada.'
        )

    # Las subidas privadas están permitidas.

    if CANALES[canal]['privacidad'] == 'private':

        print(
            'Alerta Binaria: '
            'subida PRIVADA autorizada.'
        )

        return

    # Una publicación pública requeriría
    # autorización expresa.

    if datos.get(
        'publicacion_habilitada'
    ) is not True:

        raise RuntimeError(
            'PUBLICACIÓN BLOQUEADA: '
            'no está autorizada la '
            'publicación pública.'
        )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        '--canal',
        choices=list(CANALES),
        default=None
    )

    args = parser.parse_args()

    canal_entorno = os.environ.get(
        'CANAL',
        ''
    ).strip()

    if args.canal and canal_entorno:

        if args.canal != canal_entorno:

            raise RuntimeError(
                'SEGURIDAD: canal contradictorio.'
            )

    canal = (
        args.canal
        or canal_entorno
    )

    if canal not in CANALES:

        raise RuntimeError(
            'No se ha configurado '
            'un canal válido.'
        )

    # Comprobar la configuración antes
    # de contactar con YouTube.

    verificar_permiso_publicacion(
        canal
    )

    print(
        '=============================='
    )

    print(
        'SUBIDA A YOUTUBE'
    )

    print(
        'Canal:',
        CANALES[canal]['nombre']
    )

    print(
        '=============================='
    )

    # ======================================
    # VERIFICAR VIDEO
    # ======================================

    if not VIDEO.is_file():

        raise FileNotFoundError(
            'No existe videos/short.mp4'
        )

    if VIDEO.stat().st_size == 0:

        raise RuntimeError(
            'El vídeo está vacío.'
        )

    if RESULTADO.exists():
        RESULTADO.unlink()

    # ======================================
    # TITULO Y DESCRIPCION
    # ======================================

    titulo = leer_archivo(
        TITULO
    )

    descripcion = leer_archivo(
        DESCRIPCION
    )

    titulo = re.sub(
        r'\s+',
        ' ',
        titulo
    )[:100].strip()

    if not titulo:

        raise RuntimeError(
            'El título está vacío.'
        )

    if len(descripcion) > 5000:

        raise RuntimeError(
            'La descripción supera '
            'los 5000 caracteres.'
        )

    # ======================================
    # CONECTAR CON YOUTUBE
    # ======================================

    youtube = obtener_cliente_youtube()

    verificar_canal(
        youtube,
        canal
    )

    privacidad = (
        CANALES[canal]['privacidad']
    )

    # ======================================
    # PROTECCION OBLIGATORIA
    # AMBOS CANALES PRIVADOS
    # ======================================

    if privacidad != 'private':

        raise RuntimeError(
            'SEGURIDAD: no se admite '
            'ninguna subida pública. '
            'Los Shorts de ambos canales '
            'DEBEN ser privados.'
        )

    # ======================================
    # DATOS DEL VIDEO
    # ======================================

    cuerpo = {
        'snippet': {
            'title': titulo,

            'description': descripcion,

            'categoryId': '28',

            'tags': CANALES[canal]['tags']
        },

        'status': {
            'privacyStatus': 'private',

            'selfDeclaredMadeForKids': False
        }
    }

    print(
        'Título:',
        titulo
    )

    print(
        'Privacidad solicitada: PRIVATE'
    )

    print(
        'Iniciando subida privada...'
    )

    # ======================================
    # SUBIR VIDEO
    # ======================================

    from seguridad_multimedia import exigir_evidencia
    exigir_evidencia(VIDEO, canal, "short")
    from seguridad_multimedia import exigir_miniatura
    exigir_miniatura(VIDEO, MINIATURA, canal, "short")

    media = MediaFileUpload(
        str(VIDEO),
        mimetype='video/mp4',
        chunksize=5 * 1024 * 1024,
        resumable=True
    )

    solicitud = youtube.videos().insert(
        part='snippet,status',
        body=cuerpo,
        media_body=media
    )

    respuesta_subida = None

    while respuesta_subida is None:

        progreso, respuesta_subida = (
            solicitud.next_chunk()
        )

        if progreso:

            print(
                'Subida: '
                f'{progreso.progress() * 100:.1f}%'
            )

    video_id = (
        respuesta_subida['id']
    )

    print(
        'Vídeo subido. '
        'Verificando privacidad...'
    )

    print(
        'Enlace: '
        'https://www.youtube.com/watch?v='
        + video_id
    )

    # ======================================
    # VERIFICAR PRIVACIDAD EN YOUTUBE
    # ======================================

    privacidad_real = verificar_privacidad_youtube(
        youtube,
        video_id,
        'private'
    )

    # Solo se marca como correcto
    # cuando la privacidad está confirmada.

    guardar_resultado(
        canal,
        video_id,
        privacidad_verificada=True,
        privacidad_real=privacidad_real
    )

    # ======================================
    # MINIATURA
    # ======================================

    subir_miniatura(
        youtube,
        video_id
    )

    print(
        '=============================='
    )

    print(
        'SUBIDA PRIVADA COMPLETADA'
    )

    print(
        'Canal:',
        CANALES[canal]['nombre']
    )

    print(
        'Privacidad:',
        privacidad_real
    )

    print(
        '=============================='
    )


if __name__ == '__main__':
    main()
