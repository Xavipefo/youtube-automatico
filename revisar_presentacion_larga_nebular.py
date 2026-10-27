"""Fase 11 - auditoria de titulos/portadas del documental Dato Nebular.

Se ejecuta DESPUES de generar_presentacion_larga.py y ANTES de subir.
NO altera el titulo, la miniatura, los creditos ni la privacidad.
Crea una comparativa, una ficha editorial y un informe JSON.
Solo bloquea errores tecnicos o de integridad. Las alertas son manuales.
"""

import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageChops, ImageStat

RAIZ = Path(__file__).resolve().parent
TRABAJO = RAIZ / 'videos_largos' / 'trabajo'
COMPARATIVA = TRABAJO / 'comparativa_portadas_fase11.jpg'
INFORME = TRABAJO / 'informe_presentacion_fase11.json'
REVISION = TRABAJO / 'revision_presentacion_fase11.txt'

MINIATURAS = [
    TRABAJO / 'miniatura.jpg',
    TRABAJO / 'miniatura_alternativa_2.jpg',
    TRABAJO / 'miniatura_alternativa_3.jpg',
]

STOPWORDS = set('''a al algo algunos ante bajo bien como con contra de del desde donde e el ella ellas ellos en entre era es esa ese eso esta estas este esto estos fue ha hacia hasta hay la las le lo los mas me mi muy ni no nos o os para pero por porque que quien se ser si sin sobre son su sus tan tanto te tu tus un una unas uno unos y ya'''.split())

GANCHOS_DUDOSOS = (
    'no te lo vas a creer',
    'secreto que nadie',
    '100% garantizado',
    'nadie quiere que sepas',
    'la verdad oculta',
    'esto cambiara todo',
    'te dejara sin palabras',
)


# ==========================================
# LEER ARCHIVOS
# ==========================================

def leer_json(nombre):
    ruta = TRABAJO / nombre

    if not ruta.is_file():
        raise FileNotFoundError(f'Falta {ruta}')

    return json.loads(
        ruta.read_text(encoding='utf-8')
    )


def leer_texto(nombre):
    ruta = TRABAJO / nombre

    if not ruta.is_file():
        raise FileNotFoundError(f'Falta {ruta}')

    texto = ruta.read_text(
        encoding='utf-8'
    ).strip()

    if not texto:
        raise ValueError(
            f'Archivo vacio: {nombre}'
        )

    return texto


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):
    texto = unicodedata.normalize(
        'NFD',
        str(texto).casefold()
    )

    texto = ''.join(
        c for c in texto
        if unicodedata.category(c) != 'Mn'
    )

    return re.sub(
        r'[^a-z0-9]+',
        ' ',
        texto
    ).strip()


def palabras(texto):
    return {
        palabra
        for palabra in normalizar(texto).split()
        if len(palabra) >= 4
        and palabra not in STOPWORDS
    }


# ==========================================
# LEER TITULOS ALTERNATIVOS
# ==========================================

def etiquetas_titulos(texto):
    encontrados = []

    for linea in texto.splitlines():
        linea = linea.strip()

        coincide = re.match(
            r'^([1-3])[.)]\s+(.+)$',
            linea
        )

        if coincide:
            encontrados.append(
                coincide.group(2).strip()
            )

    if len(encontrados) != 3:
        raise ValueError(
            'titulos_alternativos.txt debe '
            'contener 3 titulos numerados'
        )

    return encontrados


# ==========================================
# FUENTES
# ==========================================

def fuente(tamano):
    rutas = (
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf',
    )

    for ruta in rutas:
        if Path(ruta).is_file():
            return ImageFont.truetype(
                ruta,
                tamano
            )

    return ImageFont.load_default()


# ==========================================
# AJUSTAR LINEAS DE TEXTO
# ==========================================

def ajustar_lineas(
    dibujo,
    texto,
    tipografia,
    anchura,
    max_lineas=3
):
    lineas = []
    linea = ''

    for palabra in texto.split():
        nueva = (
            linea + ' ' + palabra
        ).strip()

        caja = dibujo.textbbox(
            (0, 0),
            nueva,
            font=tipografia
        )

        if linea and caja[2] - caja[0] > anchura:
            lineas.append(linea)
            linea = palabra
        else:
            linea = nueva

    if linea:
        lineas.append(linea)

    if len(lineas) > max_lineas:
        lineas = lineas[:max_lineas]
        ultima = lineas[-1]

        while ultima:
            caja = dibujo.textbbox(
                (0, 0),
                ultima + '…',
                font=tipografia
            )

            if caja[2] - caja[0] <= anchura:
                break

            ultima = ultima[:-1].rstrip()

        lineas[-1] = ultima + '…'

    return lineas


# ==========================================
# CREAR COMPARATIVA DE MINIATURAS
# ==========================================

def pintar_comparativa(titulos):
    ancho = 1500
    alto = 750

    imagen = Image.new(
        'RGB',
        (ancho, alto),
        '#101B2C'
    )

    dib = ImageDraw.Draw(imagen)

    dib.text(
        (42, 22),
        'DATO NEBULAR · COMPARATIVA DE PORTADAS',
        font=fuente(28),
        fill='#FFFFFF'
    )

    dib.text(
        (42, 65),
        'Versiones para revision humana · no es una prueba A/B real',
        font=fuente(17),
        fill='#AFC8D5'
    )

    for indice, (ruta, titulo) in enumerate(
        zip(MINIATURAS, titulos),
        start=1
    ):
        x = 18 + (indice - 1) * 498

        dib.rounded_rectangle(
            (x, 110, x + 470, 725),
            radius=18,
            fill='#1B3045',
            outline='#416578',
            width=2
        )

        dib.text(
            (x + 20, 126),
            f'OPCION {indice}',
            font=fuente(26),
            fill='#75DEEE'
        )

        with Image.open(ruta) as original:
            fotograma = ImageOps.fit(
                original.convert('RGB'),
                (442, 249)
            )

            mini = ImageOps.fit(
                original.convert('RGB'),
                (234, 132)
            )

        imagen.paste(
            fotograma,
            (x + 14, 180)
        )

        dib.text(
            (x + 18, 451),
            'Asi se ve a menor tamano:',
            font=fuente(16),
            fill='#C8D8E4'
        )

        imagen.paste(
            mini,
            (x + 18, 482)
        )

        dib.text(
            (x + 18, 633),
            'TITULO:',
            font=fuente(15),
            fill='#75DEEE'
        )

        for linea_idx, linea in enumerate(
            ajustar_lineas(
                dib,
                titulo,
                fuente(17),
                427,
                3
            )
        ):
            dib.text(
                (x + 18, 655 + linea_idx * 20),
                linea,
                font=fuente(17),
                fill='#FFFFFF'
            )

    imagen.save(
        COMPARATIVA,
        format='JPEG',
        quality=87,
        optimize=True
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    # ======================================
    # COMPROBAR CANAL
    # ======================================

    if os.environ.get(
        'CANAL',
        'dato_nebular'
    ).strip() != 'dato_nebular':
        raise RuntimeError(
            'Esta revision solo admite Dato Nebular'
        )

    # ======================================
    # CARGAR ARCHIVOS
    # ======================================

    tema = leer_json('tema.json')

    presentacion = leer_json(
        'presentacion.json'
    )

    tiempo = leer_json(
        'audio/timeline.json'
    )

    titulo_actual = leer_texto(
        'titulo.txt'
    )

    alternativas = etiquetas_titulos(
        leer_texto('titulos_alternativos.txt')
    )

    descripcion = leer_texto(
        'descripcion.txt'
    )

    capitulos = leer_texto(
        'capitulos_youtube.txt'
    )

    guion = leer_texto(
        'guion.txt'
    )

    # ======================================
    # COMPROBAR INTEGRIDAD
    # ======================================

    if (
        not isinstance(tema, dict)
        or not tema.get('id')
        or not tema.get('tema')
    ):
        raise ValueError(
            'tema.json incompleto'
        )

    if not isinstance(presentacion, dict) or (
        presentacion.get('canal') != 'dato_nebular'
        or presentacion.get('tema_id') != tema['id']
        or presentacion.get('privacidad_prevista') != 'private'
        or presentacion.get('revision_manual_obligatoria') is not True
    ):
        raise RuntimeError(
            'La presentacion no corresponde '
            'al documental privado'
        )

    # ======================================
    # VALIDAR TITULOS
    # ======================================

    if (
        titulo_actual != alternativas[0]
        or presentacion.get('titulo_principal') != titulo_actual
    ):
        raise RuntimeError(
            'El titulo principal no coincide '
            'con las propuestas'
        )

    if len(set(alternativas)) != 3:
        raise RuntimeError(
            'No hay tres titulos diferentes'
        )

    if not all(
        12 <= len(t) <= 100
        for t in alternativas
    ):
        raise RuntimeError(
            'Titulo alternativo demasiado corto o largo'
        )

    # ======================================
    # VALIDAR DESCRIPCION
    # ======================================

    if not 10 <= len(
        descripcion.encode('utf-8')
    ) <= 5000:
        raise RuntimeError(
            'Descripcion fuera de limites admitidos por el flujo'
        )

    if capitulos not in descripcion:
        raise RuntimeError(
            'La descripcion no contiene '
            'los capitulos originales'
        )

    # ======================================
    # VALIDAR CAPITULOS
    # ======================================

    if not re.search(
        r'(?m)^00:00\s+\S+',
        capitulos
    ):
        raise RuntimeError(
            'Los capitulos no comienzan en 00:00'
        )

    if len([
        l
        for l in capitulos.splitlines()
        if re.match(r'^\d{2}:\d{2}\s+', l)
    ]) < 3:
        raise RuntimeError(
            'Faltan marcas de capitulos'
        )

    # ======================================
    # VALIDAR DURACION
    # ======================================

    if not 600 <= float(
        tiempo.get('duracion_total_segundos', 0)
    ) <= 900:
        raise RuntimeError(
            'La narracion ya no esta '
            'entre 10 y 15 minutos'
        )

    # ======================================
    # COMPROBAR MINIATURAS
    # ======================================

    imagenes_reducidas = []
    tamaños = []

    for ruta in MINIATURAS:

        if not ruta.is_file():
            raise FileNotFoundError(
                f'Falta miniatura: {ruta.name}'
            )

        if ruta.stat().st_size >= 2 * 1024 * 1024:
            raise RuntimeError(
                'Miniatura demasiado grande '
                f'para el publicador: {ruta.name}'
            )

        with Image.open(ruta) as imagen:

            if (
                imagen.format != 'JPEG'
                or imagen.size != (1280, 720)
            ):
                raise RuntimeError(
                    'Miniatura con formato o '
                    f'resolucion incorrecta: {ruta.name}'
                )

            imagenes_reducidas.append(
                ImageOps.fit(
                    imagen.convert('RGB'),
                    (192, 108)
                ).copy()
            )

        tamaños.append(
            ruta.stat().st_size
        )

    # ======================================
    # ANALIZAR TITULOS
    # ======================================

    avisos = []
    revisiones = []

    evidencias = palabras(
        str(tema['tema'])
        + ' '
        + str(tema.get('enfoque', ''))
        + ' '
        + guion
    )

    palabras_tema = palabras(
        str(tema['tema'])
        + ' '
        + str(tema.get('enfoque', ''))
    )

    for indice, titulo in enumerate(
        alternativas,
        start=1
    ):
        claves = palabras(titulo)

        coincidencias = len(
            claves & evidencias
        )

        tema_directo = bool(
            claves & palabras_tema
        )

        riesgos = []

        if len(titulo) > 75:
            riesgos.append(
                'Largo: revisar legibilidad y claridad'
            )

        if coincidencias == 0:
            riesgos.append(
                'Ninguna palabra relevante coincide '
                'con el tema o guion'
            )

        elif not tema_directo:
            riesgos.append(
                'Comprobar que el titulo '
                'identifica bien el tema'
            )

        titulo_norm = normalizar(titulo)

        if any(
            expresion in titulo_norm
            for expresion in GANCHOS_DUDOSOS
        ):
            riesgos.append(
                'Posible afirmacion sensacionalista'
            )

        # Comprobar cifras no presentes
        # literalmente en el guion.

        cifras = re.findall(
            r'\b\d+(?:[.,]\d+)?\b',
            titulo
        )

        if any(
            numero not in str(tema) + ' ' + guion
            for numero in cifras
        ):
            riesgos.append(
                'Revisar cifra que no aparece '
                'literalmente en el guion'
            )

        if riesgos:
            avisos.extend(
                f'Opcion {indice}: {advertencia}'
                for advertencia in riesgos
            )

        revisiones.append({
            'opcion': indice,
            'titulo': titulo,
            'caracteres': len(titulo),
            'palabras_relevantes_presentes_en_el_guion': coincidencias,
            'menciona_palabra_del_tema': tema_directo,
            'observaciones': riesgos,
            'miniatura': MINIATURAS[indice - 1].name,
            'tamano_miniatura_bytes': tamaños[indice - 1],
        })

    # ======================================
    # DETECTAR PORTADAS PARECIDAS
    # ======================================

    similitud = []

    for a in range(3):
        for b in range(a + 1, 3):

            resta = ImageChops.difference(
                imagenes_reducidas[a],
                imagenes_reducidas[b]
            )

            diferencia = sum(
                ImageStat.Stat(resta).mean
            ) / 3

            similitud.append({
                'opciones': [a + 1, b + 1],
                'diferencia_media_pixel': round(
                    diferencia,
                    1
                )
            })

            if diferencia < 5:
                avisos.append(
                    f'Las portadas {a + 1} '
                    f'y {b + 1} son casi identicas'
                )

    # ======================================
    # CREAR COMPARATIVA
    # ======================================

    pintar_comparativa(
        alternativas
    )

    # ======================================
    # GENERAR INFORME
    # ======================================

    reporte = {
        'fecha_utc': datetime.now(
            timezone.utc
        ).isoformat(),

        'canal': 'dato_nebular',

        'tema_id': tema['id'],

        'tema': tema['tema'],

        'privacidad_prevista': 'private',

        'revision_manual_obligatoria': True,

        'titulo_y_miniatura_no_modificados': True,

        'comparativa': COMPARATIVA.name,

        'opciones': revisiones,

        'diferencias_visuales': similitud,

        'avisos': avisos,

        'nota': (
            'Las coincidencias de palabras NO '
            'demuestran rigor cientifico '
            'ni predicen CTR.'
        ),
    }

    INFORME.write_text(
        json.dumps(
            reporte,
            ensure_ascii=False,
            indent=2
        ) + '\n',
        encoding='utf-8'
    )

    # ======================================
    # PREPARAR GUIA DE PUBLICACION
    # ======================================

    lineas = [
        'DATO NEBULAR — FASE 11 · PAQUETE DE PUBLICACION',
        '',
        f'TEMA: {tema["tema"]}',
        '',
        'ANTES DE HACER PUBLICO EL DOCUMENTAL:',
        '1. Ver el video entero y contrastar datos e imagenes.',
        '2. Abrir comparativa_portadas_fase11.jpg; leer las tres miniaturas en tamano pequeno.',
        '3. Elegir titulo y miniatura que cumplan lo que promete el video.',
        '4. Revisar descripcion, capitulos y atribuciones.',
        '5. En YouTube Studio > Editor, anadir pantalla final (video relacionado y suscripcion).',
        '6. Incluir tarjetas solo cuando el destino sea un video realmente publicado y relacionado.',
        '7. Mantenerlo PRIVADO hasta completar esta revision.',
        '8. Si tienes A/B testing habilitado, probar los titulos o miniaturas tras hacerlo publico.',
        '',
        'TITULOS PROPUESTOS:',
    ]

    for opcion in revisiones:
        lineas.append(
            f'{opcion["opcion"]}. {opcion["titulo"]}'
        )

    lineas.extend([
        '',
        'AVISOS EDITORIALES:'
    ])

    lineas.extend(
        '- ' + aviso
        for aviso in avisos
    )

    if not avisos:
        lineas.append(
            '- Sin avisos detectados por las reglas automáticas.'
        )

    lineas.extend([
        '',
        'ENLAZAR CONTENIDO RELACIONADO:',
        '- Shorts: desde YouTube Studio, establecer un video relacionado cuando exista uno publico y pertinente.',
        '- Documentales: utilizar pantallas finales y listas de reproduccion tematicas.',
        '- No enlazar videos privados ni inventar URLs.',
        '',
        'RECUERDA: esta auditoria no sustituye tu criterio ni mide retencion/CTR.',
    ])

    REVISION.write_text(
        '\n'.join(lineas) + '\n',
        encoding='utf-8'
    )

    # ======================================
    # RESULTADO
    # ======================================

    print(
        f'Comparativa creada: {COMPARATIVA}',
        flush=True
    )

    print(
        f'Avisos editoriales: {len(avisos)}',
        flush=True
    )

    print(
        'Presentacion validada; se conserva '
        'subida exclusivamente PRIVADA.',
        flush=True
    )


if __name__ == '__main__':
    main()
