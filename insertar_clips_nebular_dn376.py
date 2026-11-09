#!/usr/bin/env python3

"""
DATO NEBULAR - SISTEMA VISUAL INTELIGENTE

DN-37.6:
Priorizar Wikimedia Commons frente a Pexels.

DN-38.1:
Preparar categorías científicas específicas y
filtrar recursos visuales poco relacionados
con la narración.

IMPORTANTE:

DN-38.1 se activa únicamente cuando:

DN381_VISUALES=1

Mientras esa variable no esté activada,
se conserva el funcionamiento anterior
de DN-37.6.

Este adaptador solo funciona con Shorts
de Dato Nebular.

No modifica:
- El motor original de generación.
- Los documentales.
- Alerta Binaria.
- La narración.
- El sistema de publicación.
"""

import argparse
import os


# =====================================================
# PROGRAMA PRINCIPAL
# =====================================================

def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--tipo",
        required=True,
        choices=("short",)
    )

    parser.parse_args()

    # ==============================================
    # PROTEGER EL CANAL
    # ==============================================

    if os.environ.get(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "El puente DN-37.6/DN-38.1 "
            "solo funciona en Dato Nebular"
        )

    # ==============================================
    # IMPORTAR MOTOR VISUAL ORIGINAL
    # ==============================================

    import insertar_clips_nebular as motor

    # ==============================================
    # CONSERVAR RESPALDO ORIGINAL
    # ==============================================

    if motor.base is None:

        print(
            "AVISO: no se encuentra "
            "insertar_clips_nebular_base.py. "
            "Se usa el respaldo del "
            "motor original.",
            flush=True
        )

        motor.main()

        return

    base = motor.base

    # ==============================================
    # GUARDAR FUNCION ORIGINAL
    # ==============================================

    main_original = base.main

    # =================================================
    # EJECUTAR MOTOR CON MEJORAS VISUALES
    # =================================================

    def ejecutar_base_mejorada():

        # Esta función se ejecuta después de
        # motor.activar_extension().
        #
        # Así se conservan las categorías
        # científicas existentes.

        # ==========================================
        # GUARDAR CONFIGURACION ORIGINAL
        # ==========================================

        categorias_antes = (
            base.CATEGORIAS
        )

        commons_antes = (
            base.buscar_commons
        )

        pexels_antes = (
            base.buscar_pexels
        )

        concepto_antes = (
            base.concepto
        )

        esquema_antes = (
            base.esquema
        )

        bandera_376_antes = getattr(
            base,
            "_dn376_instalado",
            False
        )

        bandera_381_antes = getattr(
            base,
            "_dn381_instalado",
            False
        )

        # ==========================================
        # COMPROBAR SI DN-38.1 ESTA HABILITADO
        # ==========================================

        preparar_381 = (
            os.environ.get(
                "DN381_VISUALES",
                "0"
            ).strip() == "1"
        )

        instalar_filtro = None

        # =================================================
        # DN-38.1 - REGISTRAR NUEVAS CATEGORIAS
        # =================================================

        if preparar_381:

            try:

                from filtrar_visuales_nebular_dn381 import (
                    CATEGORIAS_NUEVAS,
                    instalar_filtro as filtro,
                    normalizar,
                )

                # ======================================
                # IDENTIFICAR CATEGORIAS EXISTENTES
                # ======================================

                existentes = {

                    normalizar(
                        categoria[0]
                    )

                    for categoria in base.CATEGORIAS
                }

                # ======================================
                # EVITAR DUPLICADOS
                # ======================================

                nuevas = tuple(

                    categoria

                    for categoria in CATEGORIAS_NUEVAS

                    if normalizar(
                        categoria[0]
                    ) not in existentes
                )

                # ======================================
                # REGISTRAR CONCEPTOS CIENTIFICOS
                # ======================================

                base.CATEGORIAS = (
                    tuple(base.CATEGORIAS)
                    + nuevas
                )

                instalar_filtro = filtro

            except Exception as error:

                # ======================================
                # RESPALDO SI FALLA DN-38.1
                # ======================================

                base.CATEGORIAS = (
                    categorias_antes
                )

                print(
                    "::warning::DN-38.1 "
                    "no se pudo preparar. "
                    "Continuamos con DN-37.6: "
                    + str(error)[:180],
                    flush=True
                )

        # =================================================
        # DN-37.6 - PRIORIZAR WIKIMEDIA COMMONS
        # =================================================

        prioridad_instalada = False

        try:

            from priorizar_visuales_nebular_dn376 import (
                instalar_prioridad
            )

            # ======================================
            # INSTALAR PRIORIDAD VISUAL
            # ======================================

            instalar_prioridad(
                base
            )

            prioridad_instalada = True

            print(
                "DN-37.6: prioridad de "
                "Wikimedia Commons activa.",
                flush=True
            )

        except Exception as error:

            # ======================================
            # RECUPERAR MOTOR ANTERIOR
            # ======================================

            base.CATEGORIAS = (
                categorias_antes
            )

            base.buscar_commons = (
                commons_antes
            )

            base.buscar_pexels = (
                pexels_antes
            )

            base.concepto = (
                concepto_antes
            )

            base.esquema = (
                esquema_antes
            )

            base._dn376_instalado = (
                bandera_376_antes
            )

            base._dn381_instalado = (
                bandera_381_antes
            )

            instalar_filtro = None

            print(
                "::warning::DN-37.6 "
                "no disponible. "
                "Se utiliza el motor "
                "visual anterior: "
                + str(error)[:180],
                flush=True
            )

        # =================================================
        # DN-38.1 - ACTIVAR FILTRO DE RELEVANCIA
        # =================================================

        if (
            prioridad_instalada
            and instalar_filtro is not None
        ):

            # ======================================
            # GUARDAR FUNCIONES DN-37.6
            # ======================================

            commons_376 = (
                base.buscar_commons
            )

            pexels_376 = (
                base.buscar_pexels
            )

            concepto_376 = (
                base.concepto
            )

            esquema_376 = (
                base.esquema
            )

            try:

                # ==================================
                # ACTIVAR FILTRO CIENTIFICO
                # ==================================

                instalar_filtro(
                    base
                )

                print(
                    "DN-38.1: relevancia "
                    "científica activada.",
                    flush=True
                )

            except Exception as error:

                # ==================================
                # RECUPERAR DN-37.6
                # ==================================

                # Si falla el filtro, seguimos
                # usando la prioridad de Commons
                # que ya teníamos funcionando.

                base.CATEGORIAS = (
                    categorias_antes
                )

                base.buscar_commons = (
                    commons_376
                )

                base.buscar_pexels = (
                    pexels_376
                )

                base.concepto = (
                    concepto_376
                )

                base.esquema = (
                    esquema_376
                )

                base._dn381_instalado = (
                    bandera_381_antes
                )

                print(
                    "::warning::DN-38.1 "
                    "no disponible. "
                    "Se conserva DN-37.6: "
                    + str(error)[:180],
                    flush=True
                )

        elif not preparar_381:

            # ======================================
            # DN-38.1 TODAVIA DESACTIVADO
            # ======================================

            print(
                "DN-38.1: desactivado "
                "hasta superar la verificación.",
                flush=True
            )

        # =================================================
        # EJECUTAR MOTOR ORIGINAL
        # =================================================

        # Se conservan:
        #
        # - Descarga y validación de recursos.
        # - Comprobación de licencias.
        # - Créditos de fotografías y clips.
        # - Inserción de animaciones.
        # - Control de duración.
        # - Gancho visual.
        # - Informes de recursos.
        #
        # No modificamos los documentales.

        return main_original()

    # =================================================
    # CONECTAR LAS MEJORAS AL MOTOR
    # =================================================

    base.main = (
        ejecutar_base_mejorada
    )

    # =================================================
    # EJECUTAR PROCESO DE SHORTS
    # =================================================

    try:

        motor.main()

    finally:

        # ======================================
        # RESTAURAR FUNCION ORIGINAL
        # ======================================

        base.main = (
            main_original
        )


# =====================================================
# EJECUCION
# =====================================================

if __name__ == "__main__":

    main()
