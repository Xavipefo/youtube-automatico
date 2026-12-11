#!/usr/bin/env python3
"""DN-40: tres miniaturas neón con fotografía científica y respaldo original.

Diseño inspirado en la estructura visual de Pixel Feroz, sin usar contenido
de videojuegos ni nuevas descargas. No modifica la privacidad ni publica.
"""
import argparse
import hashlib
import json
import math
import re
import shutil
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

from seleccion_visual_nebular import normalizar, terminos, consulta_contextual
from ilustraciones_termicas_dn42 import tarjeta_termica
from ilustraciones_camellos_dn43 import dibujar_camello
from ilustraciones_isotopos_dn44 import dibujar_isotopos

BASE = Path(__file__).resolve().parent
WORK = BASE / "videos_largos" / "trabajo"
SHORT = BASE / "videos"
MAX_BYTES = 2 * 1024 * 1024
PALETAS = (
    ((3, 13, 38), (0, 237, 244), (255, 205, 44)),
    ((18, 9, 39), (251, 66, 169), (255, 228, 61)),
    ((7, 20, 36), (255, 215, 56), (0, 235, 231)),
)
FONTS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
)
RUIDO = frozenset((
    "como", "funciona", "funcionan", "que", "tienen", "tiene", "de",
    "sorprendente", "por", "porque", "se", "estudia", "estudian",
    "los", "las", "el", "la", "un", "una", "para", "del", "en",
))


def leer_json(ruta):
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if not isinstance(datos, dict):
        raise ValueError("Se esperaba objeto JSON: " + str(ruta))
    return datos


def fuente(tamano):
    for nombre in FONTS:
        if Path(nombre).is_file():
            return ImageFont.truetype(nombre, tamano)
    raise RuntimeError("Falta una fuente compatible para miniaturas")


def limpiar_rotulo(texto):
    """Rótulos anclados al tema, sin inventar afirmaciones ni cifras."""
    texto = re.sub(r"\s+", " ", str(texto)).strip(" ¿?¡!.,;:")
    palabras = texto.split()
    if not palabras:
        return "DATO CIENTÍFICO"
    return " ".join(palabras[:5]).upper()[:55]


def rotulos_short(tema, titulo):
    origen = re.sub(r"\s+", " ", str(tema)).strip()
    utiles = [p for p in origen.split() if normalizar(p) not in RUIDO]
    sujeto = " ".join(utiles[:4]) if utiles else origen
    opciones = [
        limpiar_rotulo(sujeto),
        limpiar_rotulo(origen),
        limpiar_rotulo(sujeto + " AL DETALLE"),
    ]
    # Si el tema es corto, la variante B conserva el gancho del título.
    if opciones[0] == opciones[1]:
        opciones[1] = limpiar_rotulo(titulo)
    if len(set(opciones)) < 3:
        opciones[2] = limpiar_rotulo("ASÍ ES " + sujeto)
    if len(set(opciones)) < 3:
        opciones[1] = limpiar_rotulo("CIENCIA: " + sujeto)
    return opciones


def _foto_valida(ruta, raiz):
    ruta = Path(ruta).resolve()
    return ruta.is_relative_to(Path(raiz).resolve()) and ruta.is_file()


def elegir_fuente_largo(tema, visual):
    carpeta = WORK / "imagenes"
    usados = {
        Path(x.get("archivo", "")).name
        for x in visual.get("escenas", [])
        if isinstance(x, dict) and x.get("origen") == "commons"
    }
    contexto = tema.get("tema", "") + " " + tema.get("enfoque", "")
    claves = terminos(contexto)
    # Añadir términos científicos internacionales (p. ej. agujero negro
    # -> black hole) conservando la selección previa de Commons.
    traduccion = consulta_contextual(contexto)
    if traduccion:
        claves.update(terminos(traduccion[0]))
        claves.update(terminos(" ".join(traduccion[1])))
    puntuadas = []
    for f in visual.get("fotografias", []):
        if not isinstance(f, dict):
            continue
        nombre = Path(str(f.get("archivo", ""))).name
        ruta = carpeta / nombre
        if not nombre or nombre not in usados or not _foto_valida(ruta, carpeta):
            continue
        metadatos = (
            str(f.get("titulo", "")) + " "
            + str(f.get("busqueda", "")) + " "
            + str(f.get("fuente", ""))
        )
        coincidencia = len(claves & terminos(metadatos))
        if coincidencia:
            puntuadas.append((coincidencia, nombre, ruta, f))
    if not puntuadas:
        return None, {"tipo": "arte_original", "motivo": "sin_foto_tematica_verificable"}
    puntuadas.sort(key=lambda x: (-x[0], x[1]))
    _, _, ruta, f = puntuadas[0]
    return ruta, {
        "tipo": "commons_verificada_en_montaje",
        "titulo_fuente": str(f.get("titulo", "")),
        "fuente": str(f.get("fuente", "")),
        "licencia": str(f.get("licencia", "")),
    }


def elegir_fuente_short():
    ruta = SHORT / "portada_fuente_dn40.jpg"
    informe = SHORT / "informe_clips_nebular.json"
    if not _foto_valida(ruta, SHORT) or not informe.is_file():
        return None, {"tipo": "arte_original", "motivo": "sin_foto_incorporada"}
    datos = leer_json(informe)
    procedencia = datos.get("imagen_portada_dn40")
    if (
        datos.get("canal") != "dato_nebular"
        or not isinstance(procedencia, dict)
        or not procedencia.get("fuente")
    ):
        return None, {"tipo": "arte_original", "motivo": "falta_trazabilidad"}
    tipo="ilustracion_original" if procedencia.get("origen")=="generado_localmente" else "fotografia_ya_incorporada"
    return ruta, {"tipo": tipo, **procedencia}


def _tema_estilo(texto):
    t = normalizar(texto)
    for grupo, palabras in (
        ("lagrimas", ("lagrima", "lloramos", "llorar")),
        ("geometria", ("geometria del universo", "curvatura del espacio")),
        ("isotopos", ("isotopo", "isotopos", "helio-3", "helio-4")),
        ("camello", ("camello", "camellos", "dromedario", "dromedarios")),
        ("termica", ("radiacion termica", "infrarroja", "infrarrojo",
                     "camara termica", "termografia")),
        ("espacio", ("agujero negro", "galaxia", "estrella", "planeta", "telescopio", "universo")),
        ("vida", ("adn", "cerebro", "neurona", "celula", "memoria", "microbio")),
        ("oceano", ("oceano", "marino", "pez", "agua", "orca", "medusa")),
    ):
        if any(p in t for p in palabras):
            return grupo
    return "ciencia"


def fondo_original(tamano, tema, variante, paleta):
    w, h = tamano
    tinta, neon, secundario = paleta
    img = Image.new("RGB", (w, h), tinta)
    d = ImageDraw.Draw(img)
    tipo = _tema_estilo(tema)
    if tipo in ("termica", "camello", "isotopos"):
        esquema = (
            tarjeta_termica(variante)
            if tipo == "termica"
            else dibujar_camello(variante)
            if tipo == "camello"
            else dibujar_isotopos(variante)
        )
        if w > h:
            visible = esquema.resize((int(w*.48), int(h*.80)), Image.Resampling.LANCZOS)
            img.paste(visible, (w-visible.width-35, (h-visible.height)//2))
        else:
            visible = esquema.resize((w-100, int(h*.59)), Image.Resampling.LANCZOS)
            img.paste(visible, (50, 200))
        return img
    if tipo in ("lagrimas", "geometria"):
        cx = int(w * (.25 if variante == 2 and w > h else .73 if w > h else .5))
        cy = int(h * (.32 if variante == 1 else .47))
        r = int(min(w,h)*.25)
        if tipo == "lagrimas":
            for j in range(4):
                rr = r - j*12
                pts = [(cx,cy-rr), (cx-rr//2,cy), (cx-rr//2,cy+rr//3), (cx,cy+rr*2//3), (cx+rr//2,cy+rr//3), (cx+rr//2,cy)]
                d.polygon(pts, fill=(8+j*9,45+j*22,80+j*32), outline=neon, width=3)
            d.arc((cx-r//3,cy-r//8,cx+r//4,cy+r//2),90,220,fill=secundario,width=9)
        else:
            for j in range(-5,6):
                pts=[(cx+int(r*k/8),cy+int(r*(j/7+.32*(k/8)**2))) for k in range(-12,13)]
                d.line(pts,fill=neon,width=4)
                pts=[(cx+int(r*(j/7+.32*(k/8)**2)),cy+int(r*k/8)) for k in range(-12,13)]
                d.line(pts,fill=secundario,width=3)
        return img
    # Arte geométrico explícitamente original, no representa fotografía real.
    cx, cy = int(w * (.64 if w > h else .5)), int(h * (.52 if w > h else .39))
    r = int(min(w, h) * (.29 if w > h else .32))
    for k in range(6, 0, -1):
        radio = int(r * (0.5 + k * 0.21))
        d.ellipse((cx-radio, cy-radio, cx+radio, cy+radio),
                  outline=neon if k % 2 else secundario, width=max(2, 9-k))
    if tipo == "vida":
        for z in range(-8, 9):
            y = cy + int(z*r/10)
            x = cx + int(r * .45 * math.sin(z*0.70))
            d.ellipse((x-10, y-10, x+10, y+10), fill=secundario)
            d.ellipse((2*cx-x-10, y-10, 2*cx-x+10, y+10), fill=neon)
    elif tipo == "espacio":
        d.ellipse((cx-r//2, cy-r//2, cx+r//2, cy+r//2), fill=tinta)
    elif tipo == "oceano":
        for j in range(5):
            y = cy + j * r // 5
            d.arc((cx-r, y-r//3, cx+r, y+r//3), 0, 180, fill=secundario, width=6)
    return img


def _text_lines(draw, texto, f, ancho):
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = (actual + " " + palabra).strip()
        if draw.textbbox((0, 0), prueba, font=f, stroke_width=2)[2] <= ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def dibujar(tema, rotulo, variante, formato, fuente_foto=None):
    if formato not in ("short", "largo") or variante not in (0, 1, 2):
        raise ValueError("Formato o variante de miniatura no válido")
    w, h = (1080, 1920) if formato == "short" else (1280, 720)
    paleta = PALETAS[variante]
    tinta, neon, secundario = paleta
    imagen = None
    if fuente_foto:
        try:
            with Image.open(fuente_foto) as im:
                imagen = ImageOps.fit(
                    ImageOps.exif_transpose(im).convert("RGB"), (w, h),
                    method=Image.Resampling.LANCZOS,
                    centering=(.55, .45) if formato == "short" else (.57, .5),
                )
        except (OSError, ValueError, Image.DecompressionBombError):
            imagen = None
    if imagen is None:
        imagen = fondo_original((w, h), tema, variante, paleta)
    else:
        imagen = ImageEnhance.Contrast(imagen).enhance(1.19)
        imagen = ImageEnhance.Color(imagen).enhance(1.15)

    capa = Image.new("RGBA", (w, h))
    cd = ImageDraw.Draw(capa)
    if formato == "short":
        for y in range(h):
            alpha = int(min(240, 9 + 226 * (y / h)**2.6))
            cd.line((0, y, w, y), fill=(*tinta, alpha))
        x0, y0, ancho, alto, inicio, maxlineas = 70, 1380, w-140, 350, 146, 3
    elif variante == 1:
        for y in range(h):
            alpha = int(min(240, 19 + 208 * (y / h)**2))
            cd.line((0, y, w, y), fill=(*tinta, alpha))
        x0, y0, ancho, alto, inicio, maxlineas = 64, 445, w-128, 185, 104, 2
    elif variante == 2:
        for x in range(w):
            alpha = int(min(241, 12 + 223 * (x / w)**1.6))
            cd.line((x, 0, x, h), fill=(*tinta, alpha))
        x0, y0, ancho, alto, inicio, maxlineas = 683, 250, 525, 350, 108, 3
    else:
        for x in range(w):
            alpha = int(min(241, 14 + 230 * (1-x/w)**1.6))
            cd.line((x, 0, x, h), fill=(*tinta, alpha))
        x0, y0, ancho, alto, inicio, maxlineas = 62, 250, 585, 350, 108, 3

    imagen = Image.alpha_composite(imagen.convert("RGBA"), capa)
    d = ImageDraw.Draw(imagen)
    marco = max(7, round(w * .007))
    d.rounded_rectangle((13, 13, w-14, h-14), radius=25, outline=neon, width=marco)
    d.rounded_rectangle((34, 32, 326, 104), radius=16,
                        fill=(*tinta, 230), outline=secundario, width=3)
    d.text((51, 51), "DATO NEBULAR", fill=(250, 252, 255),
           font=fuente(32 if formato=="short" else 30))
    texto = limpiar_rotulo(rotulo)
    for tam in range(inicio, 37, -3):
        f = fuente(tam)
        lineas = _text_lines(d, texto, f, ancho)
        salto = int(tam * 1.14)
        if len(lineas) <= maxlineas and len(lineas)*salto <= alto and all(
            d.textbbox((0, 0), linea, font=f)[2] <= ancho for linea in lineas
        ):
            break
    else:
        raise ValueError("Rótulo demasiado largo: " + texto)
    for linea in lineas:
        d.text((x0+5, y0+7), linea, font=f, fill=(*tinta, 255),
               stroke_width=10, stroke_fill=(*tinta, 255))
        d.text((x0, y0), linea, font=f, fill=(255, 255, 255),
               stroke_width=3, stroke_fill=(*neon, 255))
        y0 += salto
    ybarra = int(h*.90)
    d.rounded_rectangle((x0, ybarra, x0+int(w*.26), ybarra+14),
                        radius=7, fill=secundario)
    d.text((x0, ybarra+24),
           "CIENCIA • EXPLICADA" if formato=="largo" else "DESCUBRE EL DATO",
           font=fuente(29 if formato=="largo" else 33), fill=neon)
    from visuales_navidad_2026 import decorar
    return decorar(imagen.convert("RGB"), tema)


def guardar_jpg(imagen, destino):
    for calidad in (90, 82, 73, 64, 54):
        imagen.save(destino, "JPEG", quality=calidad, optimize=True, subsampling=0)
        if 0 < destino.stat().st_size < MAX_BYTES:
            with Image.open(destino) as control:
                control.verify()
            return
    raise ValueError("Miniatura excede 2 MB")


def _contacto(rutas, destino, formato):
    escala = (320, 180) if formato=="largo" else (230, 409)
    pad = 18
    w, h = escala
    hoja = Image.new("RGB", (w*3+pad*4, h+pad*3+34), (7, 15, 28))
    d = ImageDraw.Draw(hoja)
    for i, ruta in enumerate(rutas):
        with Image.open(ruta) as im:
            hoja.paste(ImageOps.fit(im.convert("RGB"), escala), (pad+(w+pad)*i, 52))
        d.text((pad+(w+pad)*i, 15), "VARIANTE "+ "ABC"[i],
               font=fuente(22), fill=(241, 245, 251))
    guardar_jpg(hoja, destino)


def generar(tipo):
    if tipo == "short":
        carpeta = SHORT
        tema = (BASE / "guiones" / "tema_actual.txt").read_text(encoding="utf-8").strip()
        titulo = (BASE / "guiones" / "titulo.txt").read_text(encoding="utf-8").strip()
        nombres = ["miniatura.jpg", "miniatura_alternativa_2.jpg", "miniatura_alternativa_3.jpg"]
        rotulos = rotulos_short(tema, titulo)
        foto, procedencia = elegir_fuente_short()
    elif tipo == "largo":
        carpeta = WORK
        datos = leer_json(WORK / "tema.json")
        presentacion = leer_json(WORK / "presentacion.json")
        visual = leer_json(WORK / "plan_visual.json")
        if presentacion.get("canal") != "dato_nebular" or presentacion.get("tema_id") != datos.get("id"):
            raise RuntimeError("Presentación incompatible con el tema actual")
        from generar_presentacion_larga import titulos_y_textos
        _, rotulos, _ = titulos_y_textos(datos)
        tema = str(datos["tema"])
        titulo = str(presentacion["titulo_principal"])
        nombres = ["miniatura.jpg", "miniatura_alternativa_2.jpg", "miniatura_alternativa_3.jpg"]
        foto, procedencia = elegir_fuente_largo(datos, visual)
        if datos.get("id") in ("las-lagrimas", "geometria-universo"):
            foto, procedencia = None, {"tipo": "arte_original", "motivo": "ilustracion_tematica_especifica"}
    else:
        raise ValueError("Tipo de miniatura inválido")
    if not tema or not titulo or len(rotulos)!=3:
        raise ValueError("Faltan tema, título o variantes")
    # Render completo temporal: ante error no sustituye portadas originales.
    carpeta.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dn40_", dir=carpeta) as temp:
        t = Path(temp)
        rutas = []
        for indice, (nombre, texto) in enumerate(zip(nombres, rotulos)):
            destino = t / nombre
            guardar_jpg(dibujar(tema, texto, indice, tipo, foto), destino)
            rutas.append(destino)
        if len({hashlib.sha256(p.read_bytes()).hexdigest() for p in rutas}) != 3:
            raise RuntimeError("Las tres portadas no son distintas")
        contacto = t / "comparativa_portadas_dn40.jpg"
        _contacto(rutas, contacto, tipo)
        informe = {
            "canal": "dato_nebular", "fase": "DN-40", "formato": tipo,
            "tema": tema, "titulo": titulo, "estado": "revisar_manual",
            "variantes": [
                {"opcion": letra, "archivo": nombre, "texto": limpiar_rotulo(texto)}
                for letra, nombre, texto in zip("ABC", nombres, rotulos)
            ],
            "imagen_principal": procedencia,
            "experimento_automatico": False,
            "nota": "A/B oficial no disponible en Shorts; revisión de derechos y exactitud obligatoria.",
        }
        (t / "informe_portadas_dn40.json").write_text(
            json.dumps(informe, ensure_ascii=False, indent=2)+"\n", encoding="utf-8"
        )
        for ruta in rutas + [contacto, t / "informe_portadas_dn40.json"]:
            ruta.replace(carpeta / ruta.name)
    print("DN-40: tres portadas listas:", tipo, "-", procedencia.get("tipo"))
    return informe


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tipo", choices=("short", "largo"), required=True)
    args = parser.parse_args()
    generar(args.tipo)


if __name__ == "__main__":
    main()
