"""Fase 18: inspección técnica y hoja de contacto visual de Dato Nebular.

Uso:
    python auditar_visuales_nebular.py --tipo short
    python auditar_visuales_nebular.py --tipo largo

Bloquea SOLO fallos técnicos y atribuciones ausentes. La similitud visual,
los planos oscuros y la relevancia temática se reportan como advertencias.
No edita el vídeo, el audio, la descripción ni publica contenido.
"""

import argparse
import io
import json
import os
import re
import subprocess
import sys
import unicodedata

from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageStat


BASE = Path(__file__).resolve().parent


# ==========================================
# FUENTES
# ==========================================

def fuente(tamano):
    for archivo in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ):
        if Path(archivo).is_file():
            return ImageFont.truetype(archivo, tamano)

    return ImageFont.load_default()


# ==========================================
# ARCHIVOS JSON
# ==========================================

def leer_json(ruta):
    if not ruta.is_file():
        return None

    try:
        return json.loads(
            ruta.read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return None


# ==========================================
# EJECUTAR COMANDOS
# ==========================================

def ejecutar(comando, timeout=45):
    proceso = subprocess.run(
        comando,
        capture_output=True,
        timeout=timeout,
        check=False,
    )

    if proceso.returncode:
        raise RuntimeError(
            proceso.stderr.decode(
                "utf-8",
                "replace"
            )[-600:]
        )

    return proceso.stdout


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):
    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold(),
    )

    texto = "".join(
        c
        for c in texto
        if unicodedata.category(c) != "Mn"
    )

    return re.sub(
        r"[^a-z0-9 ]",
        " ",
        texto,
    )


# ==========================================
# VERIFICAR MP4
# ==========================================

def comprobar_mp4(
    video,
    tipo,
    errores,
    avisos,
):
    if (
        not video.is_file()
        or video.stat().st_size < 40_000
    ):
        errores.append(
            "El archivo MP4 falta o está prácticamente vacío."
        )
        return None

    try:
        datos = json.loads(
            ejecutar([
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                (
                    "format=duration:"
                    "stream=codec_type,codec_name,width,height"
                ),
                "-of",
                "json",
                str(video),
            ])
        )

        duracion = float(
            datos.get(
                "format",
                {},
            ).get(
                "duration",
                0,
            )
        )

        pistas = datos.get(
            "streams",
            [],
        )

        imagen = next(
            (
                p
                for p in pistas
                if p.get("codec_type") == "video"
            ),
            None,
        )

        sonido = next(
            (
                p
                for p in pistas
                if p.get("codec_type") == "audio"
            ),
            None,
        )

        if imagen is None or sonido is None:
            errores.append(
                "El MP4 no contiene simultáneamente vídeo y audio."
            )
            return None

        ancho = int(
            imagen.get("width", 0)
        )

        alto = int(
            imagen.get("height", 0)
        )

        esperado = (
            (540, 960)
            if tipo == "short"
            else (1280, 720)
        )

        if (ancho, alto) != esperado:
            errores.append(
                f"Resolución {(ancho, alto)}; "
                f"se esperaba {esperado}."
            )

        limites = (
            (8, 180)
            if tipo == "short"
            else (600, 901)
        )

        if not (
            limites[0] <= duracion <= limites[1]
        ):
            errores.append(
                f"Duración {duracion:.1f}s "
                f"fuera de rango {limites}."
            )

        if imagen.get("codec_name") != "h264":
            avisos.append(
                "Códec de vídeo no es H.264; "
                "comprobar compatibilidad."
            )

        if sonido.get("codec_name") != "aac":
            avisos.append(
                "Códec de audio no es AAC; "
                "comprobar compatibilidad."
            )

        return {
            "duracion_s": round(duracion, 3),
            "ancho": ancho,
            "alto": alto,
            "codec_video": imagen.get("codec_name"),
            "codec_audio": sonido.get("codec_name"),
            "tamano_mb": round(
                video.stat().st_size / 1_000_000,
                2,
            ),
        }

    except (
        ValueError,
        RuntimeError,
        subprocess.TimeoutExpired,
    ) as error:
        errores.append(
            "No se puede leer el MP4 con ffprobe: "
            + str(error)[:250]
        )
        return None


# ==========================================
# COMPROBAR RECURSOS
# ==========================================

def inspeccionar_recursos(
    reporte,
    descripcion,
    creditos,
    duracion,
    tipo,
    errores,
    avisos,
):
    recursos = []

    if not isinstance(reporte, dict):
        avisos.append(
            "Falta el informe de la Fase 17: "
            "no se pudieron comprobar fuentes."
        )
        return recursos

    if reporte.get("canal") != "dato_nebular":
        errores.append(
            "El informe de recursos pertenece a otro canal."
        )
        return recursos

    if reporte.get("formato") != tipo:
        errores.append(
            "El informe de clips no corresponde "
            "al formato actual."
        )

    texto_creditos = (
        descripcion
        + "\n"
        + creditos
    )

    for categoria in (
        "clips",
        "fotografias",
        "animaciones",
    ):
        lista = reporte.get(
            categoria,
            [],
        )

        if not isinstance(lista, list):
            errores.append(
                f"El campo {categoria} no contiene una lista."
            )
            continue

        for numero, elemento in enumerate(
            lista,
            1,
        ):
            if not isinstance(elemento, dict):
                errores.append(
                    f"Recurso ilegible en "
                    f"{categoria} #{numero}."
                )
                continue

            try:
                inicio = float(
                    elemento.get("inicio", -1)
                )

                longitud = float(
                    elemento.get("duracion", -1)
                )

                if not (
                    0 <= inicio
                    and longitud > 0
                    and inicio + longitud <= duracion + 0.2
                ):
                    errores.append(
                        f"{categoria} #{numero}: "
                        "tiempo fuera del vídeo."
                    )
                    continue

                if (
                    tipo == "largo"
                    and inicio + longitud > duracion - 8
                ):
                    errores.append(
                        f"{categoria} #{numero}: "
                        "invade la pantalla final."
                    )

            except (
                TypeError,
                ValueError,
            ):
                errores.append(
                    f"{categoria} #{numero}: "
                    "tiempo inválido."
                )
                continue

            recursos.append({
                "categoria": categoria,
                "inicio": inicio,
                "duracion": longitud,
                "etiqueta": elemento.get(
                    "titulo",
                    "",
                ),
            })

            if categoria == "animaciones":
                continue

            origen = elemento.get(
                "origen",
                "",
            )

            if origen not in (
                "commons",
                "commons_foto",
                "inaturalist_foto",
                "pexels",
            ):
                errores.append(
                    f"{categoria} #{numero}: "
                    f"origen no reconocido ({origen})."
                )

            fuente = elemento.get(
                "fuente",
                "",
            )

            licencia = elemento.get(
                "licencia",
                "",
            )

            if not (
                isinstance(fuente, str)
                and fuente.startswith("https://")
                and licencia
            ):
                errores.append(
                    f"{categoria} #{numero}: "
                    "faltan fuente o licencia."
                )

            if (
                elemento.get("requiere_atribucion")
                and fuente not in texto_creditos
            ):
                errores.append(
                    f"{categoria} #{numero}: "
                    "atribución obligatoria ausente."
                )

            consulta = normalizar(
                elemento.get(
                    "consulta",
                    "",
                )
            )

            titulo = normalizar(
                elemento.get(
                    "titulo",
                    "",
                )
            )

            claves = [
                p
                for p in consulta.split()
                if len(p) >= 5
            ]

            if (
                origen != "pexels"
                and claves
                and not any(
                    clave in titulo
                    for clave in claves
                )
            ):
                avisos.append(
                    f"{categoria} #{numero}: "
                    "verificar manualmente relevancia de la imagen."
                )

    if not recursos:
        avisos.append(
            "No se insertaron recursos adicionales; "
            "se conserva el montaje base."
        )

    return recursos


# ==========================================
# ELEGIR FOTOGRAMAS
# ==========================================

def puntos_muestreo(
    duracion,
    tipo,
    recursos,
):
    limite = (
        10
        if tipo == "short"
        else 18
    )

    momentos = [
        duracion * (i + 0.5) / limite
        for i in range(limite)
    ]

    for recurso in sorted(
        recursos,
        key=lambda r: r["inicio"],
    ):
        momentos.append(
            recurso["inicio"]
            + recurso["duracion"] / 2
        )

    momentos = sorted(
        set(
            round(
                min(
                    duracion - 0.15,
                    max(0.15, t),
                ),
                2,
            )
            for t in momentos
        )
    )

    if len(momentos) > limite:
        paso = (
            (len(momentos) - 1)
            / (limite - 1)
        )

        momentos = [
            momentos[
                round(i * paso)
            ]
            for i in range(limite)
        ]

    return momentos


# ==========================================
# EXTRAER FOTOGRAMA
# ==========================================

def extraer_fotograma(
    video,
    segundo,
):
    salida = ejecutar([
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{segundo:.3f}",
        "-i",
        str(video),
        "-frames:v",
        "1",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "pipe:1",
    ], timeout=35)

    with Image.open(
        io.BytesIO(salida)
    ) as imagen:
        return imagen.convert("RGB")


# ==========================================
# HUELLA VISUAL
# ==========================================

def huella(imagen):
    mini = (
        imagen.convert("L")
        .resize(
            (9, 8),
            Image.Resampling.BILINEAR,
        )
    )

    pix = list(
        mini.tobytes()
    )

    return tuple(
        pix[y * 9 + x]
        > pix[y * 9 + x + 1]
        for y in range(8)
        for x in range(8)
    )


# ==========================================
# GENERAR HOJA DE CONTACTO
# ==========================================

def crear_contacto(
    video,
    duracion,
    tipo,
    recursos,
    destino,
    avisos,
):
    momentos = puntos_muestreo(
        duracion,
        tipo,
        recursos,
    )

    cuadros = []
    huellas = []
    oscuros = 0

    for segundo in momentos:
        try:
            foto = extraer_fotograma(
                video,
                segundo,
            )

            valor = ImageStat.Stat(
                foto.convert("L").resize(
                    (80, 80)
                )
            ).mean[0]

            if valor < 9:
                oscuros += 1

            huellas.append(
                huella(foto)
            )

            cuadros.append(
                (segundo, foto)
            )

        except (
            RuntimeError,
            ValueError,
            OSError,
            subprocess.TimeoutExpired,
        ) as error:
            avisos.append(
                "No se pudo extraer fotograma "
                f"en {segundo:.1f}s: "
                f"{str(error)[:85]}"
            )

    if not cuadros:
        avisos.append(
            "Sin fotogramas para la revisión visual."
        )

        return {
            "fotogramas": 0,
            "escenas_parecidas": 0,
            "oscuros": 0,
        }

    parecidos = 0

    for anterior, actual in zip(
        huellas,
        huellas[1:],
    ):
        diferencia = sum(
            a != b
            for a, b in zip(
                anterior,
                actual,
            )
        )

        if diferencia <= 2:
            parecidos += 1

    if parecidos >= max(
        3,
        len(huellas) // 3,
    ):
        avisos.append(
            "Muchos fotogramas parecidos: "
            "revisar escenas repetidas "
            "(heurística, puede dar falsos positivos)."
        )

    if oscuros >= max(
        3,
        len(cuadros) // 2,
    ):
        avisos.append(
            "Numerosos fotogramas oscuros: "
            "confirmar que sea intencionado."
        )

    columnas = 4

    celda = (
        (230, 340)
        if tipo == "short"
        else (350, 220)
    )

    filas = (
        len(cuadros) + columnas - 1
    ) // columnas

    ancho = (
        columnas * celda[0]
        + 30
    )

    alto = (
        filas * celda[1]
        + 70
    )

    hoja = Image.new(
        "RGB",
        (ancho, alto),
        (13, 25, 42),
    )

    dibujo = ImageDraw.Draw(
        hoja
    )

    dibujo.text(
        (18, 15),
        "DATO NEBULAR · REVISIÓN VISUAL FASE 18",
        fill="white",
        font=fuente(20),
    )

    for i, (
        segundo,
        foto,
    ) in enumerate(cuadros):

        columna = i % columnas
        fila = i // columnas

        x = (
            15
            + columna * celda[0]
        )

        y = (
            55
            + fila * celda[1]
        )

        mini = ImageOps.contain(
            foto,
            (
                celda[0] - 18,
                celda[1] - 42,
            ),
        )

        hoja.paste(
            mini,
            (
                x + (
                    celda[0] - 18 - mini.width
                ) // 2,
                y,
            ),
        )

        dibujo.text(
            (
                x + 5,
                y + celda[1] - 34,
            ),
            f"{segundo:.1f} segundos",
            font=fuente(16),
            fill=(180, 231, 242),
        )

    hoja.save(
        destino,
        "JPEG",
        quality=87,
    )

    return {
        "fotogramas": len(cuadros),
        "escenas_parecidas": parecidos,
        "oscuros": oscuros,
        "lamina": destino.name,
    }


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--tipo",
        choices=(
            "short",
            "largo",
        ),
        required=True,
    )

    args = parser.parse_args()

    if os.environ.get(
        "CANAL",
        "dato_nebular",
    ) != "dato_nebular":
        raise RuntimeError(
            "Auditoría exclusiva de Dato Nebular."
        )

    carpeta = (
        BASE / "videos"
        if args.tipo == "short"
        else BASE / "videos_largos" / "trabajo"
    )

    video = carpeta / (
        "short.mp4"
        if args.tipo == "short"
        else "documental.mp4"
    )

    descripcion = (
        BASE / "guiones" / "descripcion.txt"
        if args.tipo == "short"
        else carpeta / "descripcion.txt"
    )

    creditos = carpeta / (
        "creditos.txt"
        if args.tipo == "short"
        else "creditos_imagenes.txt"
    )

    informe_clips = (
        carpeta / "informe_clips_nebular.json"
    )

    errores = []
    avisos = []

    if (
        not descripcion.is_file()
        or not descripcion.read_text(
            encoding="utf-8"
        ).strip()
    ):
        errores.append(
            "Falta la descripción del vídeo."
        )

    texto_desc = (
        descripcion.read_text(
            encoding="utf-8"
        )
        if descripcion.is_file()
        else ""
    )

    texto_creditos = (
        creditos.read_text(
            encoding="utf-8"
        )
        if creditos.is_file()
        else ""
    )

    mp4 = comprobar_mp4(
        video,
        args.tipo,
        errores,
        avisos,
    )

    reporte = leer_json(
        informe_clips
    )

    recursos = []

    cuadros = {
        "fotogramas": 0,
    }

    if mp4:
        recursos = inspeccionar_recursos(
            reporte,
            texto_desc,
            texto_creditos,
            mp4["duracion_s"],
            args.tipo,
            errores,
            avisos,
        )

        cuadros = crear_contacto(
            video,
            mp4["duracion_s"],
            args.tipo,
            recursos,
            carpeta / "contacto_visual_fase18.jpg",
            avisos,
        )

    resumen = {
        "canal": "dato_nebular",
        "fase": 18,
        "tipo": args.tipo,
        "fecha_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "estado": (
            "BLOQUEADO"
            if errores
            else (
                "REVISADO_CON_AVISOS"
                if avisos
                else "CORRECTO"
            )
        ),
        "bloqueos": errores,
        "avisos": avisos,
        "mp4": mp4,
        "recursos_analizados": len(recursos),
        "muestreo": cuadros,
        "nota": (
            "Comparación visual y metadatos "
            "no certifican relevancia "
            "ni rigor científico."
        ),
    }

    carpeta.mkdir(
        parents=True,
        exist_ok=True,
    )

    (
        carpeta / "auditoria_visual_fase18.json"
    ).write_text(
        json.dumps(
            resumen,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    texto = [
        "DATO NEBULAR · FASE 18 · "
        + args.tipo.upper(),
        "",
        f"ESTADO: {resumen['estado']}",
        f"BLOQUEOS: {len(errores)}",
        f"AVISOS: {len(avisos)}",
        f"RECURSOS ADICIONALES: {len(recursos)}",
        "",
        "BLOQUEOS:",
    ]

    texto.extend(
        "- " + error
        for error in errores
    )

    texto.extend([
        "",
        "AVISOS:",
    ])

    texto.extend(
        "- " + aviso
        for aviso in avisos
    )

    texto.extend([
        "",
        "Ver contacto_visual_fase18.jpg "
        "para revisión humana.",
        "Esta auditoría NO identifica "
        "científicamente el contenido "
        "de cada imagen.",
    ])

    (
        carpeta / "revision_visual_fase18.txt"
    ).write_text(
        "\n".join(texto) + "\n",
        encoding="utf-8",
    )

    print(
        "\n".join(texto),
        flush=True,
    )

    if errores:
        sys.exit(1)


if __name__ == "__main__":
    main()
