"""
DATO NEBULAR - FASE 22

Mejora del reconocimiento de conceptos científicos
para la selección de clips y animaciones.

Conserva las funciones de las Fases 14-17.

REQUISITO:
El generador anterior debe llamarse:
insertar_clips_nebular_base.py

Los workflows siguen ejecutando:
python insertar_clips_nebular.py --tipo short
python insertar_clips_nebular.py --tipo largo

No modifica la publicación ni la privacidad.
"""

import sys
from pathlib import Path

from PIL import ImageDraw


RAIZ = Path(__file__).resolve().parent

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


# ==========================================
# IMPORTAR GENERADOR ANTERIOR
# ==========================================

try:
    import insertar_clips_nebular_base as base

except ImportError as error:
    raise RuntimeError(
        "Falta insertar_clips_nebular_base.py. "
        "Renombra el antiguo insertar_clips_nebular.py "
        "antes de utilizar esta nueva versión."
    ) from error


# ==========================================
# NUEVAS CATEGORÍAS CIENTÍFICAS
# ==========================================

CATEGORIAS_NUEVAS = (

    (
        "radiacion de hawking",
        "black hole physics animation",
        ("black hole", "hawking")
    ),

    (
        "metodo cientifico",
        "scientific method laboratory experiment",
        ("laboratory", "experiment")
    ),

    (
        "hipotesis",
        "scientific laboratory experiment",
        ("experiment", "laboratory")
    ),

    (
        "experimento",
        "laboratory science experiment",
        ("experiment", "laboratory")
    ),

    (
        "laboratorio",
        "laboratory science research",
        ("laboratory", "research")
    ),

    (
        "investigacion",
        "scientific research laboratory",
        ("research", "laboratory")
    ),

    (
        "observacion",
        "scientist microscope observation",
        ("microscope", "observation")
    ),

    (
        "observaciones",
        "scientist microscope observation",
        ("microscope", "observation")
    ),

    (
        "microscopio",
        "microscope scientific laboratory",
        ("microscope",)
    ),

    (
        "variable controlada",
        "laboratory experiment science",
        ("experiment", "laboratory")
    ),

    (
        "evidencia cientifica",
        "scientific laboratory research",
        ("laboratory", "research")
    ),

    (
        "medicion",
        "laboratory measuring instrument",
        ("measurement", "laboratory")
    ),

    (
        "quimica",
        "chemistry experiment laboratory",
        ("chemistry", "laboratory")
    ),

    (
        "reaccion quimica",
        "chemical reaction experiment",
        ("chemical reaction", "chemistry")
    ),

    (
        "molecula",
        "molecule scientific model",
        ("molecule", "molecular")
    ),

    (
        "fisica",
        "physics laboratory experiment",
        ("physics", "laboratory")
    ),

    (
        "aceleracion",
        "physics acceleration experiment",
        ("acceleration", "accelerometer")
    ),

    (
        "electricidad",
        "electric circuit demonstration",
        ("electricity", "circuit")
    ),

    (
        "circuito",
        "electronic circuit board",
        ("circuit", "electronics")
    ),

    (
        "radiacion",
        "geiger counter radiation detector",
        ("geiger", "radiation")
    ),

    (
        "fotones",
        "laser physics experiment",
        ("laser", "photon")
    ),

    (
        "laser",
        "laser experiment",
        ("laser",)
    ),

    (
        "cuantica",
        "quantum physics laboratory",
        ("quantum", "physics")
    ),

    (
        "semiconductor",
        "semiconductor chip",
        ("semiconductor", "microchip")
    ),

    (
        "antibiotico",
        "petri dish microbiology",
        ("petri", "microbiology")
    ),

    (
        "fosil",
        "fossil paleontology",
        ("fossil",)
    ),

    (
        "pinguino",
        "penguin antarctica",
        ("penguin",)
    ),

    (
        "antartida",
        "antarctic research station",
        ("antarctic",)
    ),

    (
        "antartico",
        "antarctic research station",
        ("antarctic",)
    ),

    (
        "irracional",
        "mathematics blackboard",
        ("mathematics", "blackboard")
    ),

    (
        "matematicas",
        "mathematics blackboard",
        ("mathematics", "blackboard")
    ),

    (
        "fractales",
        "mathematical fractal animation",
        ("fractal",)
    ),

    (
        "algoritmo",
        "computer programming code",
        ("programming", "computer code")
    ),

    (
        "programacion",
        "programming computer",
        ("programming", "computer")
    ),
)


# ==========================================
# RECONOCIMIENTO DE PALABRAS
# ==========================================

def palabra_o_plural(a, b):

    if a == b:
        return True

    if min(len(a), len(b)) < 5:
        return False

    return (
        (
            a.endswith("s")
            and a[:-1] == b
        )
        or (
            b.endswith("s")
            and b[:-1] == a
        )
        or (
            a.endswith("es")
            and a[:-2] == b
        )
        or (
            b.endswith("es")
            and b[:-2] == a
        )
    )


def contiene_concepto_seguro(texto, concepto):

    palabras = base.normalizar(
        texto
    ).split()

    objetivo = base.normalizar(
        concepto
    ).split()

    if not objetivo:
        return False

    return any(
        all(
            palabra_o_plural(a, b)
            for a, b in zip(
                palabras[i:i + len(objetivo)],
                objetivo
            )
        )

        for i in range(
            len(palabras) - len(objetivo) + 1
        )
    )


# ==========================================
# ESQUEMA DEL MÉTODO CIENTÍFICO
# ==========================================

ESQUEMA_METODO = (

    "metodo",

    (
        "metodo cientifico",
        "hipotesis",
        "hipotesis cientifica",
        "experimento",
        "experimentos",
        "variable controlada"
    ),

    "MÉTODO CIENTÍFICO",

    "Esquema simplificado, con etapas revisables"
)


# ==========================================
# CONSERVAR ANIMACIONES ANTERIORES
# ==========================================

_dibujar_original = base.dibujar_diagrama


# ==========================================
# NUEVA ANIMACIÓN EXPLICATIVA
# ==========================================

def dibujar_diagrama_extendido(
    tipo,
    progreso,
    ancho,
    alto
):

    # Mantener todas las animaciones anteriores.

    if tipo != "metodo":

        return _dibujar_original(
            tipo,
            progreso,
            ancho,
            alto
        )

    # Crear fondo científico.

    fondo = _dibujar_original(
        "onda",
        0,
        ancho,
        alto
    )

    fondo.paste(
        (7, 20, 35),
        (0, 0, ancho, alto)
    )

    d = ImageDraw.Draw(
        fondo
    )

    escala = min(
        ancho / 720,
        alto / 405
    )

    # Etapas orientativas del método científico.

    pasos = (
        "OBSERVAR",
        "HIPÓTESIS",
        "PROBAR",
        "ANALIZAR"
    )

    seleccionado = min(
        3,
        int(
            max(
                0,
                min(0.999, progreso)
            ) * 4
        )
    )

    x0 = int(
        ancho * 0.12
    )

    x1 = int(
        ancho * 0.88
    )

    y0 = int(
        alto * 0.23
    )

    alto_caja = max(
        24,
        int(alto * 0.102)
    )

    espacio = max(
        30,
        int(alto * 0.145)
    )

    fuente = base.fuente_diagrama(
        max(
            11,
            int(alto_caja * 0.32)
        )
    )

    # Dibujar cuatro pasos.

    for i, texto in enumerate(pasos):

        y = y0 + i * espacio

        if i == seleccionado:
            borde = (254, 190, 111)

        else:
            borde = (99, 222, 244)

        d.rounded_rectangle(
            (
                x0,
                y,
                x1,
                y + alto_caja
            ),

            radius=max(
                5,
                int(10 * escala)
            ),

            fill=(18, 47, 68),

            outline=borde,

            width=max(
                2,
                int(3 * escala)
            )
        )

        d.text(
            (
                ancho // 2,
                y + alto_caja // 2
            ),

            texto,

            font=fuente,

            fill=(238, 250, 255),

            anchor="mm"
        )

        # Conectar las etapas.

        if i < 3:

            d.line(
                (
                    ancho // 2,
                    y + alto_caja + 2,

                    ancho // 2,
                    y + espacio - 3
                ),

                fill=(99, 222, 244),

                width=max(
                    2,
                    int(2 * escala)
                )
            )

    return fondo


# ==========================================
# ACTIVAR NUEVAS FUNCIONES
# ==========================================

def configurar_extension():

    # Añadir nuevos conceptos sin eliminar anteriores.

    base.CATEGORIAS = (
        tuple(base.CATEGORIAS)
        + CATEGORIAS_NUEVAS
    )

    # Mejorar coincidencia de conceptos.

    base.contiene_concepto = (
        contiene_concepto_seguro
    )

    # Incorporar nuevo esquema.

    base.ESQUEMAS = (
        (ESQUEMA_METODO,)
        + tuple(base.ESQUEMAS)
    )

    # Conservar el sistema anterior de dibujo.

    base.dibujar_diagrama = (
        dibujar_diagrama_extendido
    )


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

if __name__ == "__main__":

    configurar_extension()

    print(
        "Dato Nebular: "
        "Fase 22 visual activada",
        flush=True
    )

    base.main()
