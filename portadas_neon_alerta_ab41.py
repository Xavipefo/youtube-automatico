#!/usr/bin/env python3
"""AB-41: tres propuestas de miniatura tecnológica, sin nuevas descargas.

A conserva exactamente la miniatura AB-34.5 ya auditada; B y C emplean
solo ilustraciones y textos obtenidos de la presentación del tema real.
Nunca altera la miniatura principal auditada ni publica contenido.
"""
import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

RAIZ = Path(__file__).resolve().parent
VIDEOS = RAIZ / "videos"
GUIONES = RAIZ / "guiones"
COLORES = (
    ((3, 18, 39), (32, 246, 228), (255, 210, 85)),
    ((25, 11, 48), (254, 72, 158), (255, 229, 96)),
)


def _fuente(tam):
    candidatos = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    )
    for ruta in candidatos:
        if Path(ruta).is_file():
            return ImageFont.truetype(ruta, tam)
    raise RuntimeError("Falta una fuente de letra en el runner")


def _resumir(texto, max_palabras=5):
    """Titular completo: nunca acabar en EN, DE, POR ni cortar palabras."""
    texto = re.sub(r"\s+", " ", str(texto)).strip(" ¿?¡!.,;:")
    if not texto:
        raise ValueError("El texto de miniatura no está definido")
    palabras = texto.split()[:max_palabras]
    finales_invalidos = {"de","del","en","por","para","con","a",
                         "la","el","los","las","un","una","y","que"}
    while len(palabras)>1 and palabras[-1].casefold() in finales_invalidos:
        palabras.pop()
    while len(" ".join(palabras))>64 and len(palabras)>1:
        palabras.pop()
    if len(" ".join(palabras))>64:
        raise ValueError("Palabra demasiado larga para miniatura")
    return " ".join(palabras).upper()


def _lineas(dibujo, texto, fuente, ancho):
    salida, actual = [], ""
    for palabra in texto.split():
        prueba = (actual + " " + palabra).strip()
        if actual and dibujo.textbbox((0, 0), prueba, font=fuente)[2] > ancho:
            salida.append(actual)
            actual = palabra
        else:
            actual = prueba
    if actual:
        salida.append(actual)
    return salida


def variante(original, texto, apoyo, categoria, indice):
    if indice not in (0, 1):
        raise ValueError("Variante fuera de rango")
    w, h = 1080, 1920
    oscuro, neon, acento = COLORES[indice]
    base = ImageOps.fit(original.convert("RGB"), (w, h))
    if indice == 0:
        base = ImageEnhance.Contrast(base).enhance(1.25)
        # Mantener icono/campo principal y diseñar un nuevo pie de texto.
        tintada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(tintada)
        for y in range(1000, h):
            opacidad = round(230 * (y-1000)/(h-1000))
            d.line((0, y, w, y), fill=(*oscuro, opacidad))
        base = Image.alpha_composite(base.convert("RGBA"), tintada)
        ancla = (90, 1270)
    else:
        # Diseño lateral de alto contraste: composición muy distinta de B.
        base = ImageEnhance.Color(base).enhance(.60)
        tintada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(tintada)
        for x in range(w):
            opacidad = int(220 * (1.0-x/w)**.75)
            d.line((x, 0, x, h), fill=(*oscuro, opacidad))
        base = Image.alpha_composite(base.convert("RGBA"), tintada)
        ancla = (78, 1010)

    d = ImageDraw.Draw(base)
    d.rounded_rectangle((20, 20, w-21, h-21), radius=29,
                        outline=neon, width=13)
    d.rounded_rectangle((75, 65, 526, 150), radius=21,
                        fill=(*oscuro, 248), outline=acento, width=4)
    d.text((102, 82), "ALERTA BINARIA",
           font=_fuente(42), fill=(255, 255, 255))
    d.rounded_rectangle((74, 193, 74+min(690, 160+len(categoria)*23), 260),
                        radius=16, fill=(*oscuro, 235), outline=neon, width=3)
    d.text((95, 207), categoria.upper()[:24],
           font=_fuente(27), fill=neon)

    texto = _resumir(texto)
    x0, y0 = ancla
    max_ancho = w-175
    for tam in range(113, 44, -4):
        f = _fuente(tam)
        lineas = _lineas(d, texto, f, max_ancho)
        if (len(lineas) <= 3 and
                len(lineas)*(tam+13) <= 390):
            break
    else:
        raise ValueError("Titular demasiado largo")
    for linea in lineas:
        d.text((x0+5, y0+7), linea, font=f, fill=oscuro,
               stroke_width=11, stroke_fill=oscuro)
        d.text((x0, y0), linea, font=f, fill=(255, 255, 255),
               stroke_width=4, stroke_fill=neon)
        y0 += tam+13
    if apoyo.strip():
        apoyo = _resumir(apoyo, 5)
        for t in range(55, 25, -3):
            fa = _fuente(t)
            if d.textbbox((0, 0), apoyo, font=fa)[2] < max_ancho:
                break
        d.text((x0, 1700), apoyo, font=fa, fill=acento)
    d.rounded_rectangle((78, 1825, 460, 1843), radius=9, fill=neon)
    return base.convert("RGB")


def _guardar(imagen, destino):
    for calidad in (90, 82, 72, 62):
        imagen.save(destino, "JPEG", quality=calidad, optimize=True)
        if 0 < destino.stat().st_size <= 2 * 1024 * 1024:
            with Image.open(destino) as im:
                im.verify()
            return
    raise RuntimeError("La miniatura supera 2 MB")


def generar(videos=VIDEOS, guiones=GUIONES):
    original_path = videos / "miniatura.jpg"
    metadatos = videos / "informe_miniatura_alerta.json"
    tema = (guiones / "tema_actual.txt").read_text(encoding="utf-8").strip()
    titulo = (guiones / "titulo.txt").read_text(encoding="utf-8").strip()
    datos = json.loads(metadatos.read_text(encoding="utf-8"))
    if (datos.get("canal") != "alerta_binaria"
            or datos.get("fase") != "AB-34.5"
            or datos.get("titulo") != titulo
            or datos.get("tema") != tema):
        raise RuntimeError("La miniatura AB-34.5 no coincide con el tema actual")
    with Image.open(original_path) as im:
        if im.size != (1080, 1920) or im.format != "JPEG":
            raise ValueError("Miniatura original no válida")
        original = im.copy()
    principal = str(datos.get("miniatura_principal", ""))
    apoyo = str(datos.get("miniatura_apoyo", ""))
    categoria = str(datos.get("categoria", "seguridad digital"))
    nombres = ("miniatura_alternativa_2.jpg", "miniatura_alternativa_3.jpg")
    videos.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ab41_", dir=videos) as temp:
        carpeta = Path(temp)
        rutas = [original_path]
        for i, nombre in enumerate(nombres):
            ruta = carpeta / nombre
            _guardar(variante(
                original,
                principal if i == 0 else (apoyo or principal),
                apoyo if i == 0 else principal,
                categoria, i
            ), ruta)
            rutas.append(ruta)
        # Comprobación contra alternativas duplicadas.
        if len({hashlib.sha256(x.read_bytes()).hexdigest() for x in rutas}) != 3:
            raise RuntimeError("Las tres miniaturas son iguales")
        ancho, alto = 230, 409
        hoja = Image.new("RGB", (ancho*3+64, alto+95), (7, 14, 31))
        d = ImageDraw.Draw(hoja)
        for i, ruta in enumerate(rutas):
            with Image.open(ruta) as im:
                vista = ImageOps.fit(im.convert("RGB"), (ancho, alto))
                hoja.paste(vista, (16+(ancho+16)*i, 57))
            d.text((16+(ancho+16)*i, 15), "OPCIÓN " + "ABC"[i],
                   font=_fuente(25), fill=(250, 250, 255))
        _guardar(hoja, carpeta / "comparativa_portadas_ab41.jpg")
        informe = {
            "canal": "alerta_binaria",
            "version": "AB-41",
            "tema": tema,
            "titulo": titulo,
            "miniaturas": [
                {"opcion": "A", "archivo": "miniatura.jpg", "origen": "AB-34.5 auditada"},
                {"opcion": "B", "archivo": nombres[0], "texto": _resumir(principal)},
                {"opcion": "C", "archivo": nombres[1],
                 "texto": _resumir(apoyo or principal)},
            ],
            "origen_recursos": "diseño vectorial local, sin descargas nuevas",
            "experimento_automatico": False,
            "estado": "revisión humana pendiente",
        }
        (carpeta / "informe_portadas_ab41.json").write_text(
            json.dumps(informe, ensure_ascii=False, indent=2)+"\n",
            encoding="utf-8"
        )
        for nombre in (*nombres, "comparativa_portadas_ab41.jpg", "informe_portadas_ab41.json"):
            os.replace(carpeta / nombre, videos / nombre)
    print("AB-41: miniaturas A/B/C listas sin cambiar la portada principal")
    return informe


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--canal", choices=("alerta_binaria",), required=True)
    args = parser.parse_args()
    if args.canal != "alerta_binaria":
        raise ValueError("Canal inválido")
    generar()


if __name__ == "__main__":
    main()
