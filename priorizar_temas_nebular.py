"""Selección inteligente de temas de Dato Nebular."""

import json
import random
import re
import unicodedata

from pathlib import Path


RAIZ = Path(__file__).resolve().parent

CONFIG = (
    RAIZ
    / "canales/dato_nebular/prioridades_temas.json"
)

CATEGORIAS = (
    "espacio_fisica",
    "naturaleza",
    "cuerpo",
    "otros",
)


# ==========================================
# NORMALIZACION
# ==========================================

def normalizar(texto):

    texto = unicodedata.normalize(
        "NFD",
        texto.casefold()
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = re.sub(
        r"[^a-z0-9 ]+",
        " ",
        texto
    )

    return re.sub(
        r"\s+",
        " ",
        texto
    ).strip()


# ==========================================
# DETECCION DE TEMAS REPETIDOS
# ==========================================

def concepto(tema):

    texto = normalizar(tema)

    inicios = (
        r"como (?:funciona|funcionan|se estudia|se estudian|se forma|se forman|se produce|se producen) ",
        r"que (?:tiene|tienen) de sorprendente ",
        r"que (?:es|son) ",
        r"por que ",
    )

    for inicio in inicios:

        texto = re.sub(
            r"^" + inicio,
            "",
            texto
        )

    return re.sub(
        r"^(?:el|la|los|las|un|una) ",
        "",
        texto
    ).strip()


# ==========================================
# CONFIGURACION MANUAL
# ==========================================

def cargar_ajustes():

    if not CONFIG.is_file():
        raise FileNotFoundError(
            f"Falta el archivo {CONFIG}"
        )

    datos = json.loads(
        CONFIG.read_text(encoding="utf-8")
    )

    if not isinstance(datos, dict):
        raise ValueError(
            "La configuración debe ser un objeto JSON"
        )

    pesos = datos.get("pesos_categorias", {})

    if not isinstance(pesos, dict):
        raise ValueError(
            "pesos_categorias debe ser un objeto JSON"
        )

    for categoria in CATEGORIAS:

        valor = pesos.get(categoria)

        if (
            type(valor) not in (int, float)
            or not 0 <= valor <= 100
        ):
            raise ValueError(
                f"Peso incorrecto: {categoria}"
            )

    if not any(
        pesos[categoria] > 0
        for categoria in CATEGORIAS
    ):
        raise ValueError(
            "Todas las categorías tienen peso cero"
        )

    campos = (
        "temas_prioritarios",
        "temas_excluidos",
        "palabras_favorecidas",
        "palabras_despriorizadas",
    )

    for campo in campos:

        valores = datos.get(campo)

        if (
            not isinstance(valores, list)
            or not all(
                isinstance(valor, str)
                and valor.strip()
                for valor in valores
            )
        ):
            raise ValueError(
                f"{campo} debe ser una lista de textos"
            )

    exploracion = datos.get(
        "probabilidad_exploracion",
        0.2
    )

    if (
        type(exploracion) not in (int, float)
        or not 0 <= exploracion <= 1
    ):
        raise ValueError(
            "La exploración debe estar entre 0 y 1"
        )

    ventana = datos.get(
        "ventana_reciente",
        8
    )

    if (
        type(ventana) is not int
        or not 0 <= ventana <= 50
    ):
        raise ValueError(
            "ventana_reciente debe estar entre 0 y 50"
        )

    penalizacion = datos.get(
        "penalizacion_por_publicacion_reciente",
        0.12
    )

    if (
        type(penalizacion) not in (int, float)
        or not 0 <= penalizacion <= 0.5
    ):
        raise ValueError(
            "Penalización reciente incorrecta"
        )

    return datos


# ==========================================
# PUNTUACION EDITORIAL
# ==========================================

def puntuacion_editorial(tema, ajustes):

    titulo = normalizar(tema)

    puntos = 1.0

    # Preguntas con potencial narrativo.

    buenos_inicios = (
        "por que ",
        "que pasaria si ",
        "como puede ",
        "que ocurre si ",
    )

    if titulo.startswith(buenos_inicios):

        puntos += 1.2

    elif titulo.startswith((
        "como se ",
        "como funcionan ",
        "como funciona ",
    )):

        puntos += 0.1

    # Reducir prioridad de títulos genéricos.

    if titulo.startswith((
        "como se estudia ",
        "como se estudian ",
    )):

        puntos -= 0.45

    if "de sorprendente" in titulo:

        puntos -= 0.35

    # Favorecer temas que pueden explicarse
    # mediante una pregunta concreta.

    if 6 <= len(tema.split()) <= 14:

        puntos += 0.25

    # Preferencias manuales.

    for expresion in ajustes["palabras_favorecidas"]:

        if normalizar(expresion) in titulo:

            puntos += 1.2

    for expresion in ajustes["palabras_despriorizadas"]:

        if normalizar(expresion) in titulo:

            puntos -= 0.9

    prioritarios = {
        normalizar(tema)
        for tema in ajustes["temas_prioritarios"]
    }

    if titulo in prioritarios:

        puntos += 3.0

    return max(0.2, puntos)


# ==========================================
# MEJORAR CLASIFICACION
# ==========================================

def clasificar_con_precision(tema, clasificar):

    categoria = clasificar(tema)

    if categoria != "otros":
        return categoria

    texto = normalizar(tema)

    adicionales = {

        "espacio_fisica": (
            "andromeda",
            "estelar",
            "constelacion",
            "astronauta",
            "agujero negro",
            "via lactea",
            "cielo nocturno",
            "eclipse",
            "astronomia",
            "observatorio",
            "espaciotiempo",
            "antimateria",
        ),

        "naturaleza": (
            "camuflaje",
            "erosion",
            "manantial",
            "glaciar",
            "fosil",
            "biodiversidad",
            "ecosistema",
            "polinizacion",
            "vegetacion",
            "bosque",
            "selva",
            "mareas",
            "arrecifes",
            "ciclo del agua",
        ),

        "cuerpo": (
            "adn",
            "genetica",
            "genoma",
            "antibiotico",
            "bacteria",
            "virus",
            "vacuna",
            "celula",
            "enfermedad",
            "alergia",
            "vision humana",
            "sistema nervioso",
            "infeccion",
            "digest",
        ),
    }

    for nombre, palabras in adicionales.items():

        if any(
            palabra in texto
            for palabra in palabras
        ):

            return nombre

    return "otros"


# ==========================================
# SELECCION INTELIGENTE
# ==========================================

def elegir_tema(temas, historial, clasificar):

    ajustes = cargar_ajustes()

    # Recuperar los asuntos ya utilizados.

    usados = {
        concepto(tema)
        for tema in historial
    }

    # Recuperar las exclusiones manuales.

    excluidos = {
        normalizar(tema)
        for tema in ajustes["temas_excluidos"]
    }

    # Filtrar temas repetidos y excluidos.

    candidatos = {}

    for tema in temas:

        clave = concepto(tema)

        if (
            not clave
            or clave in usados
            or normalizar(tema) in excluidos
        ):
            continue

        candidatos.setdefault(
            clave,
            tema
        )

    disponibles = list(
        candidatos.values()
    )

    if not disponibles:

        raise RuntimeError(
            "No quedan temas nuevos para Dato Nebular"
        )

    # ======================================
    # AGRUPAR POR CATEGORIAS
    # ======================================

    grupos = {
        categoria: []
        for categoria in CATEGORIAS
    }

    for tema in disponibles:

        categoria = clasificar_con_precision(
            tema,
            clasificar
        )

        if categoria not in grupos:
            categoria = "otros"

        grupos[categoria].append(
            tema
        )

    # ======================================
    # ANALIZAR PUBLICACIONES RECIENTES
    # ======================================

    ventana = ajustes["ventana_reciente"]

    recientes = (
        historial[-ventana:]
        if ventana
        else []
    )

    pesos = {}

    for categoria in CATEGORIAS:

        repeticiones = sum(
            clasificar_con_precision(
                tema,
                clasificar
            ) == categoria
            for tema in recientes
        )

        penalizacion = (
            repeticiones
            * ajustes[
                "penalizacion_por_publicacion_reciente"
            ]
        )

        factor = max(
            0.30,
            1.0 - penalizacion
        )

        pesos[categoria] = (
            ajustes["pesos_categorias"][categoria]
            * factor
            if grupos[categoria]
            else 0
        )

    categorias_validas = [
        categoria
        for categoria in CATEGORIAS
        if pesos[categoria] > 0
    ]

    if not categorias_validas:

        raise RuntimeError(
            "No hay categorías disponibles con prioridad"
        )

    # ======================================
    # SELECCIONAR CATEGORIA
    # ======================================

    categoria = random.choices(
        categorias_validas,
        weights=[
            pesos[cat]
            for cat in categorias_validas
        ],
        k=1
    )[0]

    # ======================================
    # VALORAR TEMAS
    # ======================================

    opciones = grupos[categoria]

    puntuadas = sorted(
        (
            (
                puntuacion_editorial(
                    tema,
                    ajustes
                ),
                tema
            )
            for tema in opciones
        ),
        key=lambda elemento: elemento[0],
        reverse=True
    )

    # ======================================
    # EXPLORACION O PRIORIZACION
    # ======================================

    explorar = (
        random.random()
        < ajustes["probabilidad_exploracion"]
    )

    if explorar:

        puntuacion, elegido = random.choice(
            puntuadas
        )

        modo = "exploracion"

    else:

        cantidad = max(
            1,
            (len(puntuadas) + 2) // 3
        )

        mejores = puntuadas[:cantidad]

        puntuacion, elegido = random.choices(
            mejores,
            weights=[
                valor
                for valor, _ in mejores
            ],
            k=1
        )[0]

        modo = "prioridad_editorial"

    # ======================================
    # MOSTRAR RESULTADOS
    # ======================================

    print(
        f"Selección: {modo}",
        flush=True
    )

    print(
        f"Categoría: {categoria}",
        flush=True
    )

    print(
        f"Temas disponibles: {len(disponibles)}",
        flush=True
    )

    print(
        f"Puntuación editorial: {puntuacion:.2f}",
        flush=True
    )

    print(
        f"Pesos ajustados: {pesos}",
        flush=True
    )

    return elegido
