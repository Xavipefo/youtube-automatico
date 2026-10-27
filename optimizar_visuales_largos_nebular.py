"""Fase 10: variedad visual para documentales de Dato Nebular.

Se ejecuta DESPUÉS de generar_imagenes_largas.py y ANTES de generar_video_largo.py.
- Reemplaza solo escenas conceptuales por láminas únicas basadas en el guion.
- Conserva las escenas Wikimedia sin cambios, así como sus créditos.
- Mantiene tiempos de inicio/fin y la pantalla final interactiva.
- No agrega datos científicos inventados ni pretende crear fotografías reales.
- No publica vídeos ni modifica otros canales.
"""

import json
import math
import os
import re
import tempfile
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
TRABAJO = BASE / "videos_largos" / "trabajo"
PLAN = TRABAJO / "plan_visual.json"
TIMELINE = TRABAJO / "audio" / "timeline.json"
IMAGENES = TRABAJO / "imagenes"
REPORTE = TRABAJO / "informe_visuales_fase10.json"
REVISION = TRABAJO / "revision_visual_fase10.txt"

ANCHO, ALTO = 1280, 720

PALETAS = (
    ((8, 22, 43), (10, 58, 91), (101, 218, 252)),
    ((10, 30, 36), (13, 80, 83), (134, 240, 207)),
    ((27, 19, 47), (77, 38, 99), (221, 177, 255)),
    ((37, 24, 28), (95, 50, 40), (255, 208, 135)),
)

VACIAS = set("""
la el los las un una unos unas es son en de del con sin que como por para
porque ya mas muy todo toda todos todas este esta esto estos estas cada desde
hasta donde cuando aqui alli hay han hace hacer al lo su sus se si no o y e u
pero sino aunque tambien mientras ahora entonces antes despues entre sobre
podemos podemos ver ejemplo caso hecho importante parte manera forma vez
esto esta estos esas esos cual cuales algo cuando tienen tener tiene misma
este esa ese puede pueden seria esta pues unas otras otros nuestra nuestro
esta estan sera son dos tres cuatro cinco seis siete ocho nueve diez
capitulo ciencia cientifico cientifica cientificos cientificas dato nebular
""".split())


def normalizar(valor):
    valor = unicodedata.normalize("NFD", str(valor).casefold())
    return "".join(
        letra for letra in valor if unicodedata.category(letra) != "Mn"
    )


def leer_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def guardar_json_atomico(ruta, datos):
    contenido = json.dumps(datos, indent=2, ensure_ascii=False) + "\n"
    temporal = ruta.with_name(ruta.name + ".tmp")
    temporal.write_text(contenido, encoding="utf-8")
    os.replace(temporal, ruta)


def fuente(tamano):
    rutas = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    )
    for ruta in rutas:
        if Path(ruta).is_file():
            return ImageFont.truetype(ruta, tamano)
    return ImageFont.load_default()


def anchura(dibujo, texto, tipografia):
    caja = dibujo.textbbox((0, 0), texto, font=tipografia)
    return caja[2] - caja[0]


def envolver(dibujo, texto, tipografia, max_ancho):
    filas = []
    actual = ""
    for palabra in str(texto).split():
        propuesta = (actual + " " + palabra).strip()
        if actual and anchura(dibujo, propuesta, tipografia) > max_ancho:
            filas.append(actual)
            actual = palabra
        else:
            actual = propuesta
    if actual:
        filas.append(actual)
    return filas


def texto_ajustado(dibujo, texto, max_ancho, max_filas, inicio=52, minimo=23):
    texto = " ".join(str(texto).split())
    for tamano in range(inicio, minimo - 1, -2):
        tipografia = fuente(tamano)
        filas = envolver(dibujo, texto, tipografia, max_ancho)
        if len(filas) <= max_filas and all(
            anchura(dibujo, fila, tipografia) <= max_ancho for fila in filas
        ):
            return tipografia, filas
    tipografia = fuente(minimo)
    filas = envolver(dibujo, texto, tipografia, max_ancho)
    if len(filas) > max_filas:
        filas = filas[:max_filas]
        ultima = filas[-1]
        while ultima and anchura(dibujo, ultima + "…", tipografia) > max_ancho:
            ultima = ultima[:-1].rstrip()
        filas[-1] = ultima + "…"
    return tipografia, filas


def palabras_guion(referencia, titulo, indice):
    # Mostrar únicamente términos que ya aparecen en el guion o el título.
    origen = referencia.strip() or titulo.strip()
    tokens = re.findall(r"[\wÁÉÍÓÚÜÑáéíóúüñ-]+", origen)
    elegibles = []
    vistos = set()
    for palabra in tokens:
        clave = normalizar(palabra).strip("-_")
        if not (4 <= len(clave) <= 19) or clave in VACIAS or clave.isdecimal():
            continue
        if clave in vistos:
            continue
        vistos.add(clave)
        elegibles.append(palabra)
    if not elegibles:
        elegibles = ["CIENCIA", "EXPLICACIÓN", "DESCUBRIMIENTO"]
    # Rotar el orden sin inventar una secuencia causal ni afirmaciones.
    rotacion = indice % len(elegibles)
    salida = elegibles[rotacion:] + elegibles[:rotacion]
    return salida[:3]


def motivo_visual(dibujo, categoria, acento, variante):
    """Decoración simbólica; no es un esquema científico a escala."""
    cx, cy = 950, 345
    claro = (230, 244, 250)
    if categoria == "espacio":
        for radio in (82, 132, 184):
            dibujo.ellipse(
                (cx-radio, cy-radio, cx+radio, cy+radio),
                outline=acento, width=4
            )
        dibujo.ellipse(
            (cx-65, cy-65, cx+65, cy+65),
            fill=(9, 18, 34),
            outline=claro, width=4
        )
        dibujo.ellipse((cx+115, cy-150, cx+136, cy-129), fill=claro)
    elif categoria == "vida":
        for paso in range(14):
            y = 154 + paso * 29
            x1 = cx - 85 + round(65 * math.sin(paso * 0.7 + variante))
            x2 = cx + 85 - round(65 * math.sin(paso * 0.7 + variante))
            dibujo.line((x1, y, x2, y), fill=acento, width=5)
            dibujo.ellipse((x1-8, y-8, x1+8, y+8), fill=claro)
            dibujo.ellipse((x2-8, y-8, x2+8, y+8), fill=acento)
    elif categoria == "naturaleza":
        for corrimiento in range(4):
            y = 295 + corrimiento * 55
            puntos = []
            for x in range(748, 1153, 12):
                puntos.append(
                    (x, y + round(18 * math.sin(x / 37 + corrimiento)))
                )
            dibujo.line(
                puntos,
                fill=acento if corrimiento % 2 else claro,
                width=5
            )
        dibujo.ellipse((1000, 170, 1080, 250), outline=acento, width=7)
    else:
        dibujo.rounded_rectangle(
            (805, 183, 1096, 475),
            radius=32, outline=acento, width=6
        )
        for fila in range(3):
            for columna in range(3):
                x = 848 + columna * 92
                y = 230 + fila * 92
                dibujo.ellipse((x-12, y-12, x+12, y+12), fill=claro)
        dibujo.line((860, 230, 1044, 414), fill=acento, width=5)


def categoria_visual(tema, titulo, referencia):
    texto = normalizar(" ".join((tema, titulo, referencia)))
    categorias = (
        ("espacio", (
            "galax", "planeta", "estrella", "orbita", "universo",
            "luna", "espacio", "agujero negro", "astro",
            "fotones", "gravedad", "superconductor"
        )),
        ("vida", (
            "cerebro", "neurona", "memoria", "adn", "genet",
            "celula", "virus", "bacteria", "cuerpo",
            "organismo", "sinaps"
        )),
        ("naturaleza", (
            "oceano", "mar", "tierra", "volcan", "terremoto",
            "animal", "peces", "ecosistema",
            "placas tectonicas", "clima"
        )),
        ("tecnologia", (
            "inteligencia artificial", "algoritmo", "robot",
            "codigo", "ordenador", "maquina",
            "computacion", "datos", "modelo"
        )),
    )
    for categoria, claves in categorias:
        if any(clave in texto for clave in claves):
            return categoria
    return "tecnologia"


def pintar_lamina(tema, escena, seccion, indice, destino):
    """Crea una lámina única sin afirmar nada no contenido en el guion."""
    variante = indice % len(PALETAS)
    inicio, final, acento = PALETAS[variante]
    imagen = Image.new("RGB", (ANCHO, ALTO), inicio)
    dibujo = ImageDraw.Draw(imagen)

    # Degradado y líneas de profundidad.
    for y in range(ALTO):
        q = y / (ALTO - 1)
        color = tuple(
            round(inicio[j] * (1 - q) + final[j] * q)
            for j in range(3)
        )
        dibujo.line((0, y, ANCHO, y), fill=color)

    for x in range(705, 1230, 48):
        dibujo.line((x, 90, x, 600), fill=(27, 71, 91), width=1)

    numero = int(escena["seccion"])
    etiqueta = (
        "APERTURA" if numero == 0
        else "CONCLUSIÓN" if numero == 8
        else f"CAPÍTULO {numero} DE 7"
    )

    dibujo.text(
        (92, 78), "DATO NEBULAR",
        font=fuente(25), fill=acento
    )
    dibujo.text(
        (92, 119), etiqueta,
        font=fuente(20), fill=(224, 241, 248)
    )
    dibujo.line((92, 158, 1185, 158), fill=acento, width=3)

    titulo = str(seccion["titulo"]).strip()
    tipografia, filas = texto_ajustado(
        dibujo, titulo,
        max_ancho=585,
        max_filas=3,
        inicio=50,
        minimo=23
    )

    y = 207
    for fila in filas:
        dibujo.text(
            (92, y), fila,
            font=tipografia,
            fill=(255, 255, 255)
        )
        y += max(38, tipografia.size + 9)

    referencia = str(
        escena.get("referencia_narracion_aproximada", "")
    )
    claves = palabras_guion(referencia, titulo, indice)

    dibujo.text(
        (92, 428), "CONCEPTOS DEL GUION",
        font=fuente(18), fill=acento
    )

    for k, palabra in enumerate(claves):
        x = 92 + (k % 2) * 285
        y = 474 + (k // 2) * 65
        texto = palabra[:20].upper()

        tipografia_clave, _ = texto_ajustado(
            dibujo, texto, 245, 1,
            inicio=25, minimo=16
        )

        dibujo.rounded_rectangle(
            (x-6, y-7, x+261, y+39),
            radius=12,
            fill=(8, 23, 41),
            outline=acento,
            width=2
        )
        dibujo.text(
            (x+7, y+2), texto,
            font=tipografia_clave,
            fill=(236, 247, 253)
        )

    categoria = categoria_visual(tema, titulo, referencia)
    motivo_visual(dibujo, categoria, acento, variante)

    # Barra de progreso basada en la línea temporal del capítulo.
    seccion_inicio = float(seccion["inicio_segundos"])
    seccion_fin = float(seccion["fin_seccion_segundos"])

    progreso = (
        (float(escena["fin"]) - seccion_inicio)
        / max(0.001, seccion_fin - seccion_inicio)
    )
    progreso = max(0, min(1, progreso))

    dibujo.rounded_rectangle(
        (90, 627, 1188, 638),
        radius=5,
        fill=(30, 61, 76)
    )
    dibujo.rounded_rectangle(
        (90, 627, 90 + max(2, round(1098 * progreso)), 638),
        radius=5,
        fill=acento
    )
    dibujo.text(
        (92, 656),
        "ILUSTRACIÓN CONCEPTUAL · NO A ESCALA",
        font=fuente(16),
        fill=(200, 219, 232)
    )
    imagen.save(destino, "JPEG", quality=86, optimize=True)


def revisar_entradas(plan, timeline):
    if plan.get("canal") != "dato_nebular":
        raise ValueError("El plan no corresponde a Dato Nebular")

    if (
        plan.get("formato") != "16:9"
        or plan.get("resolucion") != [ANCHO, ALTO]
    ):
        raise ValueError("Formato visual inesperado")

    secciones = timeline.get("secciones", [])
    escenas = plan.get("escenas", [])

    if len(secciones) != 9 or len(escenas) < 2:
        raise ValueError("Faltan secciones o escenas")

    duracion = float(timeline.get("duracion_total_segundos", 0))
    if not 600 <= duracion <= 900:
        raise ValueError("Duración fuera de 10-15 minutos")

    if abs(float(plan["duracion_total_segundos"]) - duracion) > 0.12:
        raise ValueError("Plan y narración desincronizados")

    raiz = IMAGENES.resolve(strict=True)
    anterior = 0.0

    for i, escena in enumerate(escenas):
        inicio = float(escena["inicio"])
        fin = float(escena["fin"])
        indice = int(escena["seccion"])

        ruta = (TRABAJO / escena["archivo"]).resolve(strict=True)

        if not ruta.is_relative_to(raiz):
            raise ValueError(f"Archivo externo en escena {i}")

        if not 0 <= indice <= 8 or fin <= inicio:
            raise ValueError(f"Escena {i}: sección o tiempos incorrectos")

        if abs(inicio - anterior) > 0.15:
            raise ValueError(f"Escena {i}: falta continuidad")

        with Image.open(ruta) as imagen:
            if imagen.size != (ANCHO, ALTO):
                raise ValueError(f"Escena {i}: imagen no es 1280x720")

        if (
            escena.get("tipo") == "pantalla_final"
            and i != len(escenas) - 1
        ):
            raise ValueError("La pantalla final debe ser la última")

        if indice >= len(secciones):
            raise ValueError(f"Escena {i}: capítulo desconocido")

        anterior = fin

    if (
        escenas[-1]["tipo"] != "pantalla_final"
        or abs(anterior - duracion) > 0.15
    ):
        raise ValueError(
            "Falta pantalla final o no se cubre toda la voz"
        )

    return secciones, escenas, duracion


def main():
    if os.environ.get("CANAL", "dato_nebular") != "dato_nebular":
        raise RuntimeError(
            "Este optimizador es exclusivo de Dato Nebular"
        )

    plan = leer_json(PLAN)
    timeline = leer_json(TIMELINE)

    secciones, escenas, duracion = revisar_entradas(plan, timeline)

    tema_actual = str(
        leer_json(TRABAJO / "tema.json").get("tema", "Ciencia")
    )

    originales = len(escenas)
    modificadas = 0
    nuevo_plan = dict(plan)
    nuevas_escenas = [dict(e) for e in escenas]

    originales_foto = Counter(
        e["archivo"]
        for e in escenas
        if e.get("origen") == "commons"
    )

    usados = set()

    with tempfile.TemporaryDirectory(
        prefix="laminas_f10_",
        dir=IMAGENES
    ) as temporal:
        temporal = Path(temporal)
        pendientes = []

        for i, escena in enumerate(escenas):
            if (
                escena.get("tipo") != "contenido"
                or escena.get("origen") == "commons"
            ):
                continue

            if escena.get("origen") != "generado":
                raise ValueError(
                    f"Origen visual inesperado en escena {i}"
                )

            nombre = f"lamina_f10_{i:04d}.jpg"

            if nombre in usados:
                raise ValueError("Archivo de lámina duplicado")

            usados.add(nombre)

            pintar_lamina(
                tema_actual,
                escena,
                secciones[int(escena["seccion"])],
                i,
                temporal / nombre
            )

            pendientes.append(
                (temporal / nombre, IMAGENES / nombre)
            )

            nuevas_escenas[i]["archivo"] = f"imagenes/{nombre}"
            nuevas_escenas[i]["origen"] = "generado"
            nuevas_escenas[i]["lamina_especifica_fase10"] = True

            modificadas += 1

        # Conservar las imágenes Wikimedia y sus créditos.
        for temporal_archivo, destino in pendientes:
            os.replace(temporal_archivo, destino)

    nuevo_plan["escenas"] = nuevas_escenas
    nuevo_plan["fase10_variedad_visual"] = True
    nuevo_plan["revision_manual_obligatoria"] = True
    nuevo_plan["nota_fase10"] = (
        "Láminas con términos del guion, de alineación temporal aproximada. "
        "No son recreaciones científicas ni fotografías reales. "
        "Revisar la pertinencia antes de hacer público el documental."
    )

    guardar_json_atomico(PLAN, nuevo_plan)

    recuento = {
        "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "canal": "dato_nebular",
        "escenas_total": originales,
        "laminas_unicas_generadas": modificadas,
        "escenas_wikimedia_conservadas": sum(
            originales_foto.values()
        ),
        "fotografias_wikimedia_distintas": len(originales_foto),
        "pantalla_final_conservada": True,
        "duracion_segundos": duracion,
        "sincronizacion_modificada": False,
        "revisar_rigor_y_relevancia": True
    }

    guardar_json_atomico(REPORTE, recuento)

    porcentaje = 100 * modificadas / max(1, originales - 1)

    lineas = [
        "DATO NEBULAR — REVISIÓN VISUAL FASE 10",
        "",
        f"Escenas: {originales}",
        f"Láminas conceptuales distintas: {modificadas}",
        f"Escenas Wikimedia intactas: {sum(originales_foto.values())}",
        f"Fotos Wikimedia distintas: {len(originales_foto)}",
        f"Proporción de láminas conceptuales: {porcentaje:.1f}%",
        "",
        "ANTES DE PUBLICAR:",
        "- Revisar que cada imagen corresponda a la narración real.",
        "- Verificar los créditos y licencias de Wikimedia.",
        "- Detectar capítulos visualmente repetitivos.",
        "- Confirmar que la pantalla final deja espacio a elementos interactivos.",
        "- Verificar el rigor científico: estos rótulos no verifican hechos.",
        "- El fragmento de narración usado para elegir términos es aproximado."
    ]

    if len(originales_foto) == 0:
        lineas.append(
            "- AVISO: ninguna fotografía real; considerar añadir recursos visuales."
        )
    elif porcentaje > 80:
        lineas.append(
            "- AVISO: predomina arte conceptual; revisar si aburre o resulta genérico."
        )

    REVISION.write_text(
        "\n".join(lineas) + "\n",
        encoding="utf-8"
    )

    print(
        json.dumps(recuento, ensure_ascii=False, indent=2),
        flush=True
    )
    print(
        "El audio, el montaje de Shorts y la subida privada no se han alterado."
    )


if __name__ == "__main__":
    main()
