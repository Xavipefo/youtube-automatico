"""DN-37.6: priorizar recursos audiovisuales comprobables para Shorts.

Integracion futura: insertar_clips_nebular.py llamara
instalar_prioridad(base) despues de activar_extension() y antes de base.main().

No modifica videos, no accede a Internet por si solo y no afecta a largos.
"""

import re
import unicodedata


# ==========================================
# CATEGORIAS APTAS PARA PEXELS
# ==========================================

# En estos temas pueden existir clips
# observacionales relacionados.
#
# Para fenómenos abstractos evitamos
# metraje genérico sin identificación.

PEXELS_OBSERVABLES = frozenset({
    "volcan",
    "oceano",
    "coral",
    "pulpo",
    "tiburon",
    "aurora",
    "pinguino",
    "antartida",
})


# ==========================================
# NORMALIZAR CONCEPTOS
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        str(texto).casefold()
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return " ".join(
        re.findall(
            r"[a-z0-9]+",
            texto
        )
    )


# ==========================================
# INSTALAR PRIORIDAD VISUAL
# ==========================================

def instalar_prioridad(motor):

    # Evitar instalar dos veces.

    if getattr(
        motor,
        "_dn376_instalado",
        False
    ):
        return

    # Conservar las funciones originales.

    buscar_commons_original = (
        motor.buscar_commons
    )

    buscar_pexels_original = (
        motor.buscar_pexels
    )

    categorias = tuple(
        motor.CATEGORIAS
    )

    # ======================================
    # ORGANIZAR CATEGORIAS CIENTIFICAS
    # ======================================

    por_consulta = {}

    for entrada in categorias:

        if (
            not isinstance(
                entrada,
                (tuple, list)
            )
            or len(entrada) < 3
        ):
            continue

        concepto, consulta, pistas = (
            entrada[:3]
        )

        if not isinstance(
            consulta,
            str
        ):
            continue

        clave = normalizar(
            consulta
        )

        item = por_consulta.setdefault(
            clave,
            {
                "pistas": set(),
                "conceptos": set()
            }
        )

        item["conceptos"].add(
            normalizar(concepto)
        )

        for pista in pistas:

            if normalizar(pista):

                item["pistas"].add(
                    str(pista)
                )

    # ======================================
    # CACHE PARA EVITAR BUSQUEDAS DUPLICADAS
    # ======================================

    consultadas = set()

    cache_commons = {}

    # ======================================
    # PRIORIZAR RECURSOS CIENTIFICOS
    # ======================================

    def buscar_pexels_priorizado(
        consulta
    ):

        clave = normalizar(
            consulta
        )

        info = por_consulta.get(
            clave
        )

        if not info:

            print(
                "DN-37.6: consulta sin categoría; "
                "Commons será el respaldo:",
                consulta,
                flush=True
            )

            return []

        # ==================================
        # BUSCAR PRIMERO EN COMMONS
        # ==================================

        if clave not in cache_commons:

            pistas = tuple(
                sorted(
                    info["pistas"]
                )
            )

            if pistas:

                cache_commons[clave] = (
                    buscar_commons_original(
                        consulta,
                        pistas,
                        "video"
                    )
                )

            else:

                cache_commons[clave] = []

        consultadas.add(
            clave
        )

        commons = list(
            cache_commons[clave]
        )

        # ==================================
        # DETERMINAR SI PEXELS ES ADECUADO
        # ==================================

        observable = bool(
            info["conceptos"]
            & PEXELS_OBSERVABLES
        )

        # Evitar clips genéricos en temas
        # científicos demasiado específicos.

        if observable:

            pexels = list(
                buscar_pexels_original(
                    consulta
                )
            )

        else:

            pexels = []

        # ==================================
        # INFORMAR DE LA SELECCION
        # ==================================

        print(
            "DN-37.6: recurso",
            repr(consulta),

            "Commons verificados:",
            len(commons),

            "Pexels de respaldo:",
            len(pexels),

            flush=True
        )

        # El motor base prueba primero
        # los candidatos del principio.

        return (
            commons
            + pexels
        )

    # ======================================
    # EVITAR CONSULTAS DUPLICADAS
    # ======================================

    def buscar_commons_sin_duplicados(
        consulta,
        pistas,
        formato
    ):

        # La función original consulta
        # Pexels y después Commons.
        #
        # Commons ya se ha consultado
        # durante la priorización.

        if (
            formato == "video"
            and normalizar(consulta)
            in consultadas
        ):

            return []

        # Mantener la búsqueda habitual
        # de fotografías.

        return buscar_commons_original(
            consulta,
            pistas,
            formato
        )

    # ======================================
    # ACTIVAR FUNCIONES MEJORADAS
    # ======================================

    motor.buscar_pexels = (
        buscar_pexels_priorizado
    )

    motor.buscar_commons = (
        buscar_commons_sin_duplicados
    )

    motor._dn376_instalado = True
