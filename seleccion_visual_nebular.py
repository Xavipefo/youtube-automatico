#!/usr/bin/env python3
"""Selector visual contextual de Dato Nebular (DN-39).

No descarga recursos por su cuenta ni relaja las validaciones de licencia
de los motores existentes. Clasifica candidatos ya aprobados y ofrece
consultas conservadoras para vídeos sobre temas nuevos.
"""
import re
import unicodedata

# Concepto español, consulta en inglés, términos visibles en metadatos.
# Las búsquedas no implican que un resultado sea científicamente válido.
CONCEPTOS = (
    ("isotopos", "helium isotope nucleus",
     ("isotope", "helium", "nucleus")),
    ("isotopo", "helium isotope nucleus",
     ("isotope", "helium", "nucleus")),
    ("helio-3", "helium 3 isotope nucleus",
     ("helium", "isotope", "nucleus")),
    ("camellos", "camel desert animal",
     ("camel", "dromedary", "bactrian")),
    ("camello", "camel desert animal",
     ("camel", "dromedary", "bactrian")),
    ("dromedarios", "dromedary camel",
     ("camel", "dromedary")),
    ("dromedario", "dromedary camel",
     ("camel", "dromedary")),
    ("radiacion termica", "infrared thermography",
     ("infrared", "thermal", "thermography")),
    ("radiacion infrarroja", "infrared radiation",
     ("infrared", "radiation", "thermal")),
    ("camara infrarroja", "infrared thermography camera",
     ("infrared", "thermal", "camera")),
    ("infrarrojas", "infrared thermography",
     ("infrared", "thermal")),
    ("infrarroja", "infrared thermography",
     ("infrared", "thermal")),
    ("agujeros negros", "black hole", ("black", "hole", "m87", "eht")),
    ("agujero negro", "black hole", ("black", "hole", "m87", "eht")),
    ("horizonte de sucesos", "event horizon black hole", ("horizon", "black", "hole")),
    ("disco de acrecion", "black hole accretion disk", ("accretion", "black", "hole")),
    ("exoplanetas", "exoplanet telescope", ("exoplanet", "planet", "telescope")),
    ("exoplaneta", "exoplanet telescope", ("exoplanet", "planet", "telescope")),
    ("andromeda", "andromeda galaxy", ("andromeda", "galaxy", "m31")),
    ("galaxias", "galaxy astronomy", ("galaxy", "galaxies")),
    ("galaxia", "galaxy astronomy", ("galaxy", "galaxies")),
    ("nebulosa", "nebula astronomy", ("nebula", "nebulae")),
    ("estrellas", "stars astronomy", ("star", "stars")),
    ("telescopio", "telescope observatory", ("telescope", "observatory")),
    ("voyager", "voyager spacecraft nasa", ("voyager", "spacecraft")),
    ("satelite", "satellite spacecraft", ("satellite", "spacecraft")),
    ("orcas", "orca killer whale", ("orca", "whale")),
    ("oceanos", "ocean sea science", ("ocean", "sea")),
    ("oceano", "ocean sea science", ("ocean", "sea")),
    ("fuentes hidrotermales", "hydrothermal vent ocean", ("hydrothermal", "vent")),
    ("bioluminiscencia", "bioluminescent organism", ("bioluminescent", "bioluminescence")),
    ("medusas", "jellyfish marine", ("jellyfish", "medusa")),
    ("pinguinos", "penguin antarctica", ("penguin",)),
    ("pinguino", "penguin antarctica", ("penguin",)),
    ("cerebro", "brain neuroscience", ("brain", "cerebral")),
    ("hipocampo", "hippocampus brain", ("hippocampus", "brain")),
    ("neuronas", "neurons microscopy", ("neuron", "neurons")),
    ("neurona", "neurons microscopy", ("neuron", "neurons")),
    ("sinapsis", "synapse neurons", ("synapse", "neuron")),
    ("adn", "dna double helix", ("dna", "helix")),
    ("cromosoma", "chromosome microscopy", ("chromosome",)),
    ("celulas", "cell microscopy", ("cell", "cells", "microscopy")),
    ("celula", "cell microscopy", ("cell", "cells", "microscopy")),
    ("bacterias", "bacteria microscopy", ("bacteria", "bacterial")),
    ("bacteria", "bacteria microscopy", ("bacteria", "bacterial")),
    ("volcanes", "volcano geology", ("volcano", "volcanic")),
    ("volcan", "volcano geology", ("volcano", "volcanic")),
    ("terremotos", "earthquake seismology", ("earthquake", "seismic")),
    ("terremoto", "earthquake seismology", ("earthquake", "seismic")),
    ("auroras", "aurora borealis", ("aurora", "polar")),
    ("fósiles", "fossil paleontology", ("fossil", "paleontology")),
    ("fosiles", "fossil paleontology", ("fossil", "paleontology")),
    ("fosil", "fossil paleontology", ("fossil", "paleontology")),
    ("refraccion", "light refraction prism", ("refraction", "prism")),
    ("magnetismo", "magnetism physics", ("magnet", "magnetic")),
    ("corriente electrica", "electric circuit", ("electric", "circuit")),
    ("energia solar", "solar panel", ("solar", "photovoltaic")),
    ("robots", "robot industrial", ("robot", "robotics")),
    ("robot", "robot industrial", ("robot", "robotics")),
    ("microprocesadores", "microprocessor chip", ("microprocessor", "chip")),
    ("microprocesador", "microprocessor chip", ("microprocessor", "chip")),
    ("hormigon", "concrete construction", ("concrete", "cement")),
    ("automoviles electricos", "electric car", ("electric", "vehicle")),
    ("coches electricos", "electric car", ("electric", "vehicle")),
)

VACIAS = frozenset("""
a al algo con como cuando de del donde el en es esta esto este hecho
imagen imagenes la las lo los mas menos muy no o para por porque que se
ser sobre son su sus tiene un una unos unas y
after also an and as at be by for from how in into is it of on or the
this to was what when where why with science scientific research study
image images photo photograph official nasa wikimedia
""".split())

GENERICAS_PEXELS = frozenset((
    "laboratory", "microscope", "research", "computer", "technology",
    "experiment", "robot", "ocean", "sea", "forest", "rain", "cloud",
    "planet", "space", "telescope", "nature",
))
DESCARTES = frozenset((
    "logo", "banner", "poster", "advertisement", "football", "gameplay",
    "film", "movie", "watermark", "mockup", "meme",
))


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto).casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def terminos(texto):
    return {
        p for p in normalizar(texto).split()
        if len(p) >= 3 and p not in VACIAS
    }


def _conceptos_en(texto):
    normal = " " + normalizar(texto) + " "
    resultados = []
    for espanol, consulta, pistas in CONCEPTOS:
        if " " + normalizar(espanol) + " " in normal:
            resultados.append((consulta, pistas))
    return resultados


def consulta_contextual(frase, consulta_actual=""):
    """Genera como máximo una búsqueda alternativa verificable por título."""
    candidatos = _conceptos_en(frase)
    if not candidatos:
        return None
    actual = terminos(consulta_actual)
    # Elegir concepto más específico (habitualmente el de más palabras).
    candidatos.sort(key=lambda item: len(terminos(item[0])), reverse=True)
    for consulta, pistas in candidatos:
        propios = terminos(consulta)
        if not propios.issubset(actual):
            return consulta, pistas
    return None


def puntuar_recurso(recurso, frase, consulta):
    """Devuelve puntuación o -1 si los metadatos son insuficientes.

    No se utiliza la puntuación como prueba de que la foto sea correcta.
    """
    if not isinstance(recurso, dict):
        return -1
    origen = str(recurso.get("origen", ""))
    nombre = normalizar(recurso.get("titulo", ""))
    consulta_tokens = terminos(consulta)
    frase_tokens = terminos(frase)
    for english, pistas in _conceptos_en(frase):
        frase_tokens.update(terminos(english))
        frase_tokens.update(terminos(" ".join(pistas)))
    if origen == "pexels":
        # Pexels no suministra en el motor actual un título por clip:
        # admitirlo solo como recurso ambiental, nunca prueba científica.
        return 1 if consulta_tokens & GENERICAS_PEXELS else -1
    if not origen.startswith("commons"):
        return -1
    palabras = terminos(nombre)
    # DN-59: evitar clips de marcas, equipos no relacionados y cetáceos
    # cuando la frase trata de ecosistemas profundos, no de cetáceos.
    if "oceangate" in palabras or {"sibiu","nano"}.issubset(palabras):
        return -1
    if {"melon", "headed", "whales"}.issubset(palabras):
        return -1
    tema_marino = bool(consulta_tokens & {"ocean", "underwater", "deep", "sea"})
    if (tema_marino and palabras & {"whale", "whales", "dolphin", "dolphins"}
            and not (frase_tokens & {"whale", "whales", "ballena", "ballenas",
                                     "delfin", "delfines", "cetaceo"})):
        return -1
    if palabras & DESCARTES:
        return -1
    coincidencias_consulta = palabras & consulta_tokens
    coincidencias_frase = palabras & frase_tokens
    if not coincidencias_consulta and not coincidencias_frase:
        return -1
    return (
        len(coincidencias_consulta) * 6
        + len(coincidencias_frase) * 4
        + min(3, len(palabras & terminos(recurso.get("consulta", ""))))
        + 3
    )


def ordenar_candidatos(candidatos, frase, consulta, usados=()):
    """Deduplicación y orden estable. Los candidatos rechazados no se descargan."""
    puntuados = []
    vistos = set(usados)
    for i, item in enumerate(candidatos):
        if not isinstance(item, dict):
            continue
        fuente = item.get("fuente")
        if not fuente or fuente in vistos:
            continue
        vistos.add(fuente)
        score = puntuar_recurso(item, frase, consulta)
        if score < 0:
            continue
        puntuados.append((score, i, {**item, "puntuacion_visual": score}))
    puntuados.sort(key=lambda x: (-x[0], x[1]))
    return [item for _, _, item in puntuados]


def consultas_documental(tema, consultas_previas):
    """Aprovecha busquedas_visuales si no existe un mapa de siete capítulos.

    Conserva siempre las siete búsquedas explícitas o curadas preexistentes.
    """
    if (isinstance(consultas_previas, list)
            and len(consultas_previas) == 7
            and any(isinstance(c, str) and c.strip() for c in consultas_previas)):
        return consultas_previas

    capitulos = tema.get("capitulos", [])
    if not isinstance(capitulos, list) or len(capitulos) != 7:
        return [""] * 7
    alternativas = tema.get("busquedas_visuales", [])
    if not isinstance(alternativas, list):
        alternativas = []
    alternativas = [
        q.strip()[:110] for q in alternativas
        if isinstance(q, str) and 5 <= len(q.strip()) <= 110
    ][:12]
    resultado = []
    titulo_general = str(tema.get("tema", ""))
    for i, capitulo in enumerate(capitulos):
        capitulo = str(capitulo)
        especifica = consulta_contextual(capitulo)
        # Una consulta del banco temático conserva contexto global;
        # las consultas por conceptos se usan cuando no hay banco.
        if alternativas:
            contexto = terminos(capitulo + " " + titulo_general)
            indice = max(range(len(alternativas)), key=lambda k: (
                len(contexto & terminos(alternativas[k])) * 5,
                -((k - i) % len(alternativas)),
            ))
            consulta = alternativas[indice]
            if especifica and len(contexto & terminos(consulta)) == 0:
                consulta = especifica[0]
        else:
            consulta = especifica[0] if especifica else ""
        resultado.append(consulta[:110])
    return resultado


class CacheConsultas:
    """Memoria de búsquedas durante una ejecución; no persiste URLs caducadas."""

    def __init__(self):
        self._datos = {}
        self.consultas_evitadas = 0

    def obtener(self, clave, buscador, *args):
        clave = tuple(clave)
        if clave in self._datos:
            self.consultas_evitadas += 1
            return [dict(x) for x in self._datos[clave]]
        resultado = list(buscador(*args))
        self._datos[clave] = [dict(x) for x in resultado]
        return [dict(x) for x in resultado]
