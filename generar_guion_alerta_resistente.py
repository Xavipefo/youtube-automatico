#!/usr/bin/env python3

# =====================================================
# AB-35 - GENERADOR RESISTENTE DE GUIONES
# Canal: Alerta Binaria
#
# OBJETIVOS:
# - Recuperar guiones demasiado largos.
# - No cortar frases por la mitad.
# - Conservar las medidas de protección.
# - Mantener la auditoría editorial.
# - No utilizar APIs de pago.
# - No modificar Dato Nebular.
# =====================================================

import argparse
import itertools
import re

import generar_guion_local as original

from revisar_guion_alerta import revisar


# =====================================================
# CONSERVAR GENERADOR ORIGINAL
# =====================================================

GENERAR_ORIGINAL = original.generar


# =====================================================
# DIVIDIR TEXTO EN FRASES COMPLETAS
# =====================================================

def dividir_frases(texto):

    return [
        frase.strip()
        for frase in re.split(
            r"(?<=[.!?])\s+",
            texto.strip()
        )
        if frase.strip()
    ]


# =====================================================
# DETECTAR SEÑALES POCO FIABLES
# =====================================================

def senal_de_enlace_no_fiable(frase, tema):

    tema_normalizado = original.normalizar(
        tema
    )

    frase_normalizada = original.normalizar(
        frase
    )

    # El color y las negritas de un enlace
    # no demuestran que exista un fraude.

    return (
        any(
            palabra in tema_normalizado
            for palabra in (
                "enlace",
                "link",
                "url"
            )
        )
        and any(
            palabra in frase_normalizada
            for palabra in (
                "enlace",
                "link",
                "url"
            )
        )
        and any(
            palabra in frase_normalizada
            for palabra in (
                "color",
                "rojo",
                "negrita"
            )
        )
        and not any(
            expresion in frase_normalizada
            for expresion in (
                "no demuestra",
                "no prueba",
                "no permite saber",
                "no es una senal"
            )
        )
    )


# =====================================================
# RECUPERAR GUIONES LARGOS
# =====================================================

def recortar_frases_completas(texto, tema):

    frases = dividir_frases(
        texto
    )

    total_frases = len(
        frases
    )

    # Solamente trabajamos con narraciones
    # cuya estructura permite recuperar
    # frases completas.

    if not 5 <= total_frases <= 12:

        return None

    # ======================================
    # DESCARTAR SEÑALES POCO FIABLES
    # ======================================

    indices_descartados = {
        indice

        for indice, frase in enumerate(
            frases
        )

        if senal_de_enlace_no_fiable(
            frase,
            tema
        )
    }

    # No alterar automáticamente un texto
    # si su apertura o cierre contiene
    # una afirmación poco fiable.

    if (
        0 in indices_descartados
        or total_frases - 1 in indices_descartados
    ):

        return None

    # ======================================
    # CONSERVAR PRIMERA Y ÚLTIMA FRASE
    # ======================================

    centrales = [
        indice

        for indice in range(
            1,
            total_frases - 1
        )

        if indice not in indices_descartados
    ]

    candidatos = []

    # ======================================
    # BUSCAR VERSIONES MÁS CORTAS
    # ======================================

    for cantidad in range(
        5,
        min(9, total_frases) + 1
    ):

        for seleccion in itertools.combinations(
            centrales,
            cantidad - 2
        ):

            indices = (
                (0,)
                + seleccion
                + (total_frases - 1,)
            )

            guion = " ".join(
                frases[indice]
                for indice in indices
            )

            palabras = len(
                guion.split()
            )

            # ==================================
            # COMPROBAR LONGITUD
            # ==================================

            if not 70 <= palabras <= 100:

                continue

            # ==================================
            # VALIDACIÓN ORIGINAL
            # ==================================

            try:

                original.validar_guion(
                    guion,
                    tema,
                    "alerta_binaria"
                )

                cierre = original.FRASES[
                    "alerta_binaria"
                ][0]

                informe = revisar(
                    tema,
                    guion + " " + cierre
                )

                if informe.get(
                    "errores"
                ):

                    continue

            except (
                ValueError,
                RuntimeError,
                KeyError,
                TypeError
            ):

                continue

            # ==================================
            # VALORAR MEDIDAS DE PROTECCIÓN
            # ==================================

            medidas = sum(

                bool(
                    re.search(

                        r"\b(?:"
                        r"evita|"
                        r"comprueba|"
                        r"verifica|"
                        r"revisa|"
                        r"activa|"
                        r"desconfia|"
                        r"no hagas|"
                        r"no pulses|"
                        r"no compartas|"
                        r"no abras|"
                        r"bloquea|"
                        r"denuncia|"
                        r"consulta|"
                        r"protege"
                        r")\b",

                        original.normalizar(
                            frases[indice]
                        )

                    )
                )

                for indice in indices
            )

            # ==================================
            # PUNTUACIÓN DEL CANDIDATO
            # ==================================

            puntuacion = (
                medidas * 100
                + cantidad * 10
                - abs(
                    palabras - 88
                )
            )

            candidatos.append(
                (
                    puntuacion,
                    guion
                )
            )

    # ======================================
    # NO HAY NINGÚN CANDIDATO VÁLIDO
    # ======================================

    if not candidatos:

        return None

    # ======================================
    # ELEGIR EL MEJOR CANDIDATO
    # ======================================

    mejor = max(
        candidatos
    )

    return mejor[1]


# =====================================================
# GENERACIÓN RESISTENTE
# =====================================================

def generar_robusto(
    tema,
    ruta_prompt,
    temperatura,
    correccion="",
    borrador=""
):

    # ======================================
    # GENERACIÓN ORIGINAL CON QWEN3
    # ======================================

    texto = GENERAR_ORIGINAL(
        tema,
        ruta_prompt,
        temperatura,
        correccion=correccion,
        borrador=borrador
    )

    # ======================================
    # NO MODIFICAR DATO NEBULAR
    # ======================================

    if ruta_prompt.parent.name != "alerta_binaria":

        return texto

    # ======================================
    # GUION DENTRO DEL LÍMITE
    # ======================================

    if len(texto.split()) <= 100:

        return texto

    # ======================================
    # INTENTAR RECUPERAR BORRADOR
    # ======================================

    reparado = recortar_frases_completas(
        texto,
        tema
    )

    if reparado:

        print(
            "AB-35: borrador largo recuperado "
            "sin cortar frases.",
            flush=True
        )

        print(
            "Palabras originales:",
            len(texto.split()),
            flush=True
        )

        print(
            "Palabras recuperadas:",
            len(reparado.split()),
            flush=True
        )

        return reparado

    # ======================================
    # NO APROBAR GUIONES INSEGUROS
    # ======================================

    print(
        "AB-35: no se encontró una reducción "
        "que superase las auditorías.",
        flush=True
    )

    print(
        "Se mantiene el rechazo y se solicitará "
        "una nueva redacción a Qwen3.",
        flush=True
    )

    return texto


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=[
            "alerta_binaria"
        ],
        required=True
    )

    args = parser.parse_args()

    if args.canal != "alerta_binaria":

        parser.error(
            "Este generador es exclusivo "
            "de Alerta Binaria."
        )

    # ======================================
    # REUTILIZAR GENERADOR EXISTENTE
    # ======================================

    original.generar = generar_robusto

    # El programa original mantiene:
    #
    # - Selección inteligente de temas.
    # - Generación mediante Qwen3.
    # - Reintentos de generación.
    # - Auditoría editorial.
    # - Cierre promocional.
    # - Escritura de guion.txt.
    # - Escritura de tema_actual.txt.

    original.main()


# =====================================================
# EJECUCIÓN
# =====================================================

if __name__ == "__main__":

    main()
