#!/usr/bin/env python3
# AB-34.5 — Títulos y miniaturas específicos, sin servicios de pago.
# SOLO Alerta Binaria. Se ejecuta DESPUÉS de generar_presentacion.py.

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from generar_presentacion import ab_miniatura, ab_reglas

RAIZ = Path(__file__).resolve().parent
TEMA = RAIZ / 'guiones/tema_actual.txt'
TITULO = RAIZ / 'guiones/titulo.txt'
MINIATURA = RAIZ / 'videos/miniatura.jpg'
INFORME = RAIZ / 'videos/informe_miniatura_alerta.json'


def limpiar(texto):
    return re.sub(r'\s+', ' ', texto).strip()


def concepto_y_titulo(tema):
    """
    Devuelve un título vinculado al tema
    y su concepto específico.
    """

    tema = limpiar(tema)

    # AB-78: error comprobado en la miniatura de falsa asistencia:
    # el texto anterior acababa en «EN» y no explicaba el riesgo.
    normalizado=tema.casefold()
    if ("asistencia técnica" in normalizado or "soporte técnico" in normalizado) and (
        "llamada" in normalizado or "teléfono" in normalizado
    ):
        return tema, "SOPORTE FALSO", "NO DES ACCESO REMOTO"

    # Cada regla conserva el asunto concreto
    # del tema seleccionado.

    reglas = [
        (
            r'^Cómo detectar riesgos relacionados con (.+)$',
            lambda x: f'{x}: riesgos que debes conocer',
            'RIESGOS Y SEÑALES'
        ),
        (
            r'^Tres señales de alerta en (.+)$',
            lambda x: f'{x}: señales de alerta que debes revisar',
            'SEÑALES DE ALERTA'
        ),
        (
            r'^Errores frecuentes al utilizar (.+)$',
            lambda x: f'{x}: errores frecuentes que debes evitar',
            'EVITA ESTOS ERRORES'
        ),
        (
            r'^Mitos y realidades sobre (.+)$',
            lambda x: f'{x}: mitos y realidades',
            'MITOS Y REALIDADES'
        ),
        (
            r'^Cómo reconocer intentos de suplantación mediante (.+)$',
            lambda x: f'Cómo detectar suplantaciones mediante {x}',
            'EVITA LA SUPLANTACIÓN'
        ),
        (
            r'^Consejos para principiantes sobre (.+)$',
            lambda x: f'{x}: consejos para empezar de forma segura',
            'CONSEJOS DE SEGURIDAD'
        ),
        (
            r'^Qué información privada puede exponerse con (.+)$',
            lambda x: f'{x}: qué información privada podrías exponer',
            'CUIDA TUS DATOS'
        ),
        (
            r'^Cómo revisar la configuración de seguridad de (.+)$',
            lambda x: f'{x}: qué opciones de seguridad revisar',
            'REVISA LA SEGURIDAD'
        ),
        (
            r'^Qué hacer después de un incidente con (.+)$',
            lambda x: f'{x}: qué hacer después de un incidente',
            'QUÉ HACER AHORA'
        ),
        (
            r'^Cómo explicar los riesgos de (.+) a tu familia$',
            lambda x: f'{x}: cómo explicar los riesgos en casa',
            'EXPLICA LOS RIESGOS'
        ),
        (
            r'^Qué prácticas conviene evitar al utilizar (.+)$',
            lambda x: f'{x}: prácticas que conviene evitar',
            'EVITA ESTOS RIESGOS'
        ),
        (
            r'^Señales de que alguien está abusando de (.+)$',
            lambda x: f'{x}: señales de posible abuso',
            'DETECTA LAS SEÑALES'
        ),
        (
            r'^Cómo reducir el riesgo de estafas con (.+)$',
            lambda x: f'{x}: cómo reducir el riesgo de estafas',
            'PROTÉGETE DE ESTAFAS'
        ),
        (
            r'^Qué revisar cada mes para usar (.+) con seguridad$',
            lambda x: f'{x}: qué revisar cada mes por seguridad',
            'REVISA TU SEGURIDAD'
        ),
        (
            r'^Qué hacer si sospechas un fraude con (.+)$',
            lambda x: f'¿Sospechas un fraude con {x}? Qué hacer',
            'QUÉ HACER SI HAY FRAUDE'
        ),
        (
            r'^Cómo proteger tus datos al usar (.+)$',
            lambda x: f'{x}: cómo proteger tus datos',
            'PROTEGE TUS DATOS'
        ),
        (
            r'^Qué comprobar antes de confiar en (.+)$',
            lambda x: f'{x}: qué comprobar antes de confiar',
            'VERIFICA ANTES'
        ),
        (
            r'^Cómo verificar que (.+) sea legítimo$',
            lambda x: f'{x}: cómo comprobar si es legítimo',
            'COMPRUEBA SU AUTENTICIDAD'
        ),
        (
            r'^Cómo distinguir un aviso auténtico de uno falso sobre (.+)$',
            lambda x: f'{x}: cómo distinguir avisos falsos',
            '¿AVISO REAL O FALSO?'
        ),
        (
            r'^Qué medidas preventivas tomar antes de (.+)$',
            lambda x: f'Antes de {x}: medidas de prevención',
            'PREVIENE LOS RIESGOS'
        ),
    ]

    for patron, construir, apoyo in reglas:

        coincidencia = re.fullmatch(
            patron,
            tema,
            flags=re.IGNORECASE
        )

        if coincidencia:

            concepto = limpiar(
                coincidencia.group(1)
            )

            titulo = limpiar(
                construir(concepto)
            )

            if 15 <= len(titulo) <= 100:

                return (
                    titulo[0].upper() + titulo[1:],
                    concepto,
                    apoyo
                )

            return tema, concepto, apoyo

    # Para temas redactados individualmente,
    # conservamos la pregunta original.

    concepto = re.sub(
        r'^(?:Cómo|Qué|Por qué|Señales de|Diferencias entre)\s+',
        '',
        tema,
        flags=re.IGNORECASE
    )

    concepto = re.sub(
        r'^(?:identificar|detectar|reconocer|revisar|proteger|'
        r'funciona|funcionan|es|son|hacer|usar|evitar|comprobar|'
        r'configurar|verificar|mejorar)\s+',
        '',
        concepto,
        flags=re.IGNORECASE
    )

    return (
        tema,
        limpiar(concepto),
        'CONSEJOS DE SEGURIDAD'
    )


def concepto_portada(concepto):

    concepto = limpiar(
        concepto
    ).strip(' .,:;¿?¡!')

    # Acortar solamente el texto grande
    # de la miniatura, nunca el título.

    palabras = concepto.split()

    while (
        len(' '.join(palabras)) > 46
        and len(palabras) > 2
    ):
        palabras.pop()

    etiqueta = ' '.join(
        palabras
    ).upper()

    return etiqueta or 'ALERTA DE SEGURIDAD'


def main():

    # ======================================
    # VERIFICAR ARCHIVOS
    # ======================================

    for ruta in (
        TEMA,
        TITULO,
        MINIATURA,
        INFORME
    ):

        if (
            not ruta.is_file()
            or ruta.stat().st_size == 0
        ):

            raise RuntimeError(
                f'AB-34.5: falta el archivo: {ruta}'
            )

    # ======================================
    # LEER INFORMACIÓN ACTUAL
    # ======================================

    tema = limpiar(
        TEMA.read_text(
            encoding='utf-8'
        )
    )

    titulo_anterior = limpiar(
        TITULO.read_text(
            encoding='utf-8'
        )
    )

    informe = json.loads(
        INFORME.read_text(
            encoding='utf-8'
        )
    )

    # ======================================
    # COMPROBAR CANAL Y TEMA
    # ======================================

    if informe.get('canal') != 'alerta_binaria':

        raise RuntimeError(
            'AB-34.5: informe de otro canal'
        )

    if (
        informe.get('tema') != tema
        or informe.get('titulo') != titulo_anterior
    ):

        raise RuntimeError(
            'AB-34.5: informe y archivos no coinciden'
        )

    # ======================================
    # OPTIMIZAR TÍTULO
    # ======================================

    titulo, concepto, apoyo = concepto_y_titulo(
        tema
    )

    if not 15 <= len(titulo) <= 100:

        raise RuntimeError(
            'AB-34.5: el título no cumple '
            'el límite de YouTube'
        )

    # ======================================
    # OPTIMIZAR MINIATURA
    # ======================================

    datos = ab_reglas(
        tema
    )

    datos['titulo'] = titulo

    datos['principal'] = concepto_portada(
        concepto
    )

    datos['apoyo'] = apoyo

    # Reutilizar el diseñador existente.
    # No afecta a Dato Nebular.

    ab_miniatura(
        datos
    )

    # ======================================
    # GUARDAR TÍTULO
    # ======================================

    TITULO.write_text(
        titulo + '\n',
        encoding='utf-8'
    )

    # ======================================
    # ACTUALIZAR INFORME
    # ======================================

    informe.update({
        'fase': 'AB-34.5',
        'titulo': titulo,
        'categoria': datos['categoria'],
        'miniatura_principal': datos['principal'],
        'miniatura_apoyo': datos['apoyo'],
        'icono': datos['icono'],
        'criterio': 'tema_especifico_ab_34_5',

        'optimizacion': {
            'titulo_anterior': titulo_anterior,
            'titulo_modificado': (
                titulo != titulo_anterior
            ),
            'actualizado_utc': datetime.now(
                timezone.utc
            ).isoformat(),
            'sin_api_de_pago': True
        }
    })

    INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2
        ) + '\n',
        encoding='utf-8'
    )

    # ======================================
    # RESULTADOS
    # ======================================

    print(
        'AB-34.5 completada:'
    )

    print(
        'Tema:',
        tema
    )

    print(
        'Título definitivo:',
        titulo
    )

    print(
        'Texto principal de miniatura:',
        datos['principal']
    )


if __name__ == '__main__':
    main()
