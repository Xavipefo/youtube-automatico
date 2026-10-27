"""Fase 12: barreras de integridad y control de ejecución de documentales.

No genera contenido, no usa credenciales y no cambia la privacidad.
Se ejecuta mediante --fase antes o después de cada etapa importante.
"""

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
TRABAJO = BASE / "videos_largos" / "trabajo"
AUDIO = TRABAJO / "audio"
INFORME = TRABAJO / "control_ejecucion_fase12.json"

FASES = (
    "inicio",
    "guion",
    "audio",
    "imagenes",
    "video",
    "presentacion",
    "resumen",
)

LIMITE_MINUTOS = 78
DISCO_MINIMO_GB = 1.0

MODULOS = (
    "generar_guion_largo.py",
    "generar_voz_larga.py",
    "mejorar_voz_larga_nebular.py",
    "auditar_guion_largo_nebular.py",
    "generar_imagenes_largas.py",
    "optimizar_visuales_largos_nebular.py",
    "generar_video_largo.py",
    "generar_presentacion_larga.py",
    "revisar_presentacion_larga_nebular.py",
    "subir_youtube_largo.py",
    "verificar_documental_largo.py",
)


# ==========================================
# LECTURA DE ARCHIVOS
# ==========================================

def leer_json(ruta):

    if not ruta.is_file():

        raise ValueError(
            f"Falta el archivo: {ruta.relative_to(BASE)}"
        )

    return json.loads(
        ruta.read_text(encoding="utf-8")
    )


# ==========================================
# GUARDAR INFORME
# ==========================================

def guardar(datos):

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    temporal = INFORME.with_suffix(
        ".json.tmp"
    )

    temporal.write_text(
        json.dumps(
            datos,
            indent=2,
            ensure_ascii=False
        ) + "\n",
        encoding="utf-8"
    )

    os.replace(
        temporal,
        INFORME
    )


# ==========================================
# INFORME INICIAL
# ==========================================

def documento_base():

    return {
        "canal": "dato_nebular",

        "inicio_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "inicio_epoch": time.time(),

        "limite_job_minutos": 90,

        "limite_recomendado_desde_preflight": LIMITE_MINUTOS,

        "pasos": [],

        "avisos": [
            "Los minutos estimados no sustituyen "
            "los datos de facturación de GitHub."
        ],

        "estado": "en_proceso",
    }


# ==========================================
# COMPROBAR CANAL
# ==========================================

def confirmar_canal():

    if os.environ.get(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise ValueError(
            "Solo se permite CANAL=dato_nebular"
        )


# ==========================================
# CONTROL PREVIO
# ==========================================

def revision_inicial():

    avisos = []

    # Comprobar los módulos existentes.

    for nombre in MODULOS:

        ruta = BASE / nombre

        if not ruta.is_file():

            raise ValueError(
                "Falta un módulo de las fases anteriores: "
                + nombre
            )

        ast.parse(
            ruta.read_text(
                encoding="utf-8"
            ),
            filename=nombre
        )

    # Verificar workflow manual.

    workflow = (
        BASE
        / ".github/workflows/dato_nebular_documentales.yml"
    )

    contenido = workflow.read_text(
        encoding="utf-8"
    )

    if not re.search(
        r"(?m)^\s*workflow_dispatch\s*:",
        contenido
    ):

        raise ValueError(
            "Documentales sin activación manual"
        )

    if re.search(
        r"(?m)^\s*schedule\s*:",
        contenido
    ):

        raise ValueError(
            "Los documentales no deben "
            "tener programación automática"
        )

    if (
        "python subir_youtube_largo.py"
        not in contenido
    ):

        raise ValueError(
            "No se encuentra el publicador "
            "privado de documentales"
        )

    # Verificar temas disponibles.

    temas = leer_json(
        BASE / "canales/dato_nebular/temas_largos.json"
    )

    historial = leer_json(
        BASE / "canales/dato_nebular/historial_largos.json"
    )

    if (
        not isinstance(temas, list)
        or not isinstance(historial, list)
    ):

        raise ValueError(
            "El catálogo y el historial "
            "deben ser listas"
        )

    ids = {
        tema.get("id")
        for tema in temas
        if isinstance(tema, dict)
    }

    publicados = {
        item
        if isinstance(item, str)
        else item.get("id")
        for item in historial
        if isinstance(item, (dict, str))
    }

    if not ids or not (ids - publicados):

        raise ValueError(
            "No quedan temas nuevos de documentales"
        )

    if len(ids) != len(temas):

        raise ValueError(
            "Hay identificadores duplicados "
            "o incompletos"
        )

    # Comprobar espacio disponible.

    libre = (
        shutil.disk_usage(BASE).free
        / (1024 ** 3)
    )

    if libre < 3.0:

        avisos.append(
            f"Poco espacio disponible: {libre:.1f} GB"
        )

    return {
        "temas_disponibles": len(
            ids - publicados
        ),

        "disco_libre_gb": round(
            libre,
            2
        ),
    }, avisos


# ==========================================
# COMPROBAR GUION
# ==========================================

def revision_guion():

    tema = leer_json(
        TRABAJO / "tema.json"
    )

    capitulos = leer_json(
        TRABAJO / "capitulos.json"
    )

    guion = (
        TRABAJO / "guion.txt"
    ).read_text(
        encoding="utf-8"
    ).strip()

    if (
        not isinstance(tema, dict)
        or not tema.get("id")
    ):

        raise ValueError(
            "El documental no tiene "
            "identificador de tema"
        )

    if (
        not isinstance(capitulos, list)
        or len(capitulos) != 9
    ):

        raise ValueError(
            "El guion debe tener nueve secciones"
        )

    tipos = [
        seccion.get("tipo")
        if isinstance(seccion, dict)
        else None
        for seccion in capitulos
    ]

    if tipos != (
        ["apertura"]
        + ["capitulo"] * 7
        + ["cierre"]
    ):

        raise ValueError(
            "El orden de capítulos no es correcto"
        )

    cantidad = len(
        guion.split()
    )

    if not 1000 <= cantidad <= 2500:

        raise ValueError(
            "El guion no tiene "
            "la extensión esperada"
        )

    if any(
        not isinstance(
            seccion.get("texto"),
            str
        )
        or len(
            seccion["texto"].split()
        ) < 40
        for seccion in capitulos
    ):

        raise ValueError(
            "Hay una sección vacía "
            "o demasiado breve"
        )

    return {
        "tema_id": tema["id"],
        "palabras_guion": cantidad,
    }, []


# ==========================================
# COMPROBAR AUDIO
# ==========================================

def revision_audio():

    temporal = leer_json(
        AUDIO / "timeline.json"
    )

    ruta = AUDIO / "narracion.wav"

    if not ruta.is_file():

        raise ValueError(
            "No se encontró el audio definitivo"
        )

    with wave.open(
        str(ruta),
        "rb"
    ) as archivo:

        if (
            archivo.getframerate() <= 0
            or archivo.getnframes() <= 0
        ):

            raise ValueError(
                "Narración WAV vacía"
            )

        segundos = (
            archivo.getnframes()
            / archivo.getframerate()
        )

    duracion_json = float(
        temporal.get(
            "duracion_total_segundos",
            0
        )
    )

    if not 600 <= segundos <= 900:

        raise ValueError(
            "Audio fuera de 10-15 minutos: "
            f"{segundos:.2f} s"
        )

    if abs(
        segundos - duracion_json
    ) > 0.20:

        raise ValueError(
            "La duración de timeline.json "
            "no coincide con el WAV"
        )

    partes = temporal.get(
        "secciones",
        []
    )

    if (
        not isinstance(partes, list)
        or len(partes) != 9
    ):

        raise ValueError(
            "Timeline incompleto"
        )

    for indice, parte in enumerate(partes):

        if parte.get("indice") != indice:

            raise ValueError(
                "El orden de las marcas "
                "del audio es incorrecto"
            )

        inicio = float(
            parte["inicio_segundos"]
        )

        fin = float(
            parte["fin_seccion_segundos"]
        )

        if not (
            0 <= inicio < fin <= segundos + 0.2
        ):

            raise ValueError(
                "Sección de audio "
                "con marcas fuera de rango"
            )

    return {
        "duracion_audio_s": round(
            segundos,
            2
        ),
        "secciones": 9,
    }, []


# ==========================================
# COMPROBAR ESCENAS
# ==========================================

def revision_imagenes():

    plan = leer_json(
        TRABAJO / "plan_visual.json"
    )

    temporal = leer_json(
        AUDIO / "timeline.json"
    )

    if (
        plan.get("canal") != "dato_nebular"
        or plan.get("formato") != "16:9"
    ):

        raise ValueError(
            "Plan visual no válido"
        )

    if plan.get("resolucion") != [1280, 720]:

        raise ValueError(
            "Resolución incorrecta"
        )

    diferencia = abs(
        float(plan["duracion_total_segundos"])
        - float(temporal["duracion_total_segundos"])
    )

    if diferencia > 0.2:

        raise ValueError(
            "Plan visual y audio "
            "no están sincronizados"
        )

    escenas = plan.get(
        "escenas",
        []
    )

    if (
        not isinstance(escenas, list)
        or len(escenas) < 10
    ):

        raise ValueError(
            "Hay pocas escenas para un documental"
        )

    raiz_imagenes = (
        TRABAJO / "imagenes"
    ).resolve()

    anterior = 0.0

    for indice, escena in enumerate(escenas):

        ruta = (
            TRABAJO / escena["archivo"]
        ).resolve()

        if (
            not ruta.is_relative_to(raiz_imagenes)
            or not ruta.is_file()
            or ruta.stat().st_size < 1000
        ):

            raise ValueError(
                "Imagen ausente o inválida "
                f"en escena {indice}"
            )

        inicio = float(
            escena["inicio"]
        )

        fin = float(
            escena["fin"]
        )

        if (
            abs(inicio - anterior) > 0.2
            or fin <= inicio
        ):

            raise ValueError(
                "Hueco o solapamiento "
                f"en escena {indice}"
            )

        anterior = fin

    if escenas[-1].get(
        "tipo"
    ) != "pantalla_final":

        raise ValueError(
            "Falta la pantalla final"
        )

    if abs(
        anterior
        - float(plan["duracion_total_segundos"])
    ) > 0.2:

        raise ValueError(
            "Las escenas no cubren "
            "toda la duración"
        )

    return {
        "escenas": len(escenas),
    }, []


# ==========================================
# COMPROBAR VÍDEO
# ==========================================

def revision_video():

    ruta = TRABAJO / "documental.mp4"

    if (
        not ruta.is_file()
        or ruta.stat().st_size < 200000
    ):

        raise ValueError(
            "No existe un MP4 válido"
        )

    comando = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height",
        "-of", "json",
        str(ruta),
    ]

    resultado = subprocess.run(
        comando,
        text=True,
        capture_output=True,
        check=True,
        timeout=40
    )

    datos = json.loads(
        resultado.stdout
    )

    pistas = datos.get(
        "streams",
        []
    )

    video = next(
        (
            p
            for p in pistas
            if p.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            p
            for p in pistas
            if p.get("codec_type") == "audio"
        ),
        None
    )

    if not video or not audio:

        raise ValueError(
            "El MP4 debe contener "
            "vídeo y audio"
        )

    if (
        video.get("width"),
        video.get("height")
    ) != (1280, 720):

        raise ValueError(
            "Resolución final incorrecta"
        )

    if (
        video.get("codec_name"),
        audio.get("codec_name")
    ) != ("h264", "aac"):

        raise ValueError(
            "Códecs inesperados"
        )

    duracion = float(
        datos["format"]["duration"]
    )

    if not 600 <= duracion <= 901:

        raise ValueError(
            "Documental fuera de 10-15 minutos"
        )

    duracion_voz = float(
        leer_json(
            AUDIO / "timeline.json"
        )["duracion_total_segundos"]
    )

    if abs(
        duracion - duracion_voz
    ) > 2.0:

        raise ValueError(
            "Vídeo y narración "
            "tienen distinta duración"
        )

    return {
        "duracion_video_s": round(
            duracion,
            2
        ),

        "tamano_video_mb": round(
            ruta.stat().st_size / 1e6,
            1
        ),
    }, []


# ==========================================
# COMPROBAR PRESENTACIÓN
# ==========================================

def revision_presentacion():

    tema = leer_json(
        TRABAJO / "tema.json"
    )

    presentacion = leer_json(
        TRABAJO / "presentacion.json"
    )

    if (
        presentacion.get("canal") != "dato_nebular"
        or presentacion.get("tema_id") != tema.get("id")
        or presentacion.get("privacidad_prevista") != "private"
        or presentacion.get("revision_manual_obligatoria") is not True
    ):

        raise ValueError(
            "No se confirma la presentación "
            "para subida privada"
        )

    for nombre in (
        "titulo.txt",
        "descripcion.txt",
        "capitulos_youtube.txt"
    ):

        ruta = TRABAJO / nombre

        if (
            not ruta.is_file()
            or not ruta.read_text(
                encoding="utf-8"
            ).strip()
        ):

            raise ValueError(
                "Archivo de presentación vacío: "
                + nombre
            )

    for nombre in (
        "miniatura.jpg",
        "miniatura_alternativa_2.jpg",
        "miniatura_alternativa_3.jpg"
    ):

        ruta = TRABAJO / nombre

        if (
            not ruta.is_file()
            or ruta.stat().st_size >= 2 * 1024 * 1024
        ):

            raise ValueError(
                "Miniatura ausente "
                "o demasiado grande: "
                + nombre
            )

    if not (
        TRABAJO
        / "comparativa_portadas_fase11.jpg"
    ).is_file():

        raise ValueError(
            "Falta la comparativa de "
            "miniaturas de la Fase 11"
        )

    return {
        "tema_id": tema["id"],
        "privacidad": "private",
        "miniaturas": 3,
    }, []


# ==========================================
# FUNCIONES DE REVISIÓN
# ==========================================

REVISIONES = {
    "inicio": revision_inicial,
    "guion": revision_guion,
    "audio": revision_audio,
    "imagenes": revision_imagenes,
    "video": revision_video,
    "presentacion": revision_presentacion,
}


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--fase",
        choices=FASES,
        required=True
    )

    args = parser.parse_args()

    confirmar_canal()

    if args.fase == "inicio":

        informe = documento_base()

    else:

        informe = leer_json(
            INFORME
        )

        if informe.get("canal") != "dato_nebular":

            raise ValueError(
                "Informe de ejecución "
                "de otro canal"
            )

    # ======================================
    # GENERAR RESUMEN
    # ======================================

    if args.fase == "resumen":

        minutos = round(
            (
                time.time()
                - informe["inicio_epoch"]
            ) / 60,
            2
        )

        informe[
            "minutos_estimados_desde_preflight"
        ] = minutos

        if informe.get("estado") == "en_proceso":

            informe["estado"] = (
                "interrumpido_o_pendiente"
            )

        guardar(informe)

        mensaje = [
            "### Dato Nebular — Control de ejecución Fase 12",

            f"- Estado de controles: "
            f"**{informe['estado']}**",

            f"- Tiempo transcurrido desde "
            f"control inicial: **{minutos:.1f} min**",

            "- Este tiempo no equivale a "
            "minutos facturados por GitHub.",

            "- Los documentales siguen requiriendo "
            "revisión antes de hacerlos públicos.",
        ]

        for paso in informe.get(
            "pasos",
            []
        ):

            mensaje.append(
                f"- {paso['fase']}: "
                f"{paso['estado']} "
                f"({paso['minuto_desde_inicio']:.1f} min)"
            )

        texto = "\n".join(
            mensaje
        ) + "\n"

        print(texto)

        destino = os.environ.get(
            "GITHUB_STEP_SUMMARY"
        )

        if destino:

            with open(
                destino,
                "a",
                encoding="utf-8"
            ) as archivo:

                archivo.write(texto)

        return

    # ======================================
    # COMPROBAR TIEMPO DE EJECUCIÓN
    # ======================================

    minutos = (
        time.time()
        - informe["inicio_epoch"]
    ) / 60

    registro = {
        "fase": args.fase,

        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "minuto_desde_inicio": round(
            minutos,
            2
        ),
    }

    try:

        if (
            args.fase in (
                "imagenes",
                "video",
                "presentacion"
            )
            and minutos > LIMITE_MINUTOS
        ):

            raise ValueError(
                "Límite preventivo de "
                f"{LIMITE_MINUTOS} minutos "
                "superado"
            )

        if args.fase == "imagenes":

            libre = (
                shutil.disk_usage(BASE).free
                / (1024 ** 3)
            )

            if libre < DISCO_MINIMO_GB:

                raise ValueError(
                    "Solo quedan "
                    f"{libre:.2f} GB de disco"
                )

        informacion, avisos = (
            REVISIONES[args.fase]()
        )

        registro.update({
            "estado": "correcto",
            "datos": informacion,
        })

        informe["avisos"].extend(
            avisos
        )

        if args.fase == "presentacion":

            informe["estado"] = (
                "listo_para_subida_privada"
            )

    except Exception as error:

        registro.update({
            "estado": "bloqueado",
            "error": str(error),
        })

        informe["estado"] = "bloqueado"

        informe["pasos"].append(
            registro
        )

        guardar(
            informe
        )

        print(
            f"ERROR FASE 12 [{args.fase}]: "
            f"{error}",
            file=sys.stderr
        )

        sys.exit(1)

    # ======================================
    # GUARDAR RESULTADO
    # ======================================

    informe["pasos"].append(
        registro
    )

    guardar(
        informe
    )

    print(
        f"OK FASE 12 [{args.fase}]: "
        + json.dumps(
            informacion,
            ensure_ascii=False
        ),
        flush=True
    )


if __name__ == "__main__":
    main()
