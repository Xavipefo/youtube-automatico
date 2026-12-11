# ARCHIVO COMPLETO: generar_guion_largo.py
# Dato Nebular: generador de documentales con ampliacion de secciones cortas.

"""Generador de documentales de Dato Nebular.

Fase 8: narrativa científica optimizada.
Nueve secciones: apertura, siete capítulos y conclusión.

Mantiene compatibilidad con:
- generar_voz_larga.py
- auditar_guion_largo_nebular.py
- generar_imagenes_largas.py
- generar_video_largo.py
- subir_youtube_largo.py

La respuesta de llama-cli se obtiene mediante -o.
Nunca se utiliza stdout como narración.
"""

import json
import os
import random
import re
import subprocess
import tempfile

from datetime import datetime, timezone
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
TEMAS = RAIZ / 'canales/dato_nebular/temas_largos.json'
HISTORIAL = RAIZ / 'canales/dato_nebular/historial_largos.json'
TRABAJO = RAIZ / 'videos_largos/trabajo'
MODELO = RAIZ / 'modelo.gguf'
LLAMA = RAIZ / 'llama.cpp/build/bin/llama-cli'

RANGOS = {
    'apertura': (80, 145, 72, 155, 132),
    'capitulo': (235, 275, 225, 290, 255),
    'cierre': (85, 145, 72, 155, 128)
}

MAX_INTENTOS = 3
MIN_TOTAL = 1720
MAX_TOTAL = 2200

MARCADOR = 'FIN_CONSIGNA_DATO_NEBULAR_9F31'

CTA = (
    'Si quieres más ciencia, suscríbete a Dato Nebular, '
    'dale a Me gusta y comparte el vídeo.'
)


def leer_json(ruta, defecto=None):
    if not ruta.is_file():
        if defecto is not None:
            return defecto
        raise FileNotFoundError(f'No existe: {ruta}')

    return json.loads(
        ruta.read_text(encoding='utf-8')
    )


def guardar_json(ruta, datos):
    temporal = ruta.with_name(ruta.name + '.tmp')

    temporal.write_text(
        json.dumps(
            datos,
            indent=2,
            ensure_ascii=False
        ) + '\n',
        encoding='utf-8'
    )

    os.replace(temporal, ruta)


def contar(texto):
    return len(texto.split())


def limpiar(texto):
    texto = re.sub(
        '\\x1b\\[[0-9;]*[A-Za-z]',
        '',
        str(texto)
    )

    texto = texto.replace('\r', '\n')

    if MARCADOR in texto:
        texto = texto.rsplit(MARCADOR, 1)[-1]

    texto = texto.replace(
        '<<<FIN_INSTRUCCIONES_DATO_NEBULAR>>>',
        ' '
    )

    texto = re.sub(
        '<\\|[^\\r\\n<>]{1,100}\\|>',
        '',
        texto
    )

    texto = re.sub(
        '(?i)</?(?:s|im_start|im_end|assistant|user|system|final|answer|text|p|br)\\s*/?>',
        ' ',
        texto
    )

    texto = re.sub(
        '(?is)<think\\s*>.*?</think\\s*>',
        ' ',
        texto
    )

    if re.search('(?i)</think\\s*>', texto):
        texto = re.split(
            '(?i)</think\\s*>',
            texto
        )[-1]

    if re.search('(?i)<think\\s*>', texto):
        raise ValueError(
            'Qwen devolvió razonamiento sin cerrar.'
        )

    patron_logs = re.compile(
        '(?i)^\\s*(?:'
        'llama_[\\w.-]+\\s*[:=]|'
        'llama\\s+build\\s*[:=]|'
        'prompt eval|eval time|total time|'
        'sample time|load time|'
        'main\\s*[:=]|'
        'ggml_[\\w.-]+\\s*[:=]|'
        'system_info\\s*[:=]|'
        '\\[\\s*end of text\\s*\\])'
    )

    lineas = []

    for linea in texto.splitlines():
        if patron_logs.search(linea):
            continue

        lineas.append(linea)

    texto = '\n'.join(lineas)

    texto = re.sub(
        '(?im)^\\s*(?:assistant|system|user)\\s*:?\\s*$',
        '',
        texto
    )

    texto = texto.strip()

    coincidencia = re.fullmatch(
        '(?s)```(?:text|plaintext)?\\s*\\n(.*?)\\n```',
        texto
    )

    if coincidencia:
        texto = coincidencia.group(1).strip()

    texto = re.sub(
        '(?im)^\\s*(?:Apertura|Conclusi[oó]n|Narraci[oó]n|Cap[ií]tulo\\s*\\d+|Texto final)\\s*:\\s*',
        '',
        texto
    )

    return re.sub(
        '\\s+',
        ' ',
        texto
    ).strip()


def extraer_respuesta_del_registro(registro):
    bloques = re.split(
        '(?m)^Assistant:[ \\t]*$',
        registro
    )

    if len(bloques) < 2:
        raise ValueError(
            'llama-cli no guardó una respuesta Assistant válida.'
        )

    respuesta = bloques[-1].strip()

    respuesta = re.sub(
        '(?is)\\[Start thinking\\].*?\\[End thinking\\]',
        ' ',
        respuesta
    )

    if re.search(
        '(?i)\\[(?:Start|End) thinking\\]',
        respuesta
    ):
        raise ValueError(
            'Bloque de razonamiento incompleto.'
        )

    return respuesta


def consultar_qwen(
    prompt,
    max_tokens=680,
    temperatura=0.65
):
    if not LLAMA.is_file() or not MODELO.is_file():
        raise FileNotFoundError(
            'Falta llama-cli o modelo.gguf'
        )

    entrada = (
        '/no_think\n'
        + prompt
        + '\n\n'
        + MARCADOR
        + '\n'
    )

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    with tempfile.TemporaryDirectory(
        prefix='respuesta_qwen_',
        dir=TRABAJO
    ) as temporal:

        salida = Path(temporal) / 'conversacion.txt'

        comando = [
            str(LLAMA),
            '-m',
            str(MODELO),
            '-p',
            entrada,
            '-n',
            str(max_tokens),
            '-c',
            '8192',
            '--temp',
            str(temperatura),
            '--no-display-prompt',
            '--simple-io',
            '--no-show-timings',
            '--log-disable',
            '--single-turn',
            '-o',
            str(salida)
        ]

        resultado = subprocess.run(
            comando,
            cwd=RAIZ,
            text=True,
            capture_output=True,
            timeout=300,
            check=False
        )

        if resultado.returncode != 0:
            raise RuntimeError(
                'Qwen3 falló: '
                + resultado.stderr[-900:]
            )

        if not salida.is_file() or not salida.stat().st_size:
            raise RuntimeError(
                'llama-cli no creó el archivo de respuesta.'
            )

        texto_crudo = extraer_respuesta_del_registro(
            salida.read_text(
                encoding='utf-8',
                errors='replace'
            )
        )

    texto = limpiar(texto_crudo)

    if not texto:
        raise ValueError(
            'Qwen3 devolvió una respuesta vacía.'
        )

    return texto


def dividir_frases(texto):
    return [
        frase.strip()
        for frase in re.split(
            '(?<=[.!?…])\\s+',
            texto.strip()
        )
        if frase.strip()
    ]


def resumen_etiquetas(texto):
    etiquetas = re.findall(
        '<[^<>\\n]{0,90}>',
        texto
    )

    restos = []

    for simbolo in ('<', '>', '{', '}'):
        if simbolo in texto and not etiquetas:
            posicion = texto.find(simbolo)

            restos.append(
                repr(
                    texto[
                        max(0, posicion - 35):
                        posicion + 45
                    ]
                )
            )

    return (
        ', '.join(
            repr(x)
            for x in etiquetas[:4]
        )
        or '; '.join(restos[:2])
    )


def comprobar_formato(texto, nombre):
    if not texto:
        raise ValueError(
            f'{nombre}: sin narración.'
        )

    etiquetas = re.findall(
        '<[^<>\\n]{0,90}>',
        texto
    )

    hay_plantilla = re.search(
        '(?i)(?:\\{\\{|\\}\\}|\\{%|%\\}|```|<\\||\\|>)',
        texto
    )

    if (
        etiquetas
        or hay_plantilla
        or '{' in texto
        or '}' in texto
    ):
        detalle = resumen_etiquetas(texto)

        raise ValueError(
            f'{nombre}: etiquetas internas detectadas '
            f'[{detalle}].'
        )

    patron = (
        '(?i)(?:'
        'como modelo de lenguaje|'
        'loading model|'
        'tokens predicted|'
        'escribe unicamente la narracion|'
        'devuelve solamente la voz narrable|'
        'objetivo:\\s*entre|'
        'contexto de secciones anteriores|'
        'fin_consigna_dato_nebular|'
        'escribe solo la voz de la seccion|'
        'extension solicitada|'
        'no copies el prompt|'
        'contexto anterior)'
    )

    if re.search(patron, texto):
        raise ValueError(
            f'{nombre}: instrucciones mezcladas '
            'con la narración.'
        )

    if re.search(
        '(?:^|\\s)(?:#|\\*|•)\\s',
        texto
    ):
        raise ValueError(
            f'{nombre}: formato Markdown no permitido.'
        )

    if len(dividir_frases(texto)) < 3:
        raise ValueError(
            f'{nombre}: menos de tres frases completas.'
        )

    if not re.search(
        '[.!?…]["»]?\\s*$',
        texto
    ):
        raise ValueError(
            f'{nombre}: termina con una frase incompleta.'
        )


def seleccionar_frases(
    texto,
    minimo,
    maximo,
    meta
):
    oraciones = dividir_frases(texto)
    salida = []
    actual = 0

    for frase in oraciones:
        n = contar(frase)

        if actual + n > maximo:
            break

        if salida and actual >= meta and actual >= minimo:
            break

        salida.append(frase)
        actual += n

        if actual >= meta and actual >= minimo:
            break

    if actual < minimo:
        raise ValueError(
            'No hay suficientes frases completas '
            f'para recortar ({actual}/{minimo}).'
        )

    return ' '.join(salida)


def asegurar_cta(texto):
    t = texto.casefold()

    tiene_sub = (
        'suscrib' in t
        or 'suscríb' in t
    )

    tiene_like = (
        'me gusta' in t
        or 'like' in t
    )

    tiene_compartir = 'compart' in t

    if (
        tiene_sub
        and tiene_like
        and tiene_compartir
    ):
        return texto

    return texto.rstrip() + ' ' + CTA


def ajustar_texto(texto, titulo, tipo):
    (
        objetivo_min,
        objetivo_max,
        admitido_min,
        admitido_max,
        meta
    ) = RANGOS[tipo]

    comprobar_formato(texto, titulo)

    inicial = contar(texto)

    if tipo == 'cierre':
        texto = asegurar_cta(texto)

    if contar(texto) > admitido_max:

        if tipo == 'cierre':
            oraciones = dividir_frases(texto)

            sin_cta = [
                frase
                for frase in oraciones
                if not any(
                    palabra in frase.casefold()
                    for palabra in (
                        'suscrib',
                        'suscríb',
                        'me gusta',
                        'like',
                        'compart'
                    )
                )
            ]

            cuerpo = ' '.join(sin_cta)

            presupuesto = meta - contar(CTA)

            texto = (
                seleccionar_frases(
                    cuerpo,
                    max(
                        42,
                        admitido_min - contar(CTA)
                    ),
                    max(
                        50,
                        admitido_max - contar(CTA)
                    ),
                    presupuesto
                )
                + ' '
                + CTA
            )

        else:
            texto = seleccionar_frases(
                texto,
                admitido_min,
                admitido_max,
                meta
            )

        print(
            f'{titulo}: ajustado de {inicial} '
            f'a {contar(texto)} palabras.',
            flush=True
        )

    numero = contar(texto)

    if not admitido_min <= numero <= admitido_max:
        raise ValueError(
            f'{titulo}: {numero} palabras. '
            f'Rango admitido: {admitido_min}-{admitido_max}.'
        )

    comprobar_formato(texto, titulo)

    if tipo == 'cierre':
        t = texto.casefold()

        if not (
            (
                'suscrib' in t
                or 'suscríb' in t
            )
            and (
                'me gusta' in t
                or 'like' in t
            )
            and 'compart' in t
        ):
            raise ValueError(
                'La conclusión ha perdido '
                'la llamada a la acción.'
            )

    return texto


def elegir_tema():
    temas = leer_json(TEMAS)
    historial = leer_json(HISTORIAL, [])

    if not isinstance(temas, list) or not temas:
        raise ValueError(
            'temas_largos.json debe contener una lista de temas.'
        )

    if not isinstance(historial, list):
        raise ValueError(
            'historial_largos.json debe ser una lista.'
        )

    usados = {
        item
        if isinstance(item, str)
        else item.get('id')
        for item in historial
        if isinstance(item, (str, dict))
    }

    disponibles = [
        tema
        for tema in temas
        if (
            isinstance(tema, dict)
            and tema.get('id') not in usados
        )
    ]

    if not disponibles:
        raise RuntimeError(
            'No quedan temas nuevos de documentales.'
        )

    solicitado = os.environ.get("DN_TEMA_LARGO", "").strip()
    if solicitado:
        coincidencias = [x for x in disponibles if x.get("id") == solicitado]
        if len(coincidencias) != 1:
            raise RuntimeError(
                "El documental solicitado no existe, está reservado o ya fue generado: "
                + solicitado
            )
        tema = coincidencias[0]
    else:
        # CE-90: prioridad determinista de la cola de documentales.
        from cola_editorial import leer_cola, elegir
        if leer_cola("dato_nebular", "largo") is not None:
            tema = elegir("dato_nebular", "largo", temas, historial)
        else:
            tema = random.choice(disponibles)

    if (
        not isinstance(tema.get('tema'), str)
        or not tema['tema'].strip()
        or not isinstance(
            tema.get('capitulos'),
            list
        )
        or len(tema['capitulos']) != 7
    ):
        raise ValueError(
            'El tema no contiene los siete capítulos.'
        )

    return tema


def titulo_capitulo(item, indice):
    if isinstance(item, str) and item.strip():
        return item.strip()

    if isinstance(item, dict):
        for campo in ('titulo', 'tema', 'nombre'):
            if (
                isinstance(item.get(campo), str)
                and item[campo].strip()
            ):
                return item[campo].strip()

    raise ValueError(
        f'Capítulo {indice} mal configurado.'
    )


def prompt_seccion(
    tema,
    nombre,
    tipo,
    previos,
    intento
):
    minimo, maximo, _, _, _ = RANGOS[tipo]

    capitulos = [
        titulo_capitulo(item, indice)
        for indice, item in enumerate(
            tema['capitulos'],
            start=1
        )
    ]

    titulos = [
        'Apertura'
    ] + capitulos + [
        'Conclusión'
    ]

    try:
        posicion = titulos.index(nombre)
    except ValueError:
        posicion = (
            0
            if tipo == 'apertura'
            else (
                8
                if tipo == 'cierre'
                else 1
            )
        )

    mapa = ' | '.join(
        f'{numero + 1}. {titulo}'
        for numero, titulo in enumerate(capitulos)
    )

    anterior = (
        'Ninguno; esta es la primera sección.'
    )

    if previos:
        partes = []

        if len(previos) >= 2:
            partes.append(
                'Sección anterior a la última: '
                + previos[-2][-380:]
            )

        partes.append(
            'Sección inmediata anterior: '
            + previos[-1][-600:]
        )

        anterior = ' '.join(partes)

    if tipo == 'apertura':
        objetivo = (
            "Inicia DIRECTAMENTE con un fenómeno científico concreto "
            "que pueda imaginarse o con un contraste verificable. "
            "En las dos primeras frases explica por qué importa. "
            "Formula la pregunta central sin aplazar artificialmente "
            "la respuesta; ofrece una primera pista real. "
            "Anuncia el recorrido con naturalidad, sin enumerar capítulos. "
            "No saludes, no pidas suscripciones ni uses la frase 'en este vídeo'. "
            "No empieces siempre con una pregunta."
        )

    elif tipo == 'capitulo':
        proximo = (
            titulos[posicion + 1]
            if posicion + 1 < 8
            else 'Conclusión'
        )

        objetivo = (
            f"Esta sección desarrolla ÚNICAMENTE: {nombre}. "
            "Comienza con el punto científico principal, "
            "sin repasar todo lo anterior. "
            "A continuación explica el mecanismo (causa y efecto), "
            "usa un ejemplo visual preciso y termina con una "
            "consecuencia que ayude a comprenderlo. "
            f"Si encaja, enlaza suavemente hacia '{proximo}', "
            "pero sin anunciar un capítulo nuevo ni prometer secretos. "
            "Distingue observaciones, modelos e hipótesis cuando proceda. "
            "No repitas definiciones de secciones anteriores."
        )

    else:
        objetivo = (
            "Resuelve con claridad la pregunta que dejó la apertura. "
            "Relaciona dos o tres ideas científicas que se hayan explicado, "
            "sin enumerar todos los capítulos ni añadir datos nuevos. "
            "Cierra con una consecuencia memorable pero comprobable. "
            "Integra naturalmente UNA invitación breve a suscribirse "
            "a Dato Nebular, dar Me gusta y compartir. "
            "No añadas preguntas artificiales ni una segunda despedida."
        )

    aviso = (
        'La propuesta anterior no superó el control: '
        'cambia la redacción, respeta la extensión '
        'y termina con una frase completa. '
        if intento > 1
        else ''
    )

    return (
        'Eres un divulgador científico y guionista '
        'de documentales en español de España. '
        'Escribe EXCLUSIVAMENTE la narración de una sección, '
        'con ritmo humano, claridad y precisión. '
        'Tema general: '
        + str(tema['tema'])
        + '. Enfoque concreto: '
        + str(tema.get('enfoque', ''))
        + '. Mapa editorial de los siete capítulos: '
        + mapa
        + '. Sección que debes escribir ahora: '
        + nombre
        + '. Misión narrativa: '
        + objetivo
        + ' CONTINUIDAD: '
        + anterior
        + ' Escribe entre '
        + str(minimo)
        + ' y '
        + str(maximo)
        + ' palabras. Cada tres o cuatro frases debe aparecer '
        'un concepto, ejemplo o consecuencia nueva; evita relleno, '
        'analogías dudosas y frases repetidas. '
        'Usa oraciones variadas, comprensibles al escucharlas. '
        'En ciencia: no inventes estudios, datos exactos, '
        'fechas ni fuentes. Cuando haya incertidumbre, '
        'dilo con naturalidad. '
        'No expreses opiniones como si fueran resultados científicos. '
        'No incluyas encabezados, numeración, marcas de tiempo, '
        'acotaciones de edición, emojis, Markdown, etiquetas ni notas. '
        'No copies el mapa, la continuidad ni estas instrucciones. '
        'Devuelve solo un párrafo de texto oral en español. '
        + aviso
    )


# =========================================================
# NUEVO: AMPLIAR UN CAPÍTULO VÁLIDO PERO DEMASIADO CORTO
# =========================================================

def filtrar_ampliacion_nueva(acumulado, extra):
    """Conservar solo oraciones nuevas completas, sin repetir el capítulo."""
    def clave(frase):
        return re.sub(r"\W+", " ", frase.casefold()).strip()
    vistas = {clave(f) for f in dividir_frases(acumulado)}
    nuevas = []
    for frase in dividir_frases(extra):
        k = clave(frase)
        if not k or k in vistas:
            continue
        if not re.search(r'[.!?…]["»]?\s*$', frase):
            raise ValueError("Ampliación sin frases completas")
        vistas.add(k)
        nuevas.append(frase)
    if not nuevas or contar(" ".join(nuevas)) < 14:
        raise ValueError("La ampliación no aporta suficiente texto nuevo")
    return " ".join(nuevas)


def completar_seccion_corta(
    tema,
    titulo,
    tipo,
    texto
):
    """
    Amplía una sección válida sin regenerarla desde cero.

    Mantiene los límites originales de extensión y rechaza
    continuaciones incompletas, etiquetas y repeticiones.
    """

    minimo = RANGOS[tipo][2]
    maximo = RANGOS[tipo][3]
    meta = RANGOS[tipo][4]

    comprobar_formato(texto, titulo)

    if contar(texto) >= minimo:
        return ajustar_texto(
            texto,
            titulo,
            tipo
        )

    if contar(texto) < max(
        45,
        minimo // 2
    ):
        raise ValueError(
            f'{titulo}: texto inicial demasiado corto '
            f'para ampliar ({contar(texto)} palabras).'
        )

    faltas = []
    acumulado = texto.strip()

    for vuelta in range(1, 6):
        deficit = max(
            0,
            minimo - contar(acumulado)
        )

        if deficit == 0:
            break

        nuevas = min(
            maximo - contar(acumulado) - 7,
            max(
                35,
                min(
                    100,
                    meta - contar(acumulado) + 10
                )
            )
        )

        if nuevas < 12:
            break

        contexto = ' '.join(dividir_frases(acumulado)[-3:])[-650:]

        consigna = (
            "Eres un guionista científico en español de España. "
            "Tu tarea es AÑADIR una continuación NUEVA a una sección "
            "de un documental de Dato Nebular, no reescribirla. "
            f"Tema: {tema['tema']}. "
            f"Capítulo: {titulo}. "
            "FINAL YA ESCRITO (solo contexto, no copiar ni reformular): «"
            + contexto
            + "». Escribe exclusivamente entre "
            + str(max(25, nuevas - 15))
            + " y "
            + str(nuevas)
            + " palabras NUEVAS que prosigan la última frase. "
            "Aporta una consecuencia, explicación causal o ejemplo distinto de los anteriores. Cada oración debe aportar información autónoma nueva. "
            "Mantén el rigor científico y la relación directa con el capítulo. "
            "No introduzcas datos numéricos, estudios o descubrimientos "
            "que no puedas verificar; no añadas relleno. "
            "NO repitas ninguna frase anterior. "
            "No hagas introducción, no escribas título, etiquetas ni notas. "
            "Termina en un punto final. "
            "Devuelve SOLO la continuación narrable, sin prefacios."
        )

        try:
            extra = consultar_qwen(
                consigna,
                max_tokens=max(
                    150,
                    min(340, nuevas * 3)
                ),
                temperatura=0.55
            ).strip()

            if (
                len(dividir_frases(extra)) < 2
                or not re.search(
                    '[.!?…]["»]?\\s*$',
                    extra
                )
            ):
                raise ValueError(
                    'Ampliación sin frases completas'
                )

            if (
                re.search(
                    '<[^<>\\n]{0,90}>|```|<\\||\\|>|\\{\\{|\\}\\}',
                    extra
                )
                or re.search(
                    '(?i)\\b(?:loading model|como modelo de lenguaje)\\b',
                    extra
                )
            ):
                raise ValueError(
                    'La ampliación contiene etiquetas '
                    'o instrucciones'
                )

            if len(extra.split()) < 14:
                raise ValueError(
                    'La ampliación es demasiado breve'
                )

            extra = filtrar_ampliacion_nueva(acumulado, extra)

            combinado = acumulado + ' ' + extra

            if contar(combinado) > maximo:
                combinado = seleccionar_frases(
                    combinado,
                    minimo,
                    maximo,
                    meta
                )

            comprobar_formato(
                combinado,
                titulo
            )

            acumulado = combinado

            print(
                f'{titulo}: ampliación {vuelta}/5 -> '
                f'{contar(acumulado)} palabras '
                f'(mínimo {minimo}).',
                flush=True
            )

            if contar(acumulado) >= minimo:
                return ajustar_texto(
                    acumulado,
                    titulo,
                    tipo
                )

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:
            faltas.append(
                str(error)[:160]
            )

            print(
                f'{titulo}: ampliación {vuelta}/5 '
                f'no válida: {str(error)[:160]}',
                flush=True
            )

    raise ValueError(
        f'{titulo}: insuficiente tras ampliar '
        f'({contar(acumulado)}/{minimo} palabras). '
        + '; '.join(faltas)[-350:]
    )


# =========================================================
# GENERAR Y VALIDAR CADA SECCIÓN
# =========================================================

def generar_seccion(
    tema,
    titulo,
    tipo,
    textos_anteriores
):
    errores = []

    for intento in range(
        1,
        MAX_INTENTOS + 1
    ):
        texto = ''

        try:
            texto = consultar_qwen(
                prompt_seccion(
                    tema,
                    titulo,
                    tipo,
                    textos_anteriores,
                    intento
                ),
                max_tokens=(
                    370
                    if tipo != 'capitulo'
                    else 760
                ),
                temperatura=(
                    0.56
                    + 0.05 * (intento - 1)
                )
            )

            inicial = contar(texto)

            if contar(texto) < RANGOS[tipo][2]:
                texto = completar_seccion_corta(
                    tema,
                    titulo,
                    tipo,
                    texto
                )
            else:
                texto = ajustar_texto(
                    texto,
                    titulo,
                    tipo
                )

            print(
                f'{titulo}: {contar(texto)} palabras '
                f'(original {inicial}; intento {intento})',
                flush=True
            )

            return texto

        except (
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired
        ) as error:

            mensaje = str(error)
            errores.append(mensaje)

            print(
                f'{titulo}, intento {intento}/{MAX_INTENTOS}, '
                f'rechazado: {mensaje}',
                flush=True
            )

            TRABAJO.mkdir(
                parents=True,
                exist_ok=True
            )

            ruta = (
                TRABAJO
                / 'diagnostico_guion.json'
            )

            previo = leer_json(ruta, {})

            if not isinstance(previo, dict):
                previo = {}

            previo.setdefault(
                'rechazos',
                []
            ).append({
                'seccion': titulo,
                'intento': intento,
                'motivo': mensaje,
                'muestra_texto': (
                    texto[:700]
                    if texto
                    else ''
                )
            })

            guardar_json(
                ruta,
                previo
            )

    raise RuntimeError(
        'No se consiguió una sección válida: '
        f'{titulo}. Motivos: '
        + '; '.join(errores)[-300:]
    )


# =========================================================
# GENERAR DOCUMENTAL COMPLETO
# =========================================================

def generar_documental(tema):
    secciones = []
    previos = []

    apartados = [
        ('apertura', 'Apertura')
    ]

    apartados.extend(
        (
            'capitulo',
            titulo_capitulo(item, indice)
        )
        for indice, item in enumerate(
            tema['capitulos'],
            start=1
        )
    )

    apartados.append(
        ('cierre', 'Conclusión')
    )

    total = 0

    for indice, (tipo, titulo) in enumerate(apartados):
        texto = generar_seccion(
            tema,
            titulo,
            tipo,
            previos
        )

        n = contar(texto)

        secciones.append({
            'indice': indice,
            'tipo': tipo,
            'titulo': titulo,
            'texto': texto,
            'palabras': n,
            'palabra_inicial': total,
            'palabra_final': total + n
        })

        total += n
        previos.append(texto)

    if not MIN_TOTAL <= total <= MAX_TOTAL:
        raise RuntimeError(
            f'Guion completo de {total} palabras '
            f'fuera del margen {MIN_TOTAL}-{MAX_TOTAL}.'
        )

    TRABAJO.mkdir(
        parents=True,
        exist_ok=True
    )

    guion = '\n\n'.join(
        seccion['texto']
        for seccion in secciones
    ) + '\n'

    (
        TRABAJO / 'guion.txt'
    ).write_text(
        guion,
        encoding='utf-8'
    )

    guardar_json(
        TRABAJO / 'capitulos.json',
        secciones
    )

    guardar_json(
        TRABAJO / 'tema.json',
        tema
    )

    guardar_json(
        TRABAJO / 'control_calidad.json',
        {
            'canal': 'dato_nebular',
            'tema_id': tema['id'],
            'palabras': total,
            'secciones': 9,
            'duracion_pendiente_piper': True,
            'revision_cientifica_manual_obligatoria': True,
            'creado_utc': datetime.now(
                timezone.utc
            ).isoformat(),
            'estado': 'guion_generado_pendiente_voz'
        }
    )

    print(
        f'GUION COMPLETO: {total} palabras '
        'en 9 secciones',
        flush=True
    )

    return secciones


def main():
    print(
        'Generador de documentales largos: '
        'Dato Nebular — Fase 8',
        flush=True
    )

    tema = elegir_tema()

    print(
        'Tema seleccionado:',
        tema['tema'],
        flush=True
    )

    generar_documental(tema)


if __name__ == '__main__':
    main()
