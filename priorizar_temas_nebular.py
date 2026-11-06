"""DN-37.2: selección editorial de temas para Dato Nebular.

Solo afecta al canal Dato Nebular. Mantiene la interfaz
elegir_tema(temas, historial, clasificar) utilizada por el generador.
"""

import json
import random
import re
import unicodedata

from pathlib import Path
from functools import lru_cache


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
# DN-37.2 - DICCIONARIO DE CLASIFICACION
# ==========================================

# Las expresiones se buscaran entre limites
# de palabra para evitar coincidencias erroneas.

INDICIOS = {

    "espacio_fisica": (

        r"planet\w*",
        r"exoplanet\w*",
        r"estrell\w*",
        r"galaxi\w*",
        r"nebulos\w*",
        r"agujero\w* negro\w*",
        r"satelit\w*",
        r"asteroid\w*",
        r"meteorit\w*",
        r"comet\w*",
        r"supernov\w*",
        r"orbit\w*",
        r"gravedad",
        r"gravitac\w*",
        r"relatividad",
        r"cuantic\w*",
        r"radiacion",
        r"foton\w*",
        r"electron\w*",
        r"proton\w*",
        r"neutron\w*",
        r"fisic\w*",
        r"onda\w*",
        r"magnet\w*",
        r"aceleracion",
        r"fusion nuclear",
        r"fision nuclear",
        r"hidrogeno",
        r"jupiter",
        r"saturno",
        r"neptuno",
        r"pluton",
        r"venus",
        r"urano",
        r"marte",
        r"sol",
        r"solar\w*",
        r"luna",
        r"lunas",
        r"hubble",
        r"webb",
        r"telescopi\w*",
        r"astronom\w*",
        r"astronaut\w*",
        r"espaci\w*",
        r"cosmos",
        r"universo",
        r"andromeda",
        r"constelacion\w*",
        r"estelar\w*",
        r"antimateria",
        r"espaciotiempo",
        r"observatori\w*",
        r"eclipse\w*",
        r"radiotelescopi\w*",
        r"pendul\w*",
        r"electric\w*",
        r"refraccion",
        r"reflexion",
        r"isotop\w*",
        r"atomo\w*",
        r"molecul\w*",
        r"fotograf\w*",
        r"microonda\w*",
        r"efecto doppler",
        r"energia oscura",
        r"materia oscura",
        r"disco\w* de acrecion",
        r"rayo\w* x",
        r"rayos gamma",
        r"energia cinetica",
        r"energia potencial",
        r"ley\w* de newton",
        r"ley\w* de kepler",
        r"movimiento",
        r"inercia",
        r"friccion",
        r"presion",
        r"densidad",
        r"calor",
        r"superconductividad",
        r"fibra optica",
        r"imanes",
        r"electroiman\w*",
        r"luz",
        r"laser\w*",
        r"polarizacion",
        r"optica",
        r"induccion electromagnetica",
        r"voltaje",
        r"energ\w*",
        r"resonancia",
        r"velocidad",
        r"acelerador\w* de particul\w*",
        r"sond\w* interplanetaria\w*",
        r"cohete\w*",
        r"via lactea",
        r"titan",
        r"encelado",
        r"ganimedes",
        r"io",
        r"arcoiris",
        r"reloj\w* atomico\w*",
    ),

    "naturaleza": (

        r"ocean\w*",
        r"abisal\w*",
        r"antart\w*",
        r"desiert\w*",
        r"volcan\w*",
        r"tornado\w*",
        r"huracan\w*",
        r"torment\w*",
        r"tsunami\w*",
        r"terremot\w*",
        r"geiser\w*",
        r"cueva\w*",
        r"duna\w*",
        r"aurora\w* polar\w*",
        r"rayo\w*",
        r"animal\w*",
        r"especie\w*",
        r"depredador\w*",
        r"tiburon\w*",
        r"orca\w*",
        r"pulpo\w*",
        r"sepia\w*",
        r"camaleon\w*",
        r"serpiente\w*",
        r"tardigrado\w*",
        r"medusa\w*",
        r"cachalote\w*",
        r"pinguino\w*",
        r"cocodrilo\w*",
        r"canguro\w*",
        r"flamenco\w*",
        r"gecko\w*",
        r"ajolote\w*",
        r"lobo\w*",
        r"luciernaga\w*",
        r"albatros\w*",
        r"cactus",
        r"arrecife\w*",
        r"coral\w*",
        r"tropical\w*",
        r"migracion\w*",
        r"oso polar",
        r"elefante\w*",
        r"pez",
        r"peces",
        r"murcielago\w*",
        r"escarabajo\w*",
        r"hormiga\w*",
        r"rana\w*",
        r"plancton",
        r"fosa\w* marina\w*",
        r"camuflaje",
        r"erosion",
        r"manantial\w*",
        r"glaciar\w*",
        r"fosil\w*",
        r"biodiversidad",
        r"ecosistema\w*",
        r"polinizacion",
        r"vegetacion",
        r"bosque\w*",
        r"selva\w*",
        r"marea\w*",
        r"ciclo del agua",
        r"montana\w*",
        r"rio\w*",
        r"arbol\w*",
        r"flor\w*",
        r"fruto\w*",
        r"semilla\w*",
        r"planta\w*",
        r"fotosintesis",
        r"zorro\w*",
        r"escorpion\w*",
        r"pulgon\w*",
        r"liquen\w*",
        r"secuoya\w*",
        r"abeja\w*",
        r"hong\w*",
        r"pradera\w*",
        r"lago\w*",
        r"lluvia",
        r"niebla",
        r"nieve",
        r"viento",
        r"clima\w*",
        r"foca\w*",
        r"panda\w*",
        r"delfin\w*",
        r"cuervo\w*",
        r"aguila\w*",
        r"colibri\w*",
        r"mariposa\w*",
        r"anguila\w*",
        r"tortuga\w*",
        r"calamar\w*",
        r"termita\w*",
        r"musgo\w*",
        r"seta\w*",
        r"polen",
        r"algas?",
        r"fitoplancton",
        r"zooplancton",
        r"germinacion",
        r"reforestacion",
        r"placa\w* tectonica\w*",
        r"permafrost",
        r"lava",
        r"estalactita\w*",
        r"ciclo del carbono",
        r"adaptacion",
        r"evolucion biologica",
        r"seleccion natural",
        r"desertificacion",
        r"monzon\w*",
        r"acuifer\w*",
        r"insecto\w*",
        r"humedal\w*",
        r"ol\w* de calor",
    ),

    "cuerpo": (

        r"cerebro\w*",
        r"memoria",
        r"sueno\w*",
        r"dormir",
        r"neuron\w*",
        r"corazon\w*",
        r"pulmon\w*",
        r"sangre",
        r"globulo\w*",
        r"musculo\w*",
        r"hueso\w*",
        r"insulina",
        r"higado",
        r"rinon\w*",
        r"ojo\w*",
        r"oido\w*",
        r"piel",
        r"estomago\w*",
        r"hormona\w*",
        r"inmun\w*",
        r"anticuerpo\w*",
        r"gusto",
        r"olfato",
        r"diente\w*",
        r"fatiga",
        r"respiracion",
        r"parpadeo\w*",
        r"reflejo\w*",
        r"temperatura corporal",
        r"tos",
        r"hipo",
        r"estornudo\w*",
        r"bostezo\w*",
        r"dolor",
        r"adrenalina",
        r"lagrima\w*",
        r"cicatrizacion",
        r"microbiota",
        r"cartilago\w*",
        r"tendon\w*",
        r"fiebre",
        r"papila\w* gustativa\w*",
        r"adn",
        r"genetic\w*",
        r"genoma\w*",
        r"antibiotic\w*",
        r"bacteri\w*",
        r"virus",
        r"vacuna\w*",
        r"celula\w*",
        r"enfermedad\w*",
        r"alergia\w*",
        r"vision humana",
        r"sistema nervioso",
        r"infeccion\w*",
        r"digest\w*",
        r"cerebral\w*",
        r"cardiac\w*",
        r"valvula\w* cardiaca\w*",
        r"sanguine\w*",
        r"enzima\w*",
        r"anestesia",
        r"marcapasos",
        r"plaqueta\w*",
        r"propiocepcion",
        r"esmalte dental",
        r"huella\w* dactilar\w*",
    ),
}


# ==========================================
# EXCEPCIONES Y AMBIGUEDADES
# ==========================================

CONTEXTOS_TECNOLOGICOS = (

    r"base\w* de datos",
    r"memoria ram",
    r"memoria de ordenador",
    r"memoria de computadora",
    r"memoria digital",
    r"memoria de datos",
    r"virus informatico",
    r"red\w* neuronal\w* artificial\w*",
)


# ==========================================
# NORMALIZACION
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

    texto = re.sub(
        r"[^a-z0-9]+",
        " ",
        texto
    )

    return re.sub(
        r"\s+",
        " ",
        texto
    ).strip()


def coincide(texto_normalizado, expresion):

    return bool(
        re.search(
            r"\b(?:" + expresion + r")\b",
            texto_normalizado
        )
    )


# ==========================================
# DETECTAR TEMAS REPETIDOS
# ==========================================

def concepto(tema):

    texto = normalizar(tema)

    prefijos = (

        r"como (?:funciona|funcionan|se estudia|se estudian|"
        r"se forma|se forman|se produce|se producen) ",

        r"que (?:tiene|tienen) de sorprendente ",

        r"que (?:es|son) ",

        r"por que ",
    )

    for prefijo in prefijos:

        texto = re.sub(
            r"^" + prefijo,
            "",
            texto
        )

    texto = re.sub(
        r"^(?:el|la|los|las|un|una) ",
        "",
        texto
    )

    return texto.strip()


def firma_concepto(tema):

    omitidas = {
        "el",
        "la",
        "los",
        "las",
        "de",
        "del",
        "un",
        "una",
    }

    especiales = {
        "leyes": "ley",
        "peces": "pez",
    }

    palabras = []

    for palabra in concepto(tema).split():

        if palabra in omitidas:
            continue

        palabra = especiales.get(
            palabra,
            palabra
        )

        if (
            palabra.endswith(("as", "os"))
            and len(palabra) > 4
        ):
            palabra = palabra[:-1]

        palabras.append(palabra)

    return " ".join(palabras)


# ==========================================
# CARGAR AJUSTES DE DN-37.1
# ==========================================

def cargar_ajustes():

    datos = json.loads(
        CONFIG.read_text(
            encoding="utf-8"
        )
    )

    if not isinstance(datos, dict):
        raise ValueError(
            "La configuración debe ser un objeto JSON"
        )

    pesos = datos.get(
        "pesos_categorias",
        {}
    )

    if (
        not isinstance(pesos, dict)
        or set(pesos) != set(CATEGORIAS)
    ):
        raise ValueError(
            "pesos_categorias debe contener las cuatro categorías"
        )

    for categoria in CATEGORIAS:

        valor = pesos[categoria]

        if (
            type(valor) not in (int, float)
            or not 0 <= valor <= 100
        ):
            raise ValueError(
                f"Peso incorrecto: {categoria}"
            )

    if not any(pesos.values()):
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
# PRECOMPILAR EXPRESIONES
# ==========================================

_EXPRESIONES = {

    categoria: re.compile(
        r"\b(?:"
        + "|".join(patrones)
        + r")\b"
    )

    for categoria, patrones in INDICIOS.items()
}

_OTROS = re.compile(
    r"\b(?:"
    + "|".join(CONTEXTOS_TECNOLOGICOS)
    + r")\b"
)


# ==========================================
# CLASIFICACION CON CACHE
# ==========================================

@lru_cache(maxsize=2048)
def _clasificar_normalizado(texto):

    if _OTROS.search(texto):
        return "otros"

    # Los rayos X pertenecen a fisica,
    # no a fenomenos meteorologicos.

    if coincide(
        texto,
        r"rayo\w* x"
    ):
        return "espacio_fisica"

    puntuaciones = {

        categoria: len(
            expresion.findall(texto)
        )

        for categoria, expresion in _EXPRESIONES.items()
    }

    mayor = max(
        puntuaciones.values(),
        default=0
    )

    if mayor == 0:
        return "otros"

    for categoria in (
        "naturaleza",
        "cuerpo",
        "espacio_fisica",
    ):

        if puntuaciones[categoria] == mayor:
            return categoria

    return "otros"


def clasificar_con_precision(
    tema,
    clasificar=None
):

    # El argumento clasificar se mantiene
    # por compatibilidad con el generador.
    #
    # No utilizamos el clasificador antiguo
    # porque buscaba fragmentos de palabras.

    return _clasificar_normalizado(
        normalizar(tema)
    )


# ==========================================
# PUNTUACION EDITORIAL
# ==========================================

def puntuacion_editorial(
    tema,
    ajustes
):

    titulo = normalizar(tema)

    puntos = 1.0

    buenos_inicios = (
        "por que ",
        "que pasaria si ",
        "como puede ",
        "que ocurre si ",
    )

    if titulo.startswith(
        buenos_inicios
    ):
        puntos += 1.2

    elif titulo.startswith((
        "como se ",
        "como funciona ",
        "como funcionan ",
    )):
        puntos += 0.1

    # Despriorizar formulas demasiado genericas.

    if titulo.startswith((
        "como se estudia ",
        "como se estudian ",
    )):
        puntos -= 0.45

    if "de sorprendente" in titulo:
        puntos -= 0.35

    if 6 <= len(tema.split()) <= 14:
        puntos += 0.25

    # Preferencias del archivo DN-37.1.

    for expresion in ajustes[
        "palabras_favorecidas"
    ]:

        if coincide(
            titulo,
            re.escape(normalizar(expresion))
        ):
            puntos += 1.2

    for expresion in ajustes[
        "palabras_despriorizadas"
    ]:

        if coincide(
            titulo,
            re.escape(normalizar(expresion))
        ):
            puntos -= 0.9

    prioritarios = {
        normalizar(t)
        for t in ajustes["temas_prioritarios"]
    }

    if titulo in prioritarios:
        puntos += 3.0

    return max(
        0.2,
        round(puntos, 2)
    )


# ==========================================
# SELECCION DE TEMAS
# ==========================================

def elegir_tema(
    temas,
    historial,
    clasificar=None
):

    ajustes = cargar_ajustes()

    # Evitar repetir temas del historial.

    usados = {
        firma_concepto(t)
        for t in historial
        if isinstance(t, str)
    }

    excluidos = {
        normalizar(t)
        for t in ajustes["temas_excluidos"]
    }

    candidatos = {}

    for tema in temas:

        if (
            not isinstance(tema, str)
            or not tema.strip()
        ):
            continue

        clave = firma_concepto(tema)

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

        grupos[categoria].append(
            tema
        )

    # ======================================
    # PENALIZAR CATEGORIAS RECIENTES
    # ======================================

    ventana = ajustes[
        "ventana_reciente"
    ]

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

            if isinstance(tema, str)
        )

        factor = max(
            0.30,
            1.0 - repeticiones
            * ajustes[
                "penalizacion_por_publicacion_reciente"
            ]
        )

        pesos[categoria] = (

            ajustes[
                "pesos_categorias"
            ][categoria] * factor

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

    puntuadas = sorted(

        (
            (
                puntuacion_editorial(
                    tema,
                    ajustes
                ),
                tema
            )

            for tema in grupos[categoria]
        ),

        key=lambda elemento: elemento[0],

        reverse=True
    )

    # ======================================
    # EXPLORAR O PRIORIZAR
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

        mejores = puntuadas[
            :cantidad
        ]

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

    cantidades = {
        cat: len(grupos[cat])
        for cat in CATEGORIAS
    }

    print(
        f"Candidatos por categoría: {cantidades}",
        flush=True
    )

    print(
        f"Pesos ajustados: {pesos}",
        flush=True
    )

    return elegido
