"""Control de calidad para Shorts de Dato Nebular.

Compatible con créditos antiguos y recientes:
- Archivo/Autor/Licencia/Licencia URL/Fuente.
- Wikimedia Commons en una sola línea.
- Créditos de clips Wikimedia.
- Créditos de Pexels.

Una licencia URL vacía no provoca un fallo si el recurso
está identificado como dominio público o CC0.

Las licencias desconocidas y las atribuciones CC BY
incompletas siguen bloqueando el vídeo.

No modifica el vídeo ni su privacidad.
"""

import argparse
import json
import re
import subprocess
import wave

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


BASE = Path(__file__).resolve().parent

GUIONES = BASE / "guiones"
VIDEOS = BASE / "videos"

RESULTADO = GUIONES / "control_calidad_short.json"


# =====================================================
# LEER ARCHIVOS
# =====================================================

def leer_texto(ruta):

    if not ruta.is_file():
        raise ValueError(
            f"No existe: {ruta.relative_to(BASE)}"
        )

    texto = ruta.read_text(
        encoding="utf-8"
    ).strip()

    if not texto:
        raise ValueError(
            f"Archivo vacío: {ruta.relative_to(BASE)}"
        )

    return texto


def leer_json_opcional(ruta, errores):

    if not ruta.is_file():
        return None

    try:
        valor = json.loads(
            ruta.read_text(encoding="utf-8")
        )

        if not isinstance(valor, dict):
            raise ValueError(
                "Se esperaba un objeto JSON"
            )

        return valor

    except (ValueError, OSError) as error:

        errores.append(
            f"JSON inválido en {ruta.name}: {error}"
        )

        return None


# =====================================================
# VALIDAR URL DE PROCEDENCIA
# =====================================================

def url_valida(url, proveedor):

    try:
        parsed = urlsplit(
            url.strip()
        )

    except ValueError:
        return False

    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
    ):
        return False

    host = (
        parsed.hostname or ""
    ).lower()

    if proveedor == "pexels":

        return host in (
            "www.pexels.com",
            "pexels.com"
        )

    if proveedor=="inaturalist":
        from proveedor_inaturalist_dn112 import fuente_valida
        return fuente_valida(url)
    return host == "commons.wikimedia.org"


# =====================================================
# RECONOCER LICENCIAS
# =====================================================

def licencia_tipo(nombre):

    clave = re.sub(
        r"[^a-z0-9]",
        "",
        nombre.casefold()
    )

    # Licencias y etiquetas de dominio público

    if clave.startswith("cc0") or clave in {
        "publicdomain",
        "pd",
        "pdold",
        "pdus",
        "pdusgov",
        "pdusgovnasa",
        "pdnasa",
        "pdusgovmilitary",
        "pdukgov",
        "pdart",
        "pdself"
    }:
        return "dominio_publico"

    # Creative Commons BY.
    # No aceptar automáticamente NC, ND ni SA.

    if clave.startswith("ccby") and not any(
        x in clave
        for x in ("nc", "nd", "sa")
    ):
        return "atribucion"

    if clave == "pexelslicense":
        return "pexels"

    return None


# =====================================================
# INTERPRETAR FORMATOS DE CRÉDITOS
# =====================================================

def leer_creditos(texto, errores):

    resultados = []
    registro = {}

    campos = {
        "archivo": "titulo",
        "file": "titulo",
        "autor": "autor",
        "licencia": "licencia",
        "licencia url": "licencia_url",
        "fuente": "fuente"
    }

    titulos_seccion = {
        "recursos fase 17",
        "recursos audiovisuales:",
        "clips utilizados:",
        "imagenes utilizadas:",
        "imágenes utilizadas:",
        "creditos de imagenes:",
        "créditos de imágenes:",
        "clips de video:",
        "clips de vídeo:"
    }

    # Guardar un crédito estructurado.

    def cerrar():

        nonlocal registro

        if registro:

            registro.setdefault(
                "proveedor",
                "commons"
            )

            resultados.append(
                registro
            )

            registro = {}

    # ==========================================
    # RECORRER TODAS LAS LÍNEAS
    # ==========================================

    for numero, linea_raw in enumerate(
        texto.splitlines(),
        start=1
    ):

        linea = linea_raw.strip()

        if not linea:
            cerrar()
            continue

        # ======================================
        # TEXTO SIN IMÁGENES EXTERNAS
        # ======================================

        if (
            linea.casefold() in titulos_seccion
            or linea.casefold().startswith(
                (
                    "sin imágenes externas",
                    "sin imagenes externas",
                    "sin recursos externos",
                    "sin fotografías externas"
                )
            )
        ):

            cerrar()
            continue

        # ======================================
        # FORMATO ANTIGUO
        # ======================================

        # Acepta:
        # Archivo: imagen.jpg
        # Autor: ...
        # Licencia: ...
        # Licencia URL:
        # Fuente: ...
        #
        # También reconoce valores vacíos.

        match = re.match(
            (
                r"^(Archivo|File|Autor|"
                r"Licencia URL|Licencia|Fuente)"
                r"\s*:\s*(.*)$"
            ),
            linea,
            flags=re.IGNORECASE
        )

        if match:

            clave = match.group(
                1
            ).casefold()

            valor = match.group(
                2
            ).strip()

            # Una nueva imagen inicia otro registro.

            if (
                clave in ("archivo", "file")
                and registro
            ):
                cerrar()

            registro[
                campos[clave]
            ] = valor

            continue

        # ======================================
        # FORMATO WIKIMEDIA EN UNA LÍNEA
        # ======================================

        if linea.startswith(("Wikimedia Commons: ","iNaturalist: ")):

            cerrar()

            proveedor_linea="inaturalist" if linea.startswith("iNaturalist: ") else "commons"
            prefijo="iNaturalist: " if proveedor_linea=="inaturalist" else "Wikimedia Commons: "
            partes = linea[len(prefijo):].rsplit(
                " — ",
                4
            )

            if len(partes) != 5:

                errores.append(
                    "Crédito Wikimedia mal formado "
                    f"(línea {numero})"
                )

                continue

            (
                titulo,
                autor,
                licencia,
                licencia_url,
                fuente
            ) = map(
                str.strip,
                partes
            )

            resultados.append({
                "proveedor": proveedor_linea,
                "titulo": titulo,
                "autor": autor,
                "licencia": licencia,
                "licencia_url": licencia_url,
                "fuente": fuente
            })

            continue

        # ======================================
        # FORMATO ANTERIOR DE CLIPS WIKIMEDIA
        # ======================================

        if linea.startswith(
            "Wikimedia Commons — "
        ):

            cerrar()

            resto = linea[
                len("Wikimedia Commons — "):
            ]

            coincidencia = re.search(
                (
                    r":\s*"
                    r"(https://commons\.wikimedia\.org/\S+)"
                ),
                resto
            )

            if not coincidencia:

                errores.append(
                    "Crédito Wikimedia sin fuente "
                    f"(línea {numero})"
                )

                continue

            partes = resto[
                :coincidencia.start()
            ].rsplit(
                ";",
                2
            )

            if len(partes) != 3:

                errores.append(
                    "Crédito Wikimedia incompleto "
                    f"(línea {numero})"
                )

                continue

            (
                titulo,
                autor,
                lic_con_url
            ) = (
                valor.strip()
                for valor in partes
            )

            loc = re.fullmatch(
                r"(.*?)\s*\((https://[^)]+)\)\s*",
                lic_con_url
            )

            if loc:

                licencia = (
                    loc.group(1).strip()
                )

                licencia_url = (
                    loc.group(2)
                )

            else:

                licencia = lic_con_url
                licencia_url = ""

            resultados.append({
                "proveedor": "commons",
                "titulo": titulo,
                "autor": autor,
                "licencia": licencia,
                "licencia_url": licencia_url,
                "fuente": coincidencia.group(1)
            })

            continue

        # ======================================
        # FORMATO PEXELS
        # ======================================

        if linea.startswith(
            "Pexels — "
        ):

            cerrar()

            match = re.fullmatch(
                (
                    r"Pexels — (.+?):\s*"
                    r"(https://\S+)"
                ),
                linea
            )

            if match is None:

                errores.append(
                    "Crédito Pexels incompleto "
                    f"(línea {numero})"
                )

                continue

            resultados.append({
                "proveedor": "pexels",
                "titulo": "Clip Pexels",
                "autor": match.group(1).strip(),
                "licencia": "Pexels License",
                "licencia_url": (
                    "https://www.pexels.com/license/"
                ),
                "fuente": match.group(2)
            })

            continue

        # ======================================
        # FORMATO DESCONOCIDO
        # ======================================

        cerrar()

        errores.append(
            "Formato de créditos desconocido "
            f"(línea {numero}): "
            + linea[:110]
        )

    cerrar()

    return resultados


def requisitos_visuales_dn43(formato, externos, animaciones, esquemas):
    """Bloquea contenido sin imágenes relevantes en ambos formatos."""
    if int(externos) > 0:
        return []
    if formato != "cientifico":
        return [
            "DN-43: no publicar montaje clásico sin material científico externo"
        ]
    if int(animaciones) + int(esquemas) == 0:
        return [
            "DN-43: no hay recursos externos ni esquemas locales "
            "temáticos comprobados; no publicar"
        ]
    return []


# =====================================================
# VERIFICAR CADA CRÉDITO
# =====================================================

def validar_credito(item, errores):

    nombre = str(
        item.get("titulo")
        or "recurso sin título"
    )[:100]

    proveedor = str(
        item.get("proveedor")
        or "commons"
    )

    fuente = str(
        item.get("fuente")
        or ""
    ).strip()

    licencia = str(
        item.get("licencia")
        or ""
    ).strip()

    autor = str(
        item.get("autor")
        or ""
    ).strip()

    licencia_url = str(
        item.get("licencia_url")
        or ""
    ).strip()

    # ======================================
    # ORIGEN Y LICENCIA
    # ======================================

    if not fuente or not licencia:

        errores.append(
            "Fuente o licencia ausente: "
            + nombre
        )

        return False

    if (
        proveedor not in ("commons", "pexels", "inaturalist")
        or not url_valida(
            fuente,
            proveedor
        )
    ):

        errores.append(
            "URL de origen inválida: "
            + nombre
        )

        return False

    # ======================================
    # RECONOCER LICENCIA
    # ======================================

    if proveedor=="inaturalist" and (licencia!="CC0 1.0" or licencia_url!="https://creativecommons.org/publicdomain/zero/1.0/" or not autor):
        errores.append("iNaturalist: solo se admite CC0 con atribución y fuente exacta")
        return False
    tipo = licencia_tipo(
        licencia
    )

    if tipo is None:

        errores.append(
            "Licencia desconocida o no permitida: "
            + licencia[:70]
            + " ("
            + nombre
            + ")"
        )

        return False

    # ======================================
    # CC BY REQUIERE ATRIBUCIÓN
    # ======================================

    if (
        tipo == "atribucion"
        and (
            not autor
            or not licencia_url.startswith(
                "https://"
            )
        )
    ):

        errores.append(
            "CC BY sin autor o enlace de licencia: "
            + nombre
        )

        return False

    # ======================================
    # PEXELS
    # ======================================

    if (
        proveedor == "pexels"
        and tipo != "pexels"
    ):

        errores.append(
            "Licencia Pexels inconsistente: "
            + nombre
        )

        return False

    return True


# =====================================================
# REVISAR TODAS LAS ATRIBUCIONES
# =====================================================

def revisar_atribuciones(
    descripcion,
    errores,
    avisos
):

    ruta = VIDEOS / "creditos.txt"

    bruto = (
        ruta.read_text(
            encoding="utf-8"
        ).strip()
        if ruta.is_file()
        else ""
    )

    creditos = (
        leer_creditos(
            bruto,
            errores
        )
        if bruto
        else []
    )

    por_fuente = {}

    # ======================================
    # VALIDAR CRÉDITOS ENCONTRADOS
    # ======================================

    for item in creditos:

        if validar_credito(
            item,
            errores
        ):

            por_fuente.setdefault(
                item["fuente"],
                item
            )

    # ======================================
    # COMPROBAR IMÁGENES DEL MONTADOR
    # ======================================

    formato = leer_json_opcional(
        VIDEOS / "formato_nebular.json",
        errores
    )

    esperado = (
        formato or {}
    ).get(
        "imagenes_externas"
    )

    if esperado is not None:

        try:

            if int(esperado) > len(
                por_fuente
            ):

                errores.append(
                    "Faltan créditos para fotografías "
                    "usadas por el montador"
                )

        except (
            ValueError,
            TypeError
        ):

            errores.append(
                "Cantidad de fotografías "
                "externas inválida"
            )

    # ======================================
    # CONTRASTAR INFORME VISUAL
    # ======================================

    reporte = leer_json_opcional(
        VIDEOS / "informe_clips_nebular.json",
        errores
    )

    if reporte is not None:

        if (
            reporte.get("canal") != "dato_nebular"
            or reporte.get("formato") != "short"
        ):

            errores.append(
                "El informe visual no corresponde "
                "a Dato Nebular / short"
            )

        for categoria in (
            "clips",
            "fotografias"
        ):

            lista = reporte.get(
                categoria,
                []
            )

            if not isinstance(
                lista,
                list
            ):

                errores.append(
                    f"Lista de {categoria} inválida "
                    "en el informe visual"
                )

                continue

            for recurso in lista:

                if not isinstance(
                    recurso,
                    dict
                ):

                    errores.append(
                        f"Recurso {categoria} mal formado"
                    )

                    continue

                origen = recurso.get(
                    "origen"
                )

                if origen == "generado_localmente":
                    continue

                fuente = str(
                    recurso.get("fuente")
                    or ""
                ).strip()

                if (
                    not fuente
                    or fuente not in por_fuente
                ):

                    errores.append(
                        "Recurso externo de "
                        + categoria
                        + " sin crédito: "
                        + fuente[:100]
                    )

    # ======================================
    # MANTENER BLOQUEOS REALES
    # ======================================

    if errores:
        return descripcion

    # ======================================
    # EVITAR CRÉDITOS REPETIDOS
    # ======================================

    pendientes = [
        item
        for fuente, item in por_fuente.items()
        if fuente not in descripcion
    ]

    if not pendientes:

        if not por_fuente:

            avisos.append(
                "Sin fotografías o clips externos "
                "nuevos con atribución pendiente"
            )

        return descripcion

    # ======================================
    # PREPARAR CRÉDITOS
    # ======================================

    lineas = []

    for item in pendientes:

        linea = (
            f"{item.get('titulo', 'Recurso')} "
            f"| Autor: "
            f"{item.get('autor') or 'no indicado'} "
            f"| Licencia: {item['licencia']}"
        )

        if item.get("licencia_url"):

            linea += (
                " | "
                + item["licencia_url"]
            )

        linea += (
            " | Fuente: "
            + item["fuente"]
        )

        lineas.append(
            linea
        )

    nueva = (
        descripcion.rstrip()
        + "\n\nCréditos de imágenes y clips:\n"
        + "\n".join(lineas)
    )

    # ======================================
    # LÍMITE DE YOUTUBE
    # ======================================

    if len(nueva) > 5000:

        errores.append(
            "No caben todos los créditos "
            "en la descripción de YouTube"
        )

        return descripcion

    # ======================================
    # GUARDAR DESCRIPCIÓN
    # ======================================

    (
        GUIONES / "descripcion.txt"
    ).write_text(
        nueva + "\n",
        encoding="utf-8"
    )

    avisos.append(
        f"Añadidos créditos de "
        f"{len(pendientes)} recursos"
    )

    return nueva


# =====================================================
# ANALIZAR MP4
# =====================================================

def analizar_mp4(ruta):

    if (
        not ruta.is_file()
        or ruta.stat().st_size < 40_000
    ):

        raise ValueError(
            "No existe el MP4 o está "
            "prácticamente vacío"
        )

    proceso = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            (
                "format=duration:"
                "stream=codec_type,codec_name,"
                "width,height"
            ),
            "-of",
            "json",
            str(ruta)
        ],
        capture_output=True,
        text=True,
        timeout=40,
        check=False
    )

    if proceso.returncode:

        raise ValueError(
            "ffprobe no puede leer el MP4: "
            + proceso.stderr[-350:]
        )

    datos = json.loads(
        proceso.stdout
    )

    pistas = datos.get(
        "streams",
        []
    )

    video = next(
        (
            p for p in pistas
            if p.get("codec_type") == "video"
        ),
        None
    )

    audio = next(
        (
            p for p in pistas
            if p.get("codec_type") == "audio"
        ),
        None
    )

    if not video or not audio:

        raise ValueError(
            "El MP4 debe contener vídeo y audio"
        )

    return {
        "duracion": float(
            datos["format"]["duration"]
        ),
        "ancho": int(
            video.get("width", 0)
        ),
        "alto": int(
            video.get("height", 0)
        ),
        "codec_video": video.get(
            "codec_name"
        ),
        "codec_audio": audio.get(
            "codec_name"
        )
    }


# =====================================================
# CONTROL PRINCIPAL
# =====================================================

def principal():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=["dato_nebular"],
        required=True
    )

    args = parser.parse_args()

    errores = []
    avisos = []

    datos = {
        "canal": args.canal,
        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "estado": "pendiente",
        "errores": errores,
        "avisos": avisos
    }

    try:

        # ==================================
        # GUION Y METADATOS
        # ==================================

        guion = leer_texto(
            GUIONES / "guion.txt"
        )

        tema = leer_texto(
            GUIONES / "tema_actual.txt"
        )

        titulo = leer_texto(
            GUIONES / "titulo.txt"
        )

        descripcion = leer_texto(
            GUIONES / "descripcion.txt"
        )

        # ==================================
        # COMPROBAR ATRIBUCIONES
        # ==================================

        descripcion = revisar_atribuciones(
            descripcion,
            errores,
            avisos
        )

        palabras = len(
            guion.split()
        )

        datos.update({
            "tema": tema,
            "titulo": titulo,
            "palabras_guion": palabras
        })

        if not 55 <= palabras <= 110:

            errores.append(
                "El guion debe tener "
                "entre 55 y 110 palabras"
            )

        if not 12 <= len(titulo) <= 100:

            errores.append(
                "El título debe tener "
                "entre 12 y 100 caracteres"
            )

        if not 30 <= len(descripcion) <= 5000:

            errores.append(
                "La descripción debe tener "
                "entre 30 y 5000 caracteres"
            )

        # ==================================
        # DETECTAR INICIOS GENÉRICOS
        # ==================================

        if re.search(
            (
                r"(?i)\b"
                r"(sab[ií]as que|"
                r"hoy vamos a|"
                r"en este v[ií]deo)\b"
            ),
            guion[:140]
        ):

            avisos.append(
                "Inicio genérico: conviene revisarlo"
            )

        # ==================================
        # DETECTAR RESTOS DE IA
        # ==================================

        if re.search(
            (
                r"(?i)<think>|"
                r"<\|im_start\|>|"
                r"loading model|"
                r"truncated"
            ),
            guion
        ):

            errores.append(
                "Hay restos de instrucciones "
                "internas en el guion"
            )

        # ==================================
        # TÍTULO
        # ==================================

        if any(
            expresion in titulo.lower()
            for expresion in (
                "100%",
                "garantizado",
                "infalible"
            )
        ):

            avisos.append(
                "Revisar promesa potencialmente "
                "exagerada en el título"
            )

        # ==================================
        # HASHTAGS
        # ==================================

        if "#shorts" not in descripcion.casefold():

            avisos.append(
                "La descripción no contiene "
                "#Shorts (no es obligatorio)"
            )

        # ==================================
        # DN-42: FALLO VISUAL SILENCIOSO
        # ==================================
        if args.canal == "dato_nebular":
            informe_montaje = VIDEOS / "formato_nebular.json"
            informe_recursos = VIDEOS / "informe_clips_nebular.json"
            if informe_montaje.is_file() and informe_recursos.is_file():
                v = json.loads(informe_montaje.read_text(encoding="utf-8"))
                c = json.loads(informe_recursos.read_text(encoding="utf-8"))
                escenas = v.get("escenas", [])
                externos = (
                    int(v.get("imagenes_externas") or 0)
                    + int(c.get("fotos_incorporadas") or 0)
                    + int(c.get("clips_incorporados") or 0)
                )
                locales = int(c.get("animaciones_incorporadas") or 0)
                concretos = sum(
                    x.get("clave") not in ("general", "", None)
                    for x in escenas if isinstance(x, dict)
                )
                esquemas_especificos = sum(
                    bool(x.get("ilustracion_local_especifica"))
                    for x in escenas if isinstance(x, dict)
                )
                datos["revision_visual_dn42"] = {
                    "escenas_especificas": concretos,
                    "externos": externos,
                    "animaciones": locales,
                    "esquemas_especificos": esquemas_especificos,
                    "avisos_red": len([
                        x for x in c.get("avisos", [])
                        if "429" in x or "Wikimedia" in x
                    ]),
                }
                if externos == 0:
                    avisos.append(
                        "DN-43: no se utilizaron fotos o clips científicos "
                        "externos; revisar las ilustraciones locales"
                    )
                errores.extend(requisitos_visuales_dn43(
                    v.get("formato"), externos, locales, esquemas_especificos
                ))
                if datos["revision_visual_dn42"]["avisos_red"]:
                    avisos.append(
                        "DN-42: Wikimedia limitó las descargas; "
                        "se usó respaldo local"
                    )

        # ==================================
        # AUDIO
        # ==================================

        archivo_audio = (
            BASE / "audio" / "narracion.wav"
        )

        if not archivo_audio.is_file():

            errores.append(
                "Falta audio/narracion.wav"
            )

        else:

            with wave.open(
                str(archivo_audio),
                "rb"
            ) as wav:

                duracion_audio = (
                    wav.getnframes()
                    / wav.getframerate()
                )

            datos["duracion_audio"] = round(
                duracion_audio,
                2
            )

            if not 8 <= duracion_audio <= 180:

                errores.append(
                    "Narración fuera del rango "
                    "8–180 segundos"
                )

        # ==================================
        # VÍDEO FINAL
        # ==================================

        try:

            video = analizar_mp4(
                VIDEOS / "short.mp4"
            )

            datos["video"] = video

            # FORMATO VERTICAL

            if (
                video["ancho"] >= video["alto"]
                or video["ancho"] < 540
                or video["alto"] < 960
            ):

                errores.append(
                    "Resolución o proporción "
                    "vertical incorrecta"
                )

            # DURACIÓN

            if not 8 <= video["duracion"] <= 180:

                errores.append(
                    "MP4 fuera del rango "
                    "8–180 segundos"
                )

            # CÓDECS

            if (
                video["codec_video"] != "h264"
                or video["codec_audio"] != "aac"
            ):

                avisos.append(
                    "Códecs distintos de H.264/AAC"
                )

            # AUDIO Y VÍDEO SINCRONIZADOS

            if (
                "duracion_audio" in datos
                and abs(
                    video["duracion"]
                    - datos["duracion_audio"]
                ) > 1.8
            ):

                errores.append(
                    "Duración de audio y vídeo "
                    "no coincide"
                )

            # RESOLUCIÓN RECOMENDADA

            if video["ancho"] < 720:

                avisos.append(
                    "Valorar 720x1280 si el "
                    "rendimiento lo permite"
                )

        except (
            ValueError,
            KeyError,
            TypeError,
            json.JSONDecodeError,
            subprocess.TimeoutExpired,
            OSError
        ) as error:

            errores.append(
                "Problema al inspeccionar "
                "el MP4: "
                + str(error)
            )

    except (
        OSError,
        ValueError,
        wave.Error,
        ZeroDivisionError,
        json.JSONDecodeError
    ) as error:

        errores.append(
            str(error)
        )

    # ======================================
    # RESULTADO FINAL
    # ======================================

    datos["estado"] = (
        "bloqueado"
        if errores
        else "apto_tecnicamente"
    )

    GUIONES.mkdir(
        parents=True,
        exist_ok=True
    )

    RESULTADO.write_text(
        json.dumps(
            datos,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print(
        json.dumps(
            datos,
            ensure_ascii=False,
            indent=2
        )
    )

    # ======================================
    # BLOQUEAR ERRORES REALES
    # ======================================

    if errores:

        raise SystemExit(
            "Short bloqueado "
            "por errores técnicos"
        )

    print(
        "Control técnico superado. "
        "Revisar rigor científico antes de programar."
    )


if __name__ == "__main__":
    principal()
