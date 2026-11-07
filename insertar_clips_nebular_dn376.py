#!/usr/bin/env python3

"""
DN-37.6.2 - Integración de prioridades visuales.

Conecta la selección visual inteligente de DN-37.6
con el motor original de Dato Nebular.

Solo funciona con Shorts.

Conserva:
- El motor original de clips.
- La búsqueda de fotografías.
- Las animaciones científicas.
- Los controles de licencias.
- El gancho visual.
- Los informes de recursos.
- Los sistemas de respaldo.

No genera publicaciones.
No modifica los documentales.
No afecta a Alerta Binaria.
"""

import argparse
import os


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--tipo",
        required=True,
        choices=("short",)
    )

    args = parser.parse_args()

    # ======================================
    # PROTEGER EL CANAL
    # ======================================

    if os.environ.get(
        "CANAL",
        "dato_nebular"
    ) != "dato_nebular":

        raise RuntimeError(
            "DN-37.6 solo puede ejecutarse "
            "para Dato Nebular"
        )

    # ======================================
    # IMPORTAR MOTOR ORIGINAL
    # ======================================

    import insertar_clips_nebular as motor

    # ======================================
    # CONSERVAR RESPALDO ORIGINAL
    # ======================================

    if motor.base is None:

        print(
            "AVISO DN-37.6: falta el motor base. "
            "Se conserva su comportamiento "
            "de respaldo.",
            flush=True
        )

        motor.main()

        return

    # ======================================
    # GUARDAR FUNCION ORIGINAL
    # ======================================

    funcion_original = (
        motor.base.main
    )

    # ======================================
    # ACTIVAR PRIORIDAD VISUAL
    # ======================================

    def ejecutar_base_con_prioridad():

        buscar_pexels_original = (
            motor.base.buscar_pexels
        )

        buscar_commons_original = (
            motor.base.buscar_commons
        )

        try:

            # ==================================
            # IMPORTAR DN-37.6
            # ==================================

            from priorizar_visuales_nebular_dn376 import (
                instalar_prioridad
            )

            # ==================================
            # APLICAR SELECCION INTELIGENTE
            # ==================================

            instalar_prioridad(
                motor.base
            )

            print(
                "DN-37.6: prioridad visual "
                "de Wikimedia Commons "
                "activada para Shorts.",
                flush=True
            )

        except Exception as error:

            # ==================================
            # RESPALDO ANTE ERRORES
            # ==================================

            # Si la mejora no se puede activar,
            # restauramos las funciones originales
            # del motor visual.

            motor.base.buscar_pexels = (
                buscar_pexels_original
            )

            motor.base.buscar_commons = (
                buscar_commons_original
            )

            motor.base._dn376_instalado = False

            print(
                "::warning::DN-37.6: "
                "priorización no disponible. "
                "Se utiliza el sistema "
                "visual anterior: "
                + str(error)[:180],
                flush=True
            )

        # ==================================
        # EJECUTAR MOTOR ORIGINAL
        # ==================================

        return funcion_original()

    # ======================================
    # CONECTAR DN-37.6
    # ======================================

    # El motor original registra primero
    # sus categorías científicas.
    #
    # Después, este adaptador instala
    # las nuevas prioridades.
    #
    # Finalmente, se ejecuta el motor
    # de búsqueda y montaje habitual.

    motor.base.main = (
        ejecutar_base_con_prioridad
    )

    # ======================================
    # EJECUTAR PROCESO DE SHORTS
    # ======================================

    try:

        motor.main()

    finally:

        # Restaurar siempre la función
        # original al finalizar.

        motor.base.main = (
            funcion_original
        )


if __name__ == "__main__":
    main()
