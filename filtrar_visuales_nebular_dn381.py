#!/usr/bin/env python3
"""DN-38.1: relevancia temática de recursos visuales para Shorts.

Se instala DESPUÉS de activar la extensión de categorías y DN-37.6.
Solo usa los metadatos ya devueltos por el motor: no hace descargas
ni elimina controles de licencias, créditos o calidad.

No ejecuta vídeos ni publicaciones. No se activa por importarlo.
"""

import re
import unicodedata


# ==========================================================
# NUEVAS CATEGORÍAS CIENTÍFICAS
# ==========================================================

CATEGORIAS_NUEVAS = (
    (
        "alveolo",
        "pulmonary alveoli gas exchange",
        ("alveoli", "alveolus", "lung")
    ),
    (
        "pulmon",
        "human lungs respiratory anatomy",
        ("lung", "pulmonary")
    ),
    (
        "diafragma",
        "diaphragm breathing anatomy",
        ("diaphragm",)
    ),
    (
        "respiracion",
        "human respiratory system breathing",
        ("respiratory", "breathing", "lung")
    ),
    (
        "oxigeno",
        "oxygen transport blood",
        ("oxygen", "hemoglobin", "blood")
    ),
    (
        "bronquio",
        "bronchi respiratory system",
        ("bronchi", "bronchus")
    ),
    (
        "mitocondria",
        "mitochondria cellular respiration",
        ("mitochondria", "mitochondrion")
    ),
    (
        "sangre",
        "blood circulation human",
        ("blood", "circulation")
    ),
)


# ==========================================================
# PRIORIDAD DE CONCEPTOS
# ==========================================================

PRIORIDAD_RESPIRATORIA = {
    "alveolo": 100,
    "pulmon": 90,
    "diafragma": 85,
    "bronquio": 80,
    "respiracion": 75,
    "mitocondria": 70,
    "oxigeno": 60,
    "sangre": 50,
}


# ==========================================================
# TÉRMINOS VISUALES RELACIONADOS
# ==========================================================

TITULOS_RESPIRATORIOS = (
    "lung",
    "pulmon",
    "alveol",
    "breath",
    "respirat",
    "diaphragm",
    "diafragma",
    "bronch",
    "trachea",
    "traquea",
    "oxygen",
    "oxigen",
    "gas exchange",
    "hemoglobin",
    "haemoglobin",
    "nasal",
    "nose",
    "nariz",
    "airway",
)

TITULOS_CELULARES = (
    "cell",
    "celula",
    "cellul",
    "cytoplasm",
    "citoplasma",
    "membrane",
    "membrana",
    "mitochondr",
    "mitocondr",
    "nucleus",
    "nucleo",
    "microscop",
)


# ==========================================================
# PROCESOS CIENTÍFICOS NO RELACIONADOS
# ==========================================================

DESVIACIONES_BIOLOGICAS = (
    "dna replication",
    "replicacion del adn",
    "dna synthesis",
    "mitosis",
    "chromosome",
    "cromosoma",
    "gene expression",
    "gen expression",
    "transcription",
    "transcripcion",
    "ribosome",
    "ribosoma",
    "cell division",
    "division celular",
)

DESVIACIONES_RESPIRATORIAS = (
    "lung cancer",
    "cancer pulmonar",
    "tumor",
    "lung surgery",
    "cirugia",
    "tuberculosis",
    "covid",
    "pneumonia",
    "neumonia",
)


# ==========================================================
# NORMALIZAR TEXTO
# ==========================================================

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


# ==========================================================
# RECONOCER CONCEPTOS Y PLURALES
# ==========================================================

def contiene(texto, termino):

    palabras = normalizar(
        texto
    ).split()

    objetivo = normalizar(
        termino
    ).split()

    if not objetivo:
        return False

    for i in range(
        len(palabras) - len(objetivo) + 1
    ):

        pares = zip(
            palabras[i:i + len(objetivo)],
            objetivo
        )

        if all(
            a == b
            or (
                len(b) >= 5
                and a in (
                    b + "s",
                    b + "es"
                )
            )
            for a, b in pares
        ):

            return True

    return False


# ==========================================================
# IDENTIFICAR CONTENIDO RESPIRATORIO
# ==========================================================

def es_respiratorio(consulta):

    consulta = normalizar(
        consulta
    )

    palabras = (
        "respirat",
        "breath",
        "lung",
        "pulmon",
        "alveol",
        "oxygen transport",
        "diaphragm",
        "bronch",
        "airway",
    )

    return any(
        palabra in consulta
        for palabra in palabras
    )


# ==========================================================
# COMPROBAR RELEVANCIA DEL TÍTULO
# ==========================================================

def titulo_compatible(
    candidato,
    consulta
):

    if not isinstance(
        candidato,
        dict
    ):
        return False

    origen = normalizar(
        candidato.get(
            "origen",
            ""
        )
    )

    # ======================================
    # PEXELS
    # ======================================

    # Pexels no proporciona aquí un título
    # independiente que describa cada vídeo.
    #
    # DN-37.6 ya limita los temas para los
    # que se permite utilizar este proveedor.
    #
    # No lo consideramos una validación
    # visual del contenido.

    if origen == "pexels":
        return True

    # ======================================
    # WIKIMEDIA COMMONS
    # ======================================

    titulo = normalizar(
        candidato.get(
            "titulo",
            ""
        )
    )

    consulta_n = normalizar(
        consulta
    )

    if not titulo:
        return False

    # ======================================
    # DESCARTAR PROCESOS INCOMPATIBLES
    # ======================================

    categoria_biologica = (
        "cell" in consulta_n.split()
        or es_respiratorio(
            consulta
        )
    )

    consulta_sobre_adn = any(
        palabra in consulta_n
        for palabra in (
            "dna",
            "adn",
            "genetic"
        )
    )

    if (
        categoria_biologica
        and not consulta_sobre_adn
    ):

        if any(
            palabra in titulo
            for palabra in DESVIACIONES_BIOLOGICAS
        ):

            return False

    # ======================================
    # COMPROBAR IMÁGENES CELULARES
    # ======================================

    if "cell" in consulta_n.split():

        relacionado = any(
            palabra in titulo
            for palabra in TITULOS_CELULARES
        )

        if not relacionado:
            return False

    # ======================================
    # COMPROBAR IMÁGENES RESPIRATORIAS
    # ======================================

    if es_respiratorio(
        consulta
    ):

        desviacion = any(
            palabra in titulo
            for palabra in DESVIACIONES_RESPIRATORIAS
        )

        if desviacion:
            return False

        relacionado = any(
            palabra in titulo
            for palabra in TITULOS_RESPIRATORIOS
        )

        if not relacionado:
            return False

    # La compatibilidad del título no
    # garantiza que la imagen sea correcta.
    # Es un filtro preliminar conservador.

    return True


# ==========================================================
# FILTRAR RECURSOS VISUALES
# ==========================================================

def filtrar_candidatos(
    candidatos,
    consulta
):

    if not candidatos:
        return []

    aceptados = []

    descartados = 0

    for candidato in candidatos:

        if titulo_compatible(
            candidato,
            consulta
        ):

            aceptados.append(
                candidato
            )

        else:

            descartados += 1

    if descartados:

        print(
            "DN-38.1:",
            descartados,
            "recursos descartados por relevancia.",
            "Consulta:",
            repr(consulta),
            flush=True
        )

    return aceptados


# ==========================================================
# INSTALAR FILTRO EN EL MOTOR
# ==========================================================

def instalar_filtro(motor):

    # Evitar instalaciones duplicadas.

    if getattr(
        motor,
        "_dn381_instalado",
        False
    ):
        return

    # ======================================
    # COMPROBAR COMPATIBILIDAD
    # ======================================

    necesarios = (
        "CATEGORIAS",
        "contiene_concepto",
        "concepto",
        "esquema",
        "buscar_commons",
        "buscar_pexels",
    )

    for atributo in necesarios:

        if not hasattr(
            motor,
            atributo
        ):

            raise RuntimeError(
                "DN-38.1: motor incompatible. "
                f"Falta {atributo}"
            )

    # ======================================
    # GUARDAR FUNCIONES ORIGINALES
    # ======================================

    concepto_original = (
        motor.concepto
    )

    esquema_original = (
        motor.esquema
    )

    commons_original = (
        motor.buscar_commons
    )

    pexels_original = (
        motor.buscar_pexels
    )

    # ======================================
    # AMPLIAR CATEGORÍAS
    # ======================================

    existentes = {
        normalizar(
            categoria[0]
        )
        for categoria in motor.CATEGORIAS
    }

    nuevas = tuple(
        categoria
        for categoria in CATEGORIAS_NUEVAS
        if normalizar(
            categoria[0]
        ) not in existentes
    )

    motor.CATEGORIAS = (
        tuple(motor.CATEGORIAS)
        + nuevas
    )

    # ======================================
    # SELECCIONAR CONCEPTOS PRECISOS
    # ======================================

    def concepto_preciso(frase):

        opciones = [
            categoria
            for categoria in motor.CATEGORIAS

            if (
                normalizar(
                    categoria[0]
                )
                in PRIORIDAD_RESPIRATORIA

                and motor.contiene_concepto(
                    frase,
                    categoria[0]
                )
            )
        ]

        if opciones:

            return max(
                opciones,

                key=lambda categoria:
                    PRIORIDAD_RESPIRATORIA[
                        normalizar(
                            categoria[0]
                        )
                    ]
            )

        return concepto_original(
            frase
        )

    # ======================================
    # EVITAR ANIMACIONES POCO RELACIONADAS
    # ======================================

    def esquema_relevante(frase):

        resultado = esquema_original(
            frase
        )

        if not resultado:
            return resultado

        if resultado[0] != "microbio":
            return resultado

        texto = normalizar(
            frase
        )

        terminos_microscopia = (
            "microbio",
            "bacteria",
            "microorganismo",
            "microscop",
            "microbiolog",
            "cultivo celular",
            "cell culture",
        )

        if any(
            termino in texto
            for termino in terminos_microscopia
        ):

            return resultado

        # Evitar un dibujo de microscopía
        # únicamente porque la frase
        # mencione células.

        return None

    # ======================================
    # FILTRAR FOTOGRAFÍAS Y VÍDEOS DE COMMONS
    # ======================================

    def commons_relevantes(
        consulta,
        pistas,
        formato
    ):

        candidatos = commons_original(
            consulta,
            pistas,
            formato
        )

        return filtrar_candidatos(
            candidatos,
            consulta
        )

    # ======================================
    # CONSERVAR LA PRIORIDAD DN-37.6
    # ======================================

    def pexels_relevantes(
        consulta
    ):

        candidatos = pexels_original(
            consulta
        )

        # DN-37.6 devuelve primero Commons
        # y después Pexels cuando procede.
        #
        # Se conserva ese orden.

        return filtrar_candidatos(
            candidatos,
            consulta
        )

    # ======================================
    # ACTIVAR MEJORAS
    # ======================================

    motor.concepto = (
        concepto_preciso
    )

    motor.esquema = (
        esquema_relevante
    )

    motor.buscar_commons = (
        commons_relevantes
    )

    motor.buscar_pexels = (
        pexels_relevantes
    )

    motor._dn381_instalado = True

    print(
        "DN-38.1: filtro de relevancia "
        "científica preparado.",
        flush=True
    )


# ==========================================================
# AUTOPRUEBA SIN INTERNET
# ==========================================================

def autoprueba():

    import types

    # ======================================
    # IMÁGENES SIMULADAS
    # ======================================

    imagen_adn = {
        "origen": "commons_foto",
        "titulo": (
            "STED microscopy - "
            "DNA replication factories "
            "in human cells"
        )
    }

    imagen_celula = {
        "origen": "commons_foto",
        "titulo": (
            "Mitochondria inside a human cell"
        )
    }

    imagen_pulmon = {
        "origen": "commons_foto",
        "titulo": (
            "Human lung and pulmonary "
            "alveoli diagram"
        )
    }

    imagen_ajena = {
        "origen": "commons_foto",
        "titulo": (
            "Saturn rings photograph"
        )
    }

    # ======================================
    # COMPROBAR RELEVANCIA
    # ======================================

    assert not titulo_compatible(
        imagen_adn,
        "cell microscopy"
    )

    assert titulo_compatible(
        imagen_celula,
        "cell microscopy"
    )

    assert not titulo_compatible(
        imagen_pulmon,
        "cell microscopy"
    )

    assert titulo_compatible(
        imagen_pulmon,
        "pulmonary alveoli gas exchange"
    )

    assert not titulo_compatible(
        imagen_ajena,
        "pulmonary alveoli gas exchange"
    )

    assert titulo_compatible(
        imagen_ajena,
        "saturn planet"
    )

    # ======================================
    # MOTOR SIMULADO
    # ======================================

    motor = types.SimpleNamespace()

    motor.CATEGORIAS = (
        (
            "celula",
            "cell microscopy",
            ("cell",)
        ),
    )

    motor.contiene_concepto = (
        lambda frase, palabra:
            contiene(frase, palabra)
    )

    motor.concepto = (
        lambda frase:
            motor.CATEGORIAS[0]
            if contiene(frase, "celula")
            else None
    )

    motor.esquema = (
        lambda frase:
            (
                "microbio",
                (),
                "MICROSCOPIA",
                "Ilustracion"
            )
            if contiene(frase, "celula")
            else None
    )

    motor.buscar_commons = (
        lambda q, p, f:
            [
                imagen_adn,
                imagen_celula
            ]
    )

    motor.buscar_pexels = (
        lambda q:
            [
                imagen_pulmon,
                imagen_ajena
            ]
    )

    # ======================================
    # INSTALAR FILTRO
    # ======================================

    instalar_filtro(
        motor
    )

    # ======================================
    # VERIFICAR CONCEPTOS
    # ======================================

    resultado = motor.concepto(
        "El oxígeno llega a los pulmones "
        "y las células lo usan"
    )

    assert resultado[0] == "pulmon"

    resultado = motor.concepto(
        "Los alvéolos intercambian gases"
    )

    assert resultado[0] == "alveolo"

    # ======================================
    # EVITAR ESQUEMAS INCORRECTOS
    # ======================================

    assert motor.esquema(
        "Las células usan oxígeno"
    ) is None

    # ======================================
    # COMPROBAR FOTOGRAFÍAS
    # ======================================

    fotografias = motor.buscar_commons(
        "cell microscopy",
        ("cell",),
        "bitmap"
    )

    assert len(fotografias) == 1

    # ======================================
    # COMPROBAR CANDIDATOS VISUALES
    # ======================================

    candidatos = motor.buscar_pexels(
        "pulmonary alveoli gas exchange"
    )

    assert len(candidatos) == 1

    # ======================================
    # EVITAR INSTALACIÓN DUPLICADA
    # ======================================

    funcion_anterior = (
        motor.buscar_commons
    )

    instalar_filtro(
        motor
    )

    assert (
        motor.buscar_commons
        is funcion_anterior
    )

    print(
        "DN-38.1: autoprueba superada. "
        "Sin vídeos ni consultas externas.",
        flush=True
    )


# ==========================================================
# EJECUCIÓN
# ==========================================================

if __name__ == "__main__":

    autoprueba()
