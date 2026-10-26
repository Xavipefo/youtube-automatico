"""Comprobaciones previas de documentales de Dato Nebular.

Solo lee el repositorio y verifica dependencias.
No genera ni publica videos.

Ejecutar despues de preparar llama.cpp, Qwen3 y Piper,
pero antes de generar el guion.
"""

import ast
import importlib.util
import json
import os
import re
import shutil
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parent

WORKFLOW = (
    RAIZ
    / ".github/workflows/dato_nebular_documentales.yml"
)

TEMAS = (
    RAIZ
    / "canales/dato_nebular/temas_largos.json"
)

HISTORIAL = (
    RAIZ
    / "canales/dato_nebular/historial_largos.json"
)

MODELO = RAIZ / "modelo.gguf"

LLAMA = (
    RAIZ / "llama.cpp/build/bin/llama-cli"
)

PIPER_VOZ = (
    RAIZ / "voz/es_ES-sharvard-medium.onnx"
)

PIPER_CONFIG = (
    RAIZ / "voz/es_ES-sharvard-medium.onnx.json"
)

RESULTADO_ANTERIOR = (
    RAIZ
    / "videos_largos/trabajo/youtube_largo_resultado.json"
)


# ==========================================
# ARCHIVOS NECESARIOS
# ==========================================

MODULOS = [
    "generar_guion_largo.py",
    "generar_voz_larga.py",
    "generar_imagenes_largas.py",
    "generar_video_largo.py",
    "generar_presentacion_larga.py",
    "subir_youtube_largo.py",
    "subir_youtube.py",
]

PASOS = [
    "generar_guion_largo.py",
    "generar_voz_larga.py",
    "generar_imagenes_largas.py",
    "generar_video_largo.py",
    "generar_presentacion_larga.py",
    "subir_youtube_largo.py",
]

FALLOS = []


# ==========================================
# INFORMAR DE RESULTADOS
# ==========================================

def bien(mensaje):

    print(
        "OK   " + mensaje,
        flush=True
    )


def mal(mensaje):

    FALLOS.append(mensaje)

    print(
        "ERROR " + mensaje,
        flush=True
    )


# ==========================================
# COMPROBAR CODIGO PYTHON
# ==========================================

def comprobar_codigo():

    print("\n[1] Código Python")

    for nombre in MODULOS:

        ruta = RAIZ / nombre

        if not ruta.is_file():

            mal(
                "Falta " + nombre
            )

            continue

        try:

            arbol = ast.parse(
                ruta.read_text(
                    encoding="utf-8"
                ),
                filename=nombre
            )

        except (
            SyntaxError,
            UnicodeError,
            OSError
        ) as error:

            mal(
                "Error de sintaxis en "
                + nombre
                + ": "
                + str(error)
            )

            continue

        funciones = any(
            isinstance(
                nodo,
                ast.FunctionDef
            )
            for nodo in ast.walk(arbol)
        )

        if not funciones:

            mal(
                nombre
                + " no contiene funciones"
            )

        else:

            bien(
                nombre
                + ": sintaxis válida"
            )


# ==========================================
# COMPROBAR TEMAS INDEPENDIENTES
# ==========================================

def comprobar_temas():

    print("\n[2] Temas independientes")

    if not TEMAS.is_file():

        mal(
            "Falta "
            "canales/dato_nebular/temas_largos.json"
        )

        return

    try:

        temas = json.loads(
            TEMAS.read_text(
                encoding="utf-8"
            )
        )

        if (
            not isinstance(temas, list)
            or not temas
        ):

            raise ValueError(
                "Se espera una lista no vacía"
            )

        ids = set()

        for indice, tema in enumerate(
            temas,
            1
        ):

            if not isinstance(
                tema,
                dict
            ):

                raise ValueError(
                    f"Tema {indice} no es un objeto"
                )

            identificador = tema.get(
                "id",
                ""
            )

            if (
                not isinstance(
                    identificador,
                    str
                )
                or not re.fullmatch(
                    r"[a-z0-9-]+",
                    identificador
                )
            ):

                raise ValueError(
                    f"ID incorrecto en tema {indice}"
                )

            if identificador in ids:

                raise ValueError(
                    "ID repetido: "
                    + identificador
                )

            ids.add(
                identificador
            )

            for campo in (
                "tema",
                "enfoque"
            ):

                valor = tema.get(
                    campo
                )

                if (
                    not isinstance(
                        valor,
                        str
                    )
                    or not valor.strip()
                ):

                    raise ValueError(
                        f"Falta {campo} en "
                        + identificador
                    )

            capitulos = tema.get(
                "capitulos"
            )

            if (
                not isinstance(
                    capitulos,
                    list
                )
                or len(capitulos) != 7
                or not all(
                    isinstance(c, str)
                    and c.strip()
                    for c in capitulos
                )
            ):

                raise ValueError(
                    identificador
                    + " necesita siete capítulos"
                )

            busquedas = tema.get(
                "busquedas_capitulos"
            )

            if busquedas is not None:

                if (
                    not isinstance(
                        busquedas,
                        list
                    )
                    or len(busquedas) != 7
                ):

                    raise ValueError(
                        identificador
                        + ": las búsquedas deben "
                        "contener siete consultas"
                    )

        # ==================================
        # COMPROBAR HISTORIAL
        # ==================================

        if HISTORIAL.is_file():

            historial = json.loads(
                HISTORIAL.read_text(
                    encoding="utf-8"
                )
            )

            if not isinstance(
                historial,
                list
            ):

                raise ValueError(
                    "El historial no es una lista"
                )

            usados = set()

            for elemento in historial:

                if isinstance(
                    elemento,
                    str
                ):

                    usados.add(
                        elemento
                    )

                elif (
                    isinstance(
                        elemento,
                        dict
                    )
                    and isinstance(
                        elemento.get("id"),
                        str
                    )
                ):

                    usados.add(
                        elemento["id"]
                    )

                else:

                    raise ValueError(
                        "Entrada inválida "
                        "en historial_largos.json"
                    )

            disponibles = len(
                ids - usados
            )

            if disponibles == 0:

                raise ValueError(
                    "No quedan temas nuevos "
                    "para documentales"
                )

            bien(
                f"{len(temas)} temas; "
                f"{disponibles} disponibles"
            )

        else:

            bien(
                f"{len(temas)} temas disponibles; "
                "historial pendiente de crear"
            )

    except (
        OSError,
        ValueError
    ) as error:

        mal(
            "Configuración de temas: "
            + str(error)
        )


# ==========================================
# COMPROBAR WORKFLOW
# ==========================================

def comprobar_workflow():

    print("\n[3] Workflow y subida privada")

    if not WORKFLOW.is_file():

        mal(
            "Falta el workflow "
            "dato_nebular_documentales.yml"
        )

        return

    texto = WORKFLOW.read_text(
        encoding="utf-8"
    )

    # ======================================
    # EJECUCION MANUAL
    # ======================================

    manual = re.search(
        r"(?m)^\s*workflow_dispatch\s*:",
        texto
    )

    if manual:

        bien(
            "Ejecución manual disponible"
        )

    else:

        mal(
            "No se encuentra workflow_dispatch"
        )

    # ======================================
    # IMPEDIR PROGRAMACION AUTOMATICA
    # ======================================

    programado = re.search(
        r"(?m)^\s*schedule\s*:",
        texto
    )

    if programado:

        mal(
            "Existe una programación "
            "automática no prevista"
        )

    else:

        bien(
            "Sin programación automática"
        )

    # ======================================
    # COMPROBAR REFERENCIAS A SECRETOS
    # ======================================

    secretos = (
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_TOKEN",
        "YOUTUBE_CHANNEL_ID"
    )

    for secreto in secretos:

        esperado = (
            "${{ secrets."
            + secreto
            + " }}"
        )

        if esperado not in texto:

            mal(
                "El workflow no utiliza "
                "el secreto " + secreto
            )

        else:

            bien(
                "Referencia al secreto "
                + secreto
                + " encontrada"
            )

    # ======================================
    # COMPROBAR ORDEN DE MODULOS
    # ======================================

    posiciones = [
        texto.find(
            "python " + nombre
        )
        for nombre in PASOS
    ]

    if (
        any(p < 0 for p in posiciones)
        or posiciones != sorted(posiciones)
    ):

        mal(
            "Los módulos no están "
            "en el orden esperado"
        )

    else:

        bien(
            "Orden de ejecución correcto"
        )

    # ======================================
    # COMPROBAR PRIVACIDAD DEL PUBLICADOR
    # ======================================

    ruta = (
        RAIZ / "subir_youtube_largo.py"
    )

    if not ruta.is_file():
        return

    try:

        arbol = ast.parse(
            ruta.read_text(
                encoding="utf-8"
            )
        )

        valores = []

        for nodo in ast.walk(
            arbol
        ):

            if not isinstance(
                nodo,
                ast.Dict
            ):

                continue

            for clave, valor in zip(
                nodo.keys,
                nodo.values
            ):

                if (
                    isinstance(
                        clave,
                        ast.Constant
                    )
                    and clave.value
                    == "privacyStatus"
                ):

                    if isinstance(
                        valor,
                        ast.Constant
                    ):

                        valores.append(
                            valor.value
                        )

                    else:

                        valores.append(
                            None
                        )

        if (
            valores
            and all(
                v == "private"
                for v in valores
            )
        ):

            bien(
                "El publicador solicita "
                "privacidad PRIVATE"
            )

        else:

            mal(
                "No se ha podido confirmar "
                "la configuración privada"
            )

    except (
        OSError,
        SyntaxError
    ) as error:

        mal(
            "Error comprobando privacidad: "
            + str(error)
        )


# ==========================================
# COMPROBAR DEPENDENCIAS Y MODELOS
# ==========================================

def comprobar_herramientas():

    print("\n[4] Herramientas y modelos")

    # ======================================
    # HERRAMIENTAS DEL SISTEMA
    # ======================================

    for programa in (
        "ffmpeg",
        "ffprobe",
        "piper"
    ):

        if shutil.which(
            programa
        ):

            bien(
                programa + " disponible"
            )

        else:

            mal(
                "Falta " + programa
            )

    # ======================================
    # BIBLIOTECAS PYTHON
    # ======================================

    librerias = (
        "PIL",
        "googleapiclient",
        "google.oauth2.credentials"
    )

    for libreria in librerias:

        try:

            disponible = (
                importlib.util.find_spec(
                    libreria
                )
                is not None
            )

        except (
            ImportError,
            ModuleNotFoundError
        ):

            disponible = False

        if disponible:

            bien(
                "Biblioteca "
                + libreria
                + " disponible"
            )

        else:

            mal(
                "Falta biblioteca "
                + libreria
            )

    # ======================================
    # LLAMA.CPP
    # ======================================

    if (
        LLAMA.is_file()
        and os.access(
            LLAMA,
            os.X_OK
        )
    ):

        bien(
            "llama-cli disponible"
        )

    else:

        mal(
            "llama-cli no existe "
            "o no es ejecutable"
        )

    # ======================================
    # MODELO QWEN3
    # ======================================

    if (
        MODELO.is_file()
        and MODELO.stat().st_size
        > 100_000_000
    ):

        bien(
            "Modelo Qwen3 presente"
        )

    else:

        mal(
            "Modelo Qwen3 ausente "
            "o incompleto"
        )

    # ======================================
    # VOZ PIPER
    # ======================================

    if (
        PIPER_VOZ.is_file()
        and PIPER_VOZ.stat().st_size
        > 100_000
    ):

        bien(
            "Modelo Piper presente"
        )

    else:

        mal(
            "Modelo Piper ausente "
            "o incompleto"
        )

    # ======================================
    # CONFIGURACION DE PIPER
    # ======================================

    if PIPER_CONFIG.is_file():

        try:

            configuracion = json.loads(
                PIPER_CONFIG.read_text(
                    encoding="utf-8"
                )
            )

            if isinstance(
                configuracion,
                dict
            ):

                bien(
                    "Configuración de Piper válida"
                )

            else:

                mal(
                    "Configuración de Piper "
                    "incorrecta"
                )

        except (
            OSError,
            ValueError
        ):

            mal(
                "No se puede leer la "
                "configuración de Piper"
            )

    else:

        mal(
            "Falta el archivo de "
            "configuración de Piper"
        )


# ==========================================
# COMPROBAR POSIBLES DUPLICADOS LOCALES
# ==========================================

def comprobar_restos():

    print("\n[5] Posibles subidas anteriores")

    if not RESULTADO_ANTERIOR.is_file():

        bien(
            "No hay comprobante "
            "de subida anterior"
        )

        return

    try:

        contenido = json.loads(
            RESULTADO_ANTERIOR.read_text(
                encoding="utf-8"
            )
        )

        if (
            isinstance(
                contenido,
                dict
            )
            and contenido.get(
                "video_id"
            )
        ):

            mal(
                "Ya existe un ID de YouTube: "
                + str(
                    contenido["video_id"]
                )
                + ". Revisar antes de repetir."
            )

        else:

            bien(
                "No hay ID anterior registrado"
            )

    except (
        OSError,
        ValueError
    ) as error:

        mal(
            "Comprobante de YouTube inválido: "
            + str(error)
        )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    if os.environ.get(
        "CANAL"
    ) != "dato_nebular":

        mal(
            "CANAL debe ser dato_nebular"
        )

    comprobar_codigo()

    comprobar_temas()

    comprobar_workflow()

    comprobar_herramientas()

    comprobar_restos()

    # ======================================
    # RESULTADO FINAL
    # ======================================

    if FALLOS:

        print(
            "\nPREFLIGHT RECHAZADO",
            flush=True
        )

        for fallo in FALLOS:

            print(
                " - " + fallo,
                flush=True
            )

    else:

        print(
            "\nPREFLIGHT APROBADO",
            flush=True
        )

    # ======================================
    # RESUMEN PARA GITHUB ACTIONS
    # ======================================

    resumen = os.environ.get(
        "GITHUB_STEP_SUMMARY"
    )

    if resumen:

        with open(
            resumen,
            "a",
            encoding="utf-8"
        ) as archivo:

            archivo.write(
                "## Dato Nebular: preflight\n\n"
            )

            estado = (
                "RECHAZADO"
                if FALLOS
                else "APROBADO"
            )

            archivo.write(
                f"**{estado}**\n\n"
            )

            for fallo in FALLOS:

                archivo.write(
                    "- "
                    + fallo.replace(
                        "\n",
                        " "
                    )
                    + "\n"
                )

    return (
        1 if FALLOS else 0
    )


if __name__ == "__main__":

    sys.exit(
        main()
    )
