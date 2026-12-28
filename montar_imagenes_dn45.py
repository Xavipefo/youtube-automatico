#!/usr/bin/env python3
"""DN-45: Shorts científicos construidos sobre FOTOGRAFÍAS relevantes.

A diferencia del montaje científico anterior, la imagen ocupa todo el
encuadre desde el fotograma 0. Los subtítulos y la marca son superposiciones.
Sin imagen comprobable no hay Short: nunca se sustituyen por tarjetas.

Las fotografías se obtienen mediante el verificador existente de Wikimedia
Commons, que exige archivo, título, licencia y origen verificables y respeta
HTTP 429. Una fotografía no prueba por sí sola una afirmación científica.
"""
import hashlib
import json
import math
import os
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from commons_restricciones_dn42 import estado as estado_commons

RAIZ = Path(__file__).resolve().parent
VIDEOS = RAIZ / "videos"
BANCO = VIDEOS / "imagenes_dn45"
INFORME = VIDEOS / "informe_imagenes_dn45.json"
MIN_FOTOS = 3
MAX_FOTOS = 6
MAX_CONSULTAS = 9
MAX_PLANO = 3.60

# Asociar conceptos al sujeto, no a palabras superficiales del guion.
# NINGUNA consulta "ocean underwater" tiene cabida en un vídeo de huracanes.
FAMILIAS = (
    # DN-106: las cinco temáticas sin consultas del lote 30-11.
    # Buscar imágenes del mecanismo o del organismo, no de ciencia genérica.
    (("luz con poca iluminacion", "vision nocturna", "vision escotopica"), (
        ("retina photoreceptor microscopy", ("retina", "photoreceptor")),
        ("retinal rods microscopy", ("retina", "rod photoreceptor")),
        ("human retina histology micrograph", ("retina",)),
        ("retina photomicrograph", ("retina",)),
        ("retinal photoreceptor cells micrograph", ("retina", "photoreceptor")),
        ("retina optical coherence tomography", ("retina",)),
    )),
    (("peces viven bajo el hielo", "peces bajo el hielo", "peces antarticos"), (
        ("Chionodraco", ("chionodraco",)),
        ("Chaenocephalus aceratus", ("chaenocephalus",)),
        ("Antarctic icefish", ("icefish",)),
        ("Trematomus", ("trematomus",)),
        ("Notothenia", ("notothenia",)),
        ("Pagothenia borchgrevinki", ("pagothenia", "borchgrevinki")),
        ("Antarctic fish underwater", ("antarctic fish", "icefish")),
    )),
    # DN-107: nombres reales y licencias CC BY comprobados en Commons.
    # No aceptar fotos NC, SA, ni ilustraciones; el proveedor revalida cada archivo.
    (("dedos se arrugan", "dedos arrugados", "piel arrugada por agua"), (
        ("File:Wrinkly Fingers 001.JPG", ("wrinkly fingers",)),
        ("File:Soaked hands.jpg", ("soaked hands",)),
        ("File:Wrinkly Fingers 002.JPG", ("wrinkly fingers",)),
        ("File:Wrinkly Fingers 003.JPG", ("wrinkly fingers",)),
        ("wrinkly fingers", ("wrinkly fingers", "wrinkled fingers")),
        ("soaked hands", ("soaked hands", "wrinkly fingers")),
        ("pruney skin", ("pruney skin", "pruney fingers")),
        ("incategory:\"Pruney skin\"", ("wrinkly fingers", "wrinkled fingers")),
        ("water immersion wrinkling", ("finger wrinkling", "wrinkly fingers")),
    )),
    (("estornuden con la luz", "estornudo fotico", "reflejo fotico"), (
        ("human sneezing photograph", ("sneezing", "sneeze")),
        ("sneezing person photograph", ("sneezing", "sneeze")),
        ("human sneeze photography", ("sneezing", "sneeze")),
        ("sneeze high speed photograph", ("sneezing", "sneeze")),
        ("sneezing close up", ("sneezing", "sneeze")),
        ("photic sneeze reflex", ("photic sneeze",)),
    )),
    # DN-107: sudoración, glándulas sudoríparas y medición corporal.
    # Los nombres exactos evitan confundir el fenómeno con calor ambiental.
    (("cuerpo mantener su temperatura", "termorregulacion humana"), (
        ("File:A man sweats while running during a humid heatwave in Hong Kong.jpg", ("man sweats",)),
        ("File:Man Sweating MIN.jpg", ("man sweating",)),
        ("File:Demonstration of Sweat.jpg", ("demonstration of sweat",)),
        ("File:Sudoripara Acino secretora mioepitelial.png", ("sudoripara acino",)),
        ("File:Digital Body Thermometer in Restaurant.jpg", ("digital body thermometer",)),
        ("File:Digital IR-Thermometer.jpg", ("digital ir thermometer",)),
        ("human thermography", ("thermography", "thermogram")),
        ("incategory:\"Thermal images of people\"", ("thermal image", "thermography", "thermogram")),
        ("incategory:\"People sweating\"", ("sweating", "sweats", "perspiration")),
    )),
    # DN-103: fósiles marinos, evidencias geológicas de antiguos océanos.
    # No sirve una playa actual ni un objeto decorativo: el archivo debe
    # mencionar fósiles o un organismo fosilizado.
    (("fosiles", "fosil", "fossil", "antiguos oceanos", "oceanos antiguos"), (
        ("marine fossil ammonite photograph", ("ammonite", "fossil")),
        ("marine fossils ammonites museum specimen", ("ammonite", "fossil")),
        ("fossil trilobite specimen", ("trilobite", "fossil")),
        ("marine fossil brachiopod", ("brachiopod", "fossil")),
        ("fossil seashell geological specimen", ("fossil",)),
        ("fossil coral specimen geology", ("fossil coral", "fossil")),
        ("ammonite fossil rock photograph", ("ammonite", "fossil")),
        ("paleontology marine fossils", ("fossil", "ammonite")),
    )),
    # DN-103: luz blanca y dispersión óptica. Una foto de un prisma
    # o del espectro de luz sirve como evidencia visual del fenómeno;
    # no se presentan ilustraciones como fotografías del experimento.
    (("luz blanca", "white light", "colores de la luz", "descomposicion de la luz",
      "dispersion de la luz"), (
        # DN-105: fotografías concretas inspeccionadas en Wikimedia Commons.
        # Son archivos fotográficos (no diagramas). El motor vuelve a
        # comprobar en tiempo real sus licencias, autores, URL y tamaño.
        ("File:Dispersion of White Light Through a Prism.jpg", ("dispersion", "prism")),
        ("File:Dispersive prism.png", ("prism",)),
        ("File:RGB prism.jpg", ("prism",)),
        ("File:Prisms.jpg", ("prisms",)),
        ("File:Prism tribeam 1.jpg", ("prism",)),
        ("File:Prism flat rainbow.jpg", ("prism", "rainbow")),
        ("File:Prism outdoor.jpg", ("prism",)),
        ("prism refraction sunlight photograph", ("prism", "refraction")),
        ("white light prism dispersion photograph", ("prism", "dispersion")),
    )),
    # DN-104: familias científicas frecuentes de la cola de Shorts.
    # Cada pista debe aparecer en el título del archivo, por lo que un
    # resultado genérico o de otra categoría se descarta.
    (("oceanos profundos", "oceano profundo", "oceanos abisales"), (
        ("deep sea remotely operated vehicle", ("deep sea", "rov")),
        ("deep ocean research submersible", ("submersible", "deep sea")),
        ("oceanographic research vessel photograph", ("oceanographic",)),
        ("deep sea expedition ROV photograph", ("deep sea", "rov")),
        ("deep sea hydrothermal vent photograph", ("hydrothermal vent",)),
        ("deep ocean scientific submarine", ("submersible", "deep sea")),
    )),
    (("lunas heladas", "luna helada", "europa luna", "encelado"), (
        ("Europa icy moon Jupiter NASA", ("europa", "icy moon")),
        ("Enceladus icy moon Cassini", ("enceladus",)),
        ("Europa moon ice surface Galileo", ("europa",)),
        ("Enceladus icy geysers Cassini", ("enceladus",)),
        ("icy moons Saturn Cassini", ("enceladus", "icy moon")),
        ("Europa icy moon planetary imagery", ("europa",)),
    )),
    (("telescopio james webb", "james webb", "jwst", "telescopio espacial webb"), (
        ("James Webb Space Telescope NASA photograph", ("james webb", "jwst")),
        ("JWST deep field galaxies", ("jwst", "webb")),
        ("James Webb telescope mirror NASA", ("james webb", "jwst")),
        ("James Webb Space Telescope observatory", ("james webb",)),
        ("Webb telescope infrared image", ("webb", "jwst")),
        ("JWST first deep field photograph", ("jwst", "webb")),
    )),
    (("galaxias", "galaxia", "andromeda", "via lactea"), (
        ("Andromeda galaxy telescope photograph", ("andromeda", "galaxy")),
        ("Hubble spiral galaxy photograph", ("galaxy",)),
        ("Milky Way galaxy telescope photograph", ("milky way", "galaxy")),
        ("Hubble galaxy cluster image", ("galaxy",)),
        ("spiral galaxy space telescope", ("galaxy",)),
        ("galaxy collision Hubble telescope", ("galaxy",)),
    )),
    (("resonancia magnetica", "imagen por resonancia", "magnetic resonance"), (
        ("MRI scanner hospital photograph", ("mri",)),
        ("magnetic resonance imaging scanner", ("mri", "magnetic resonance")),
        ("MRI machine clinical radiology", ("mri",)),
        ("brain MRI scan anatomy", ("mri",)),
        ("MRI scanner medical imaging", ("mri",)),
        ("magnetic resonance imaging radiology equipment", ("mri",)),
    )),
    (("fibra optica", "fibras opticas", "optical fiber"), (
        ("optical fiber close up photograph", ("fiber optic", "optical fiber")),
        ("fiber optic cable core", ("fiber optic",)),
        ("optical fibre cable illuminated", ("optical fibre",)),
        ("fiber optic communication cable", ("fiber optic",)),
        ("optical fiber laboratory photograph", ("optical fiber",)),
        ("fiber optics cables photograph", ("fiber optic",)),
    )),
    # DN-102: dientes y huesos humanos. Fotos clínicas o científicos
    # relacionados con esmalte/dentina y tejido óseo, nunca ilustraciones
    # humorísticas ni material genérico de laboratorio.
    (("dientes", "diente", "dental", "dentadura", "huesos", "esmalte dental"), (
        ("human tooth enamel cross section", ("tooth", "enamel")),
        ("human teeth photograph", ("teeth", "tooth")),
        ("tooth enamel microscopy", ("tooth", "enamel")),
        ("human dental anatomy tooth", ("tooth", "dental")),
        ("dentin tooth cross section", ("tooth", "dentin")),
        ("human molar tooth photograph", ("tooth", "molar")),
        ("human bone tissue microscope", ("bone", "osteon")),
        ("human bone x ray anatomy", ("bone", "skeletal")),
        ("human skeleton bone photograph", ("bone", "skeleton")),
    )),
    # DN-101: evidencia astronómica OBSERVADA para relatividad general.
    # Archivos reales cotejados con sus páginas en Wikimedia Commons:
    # lente gravitacional / arcos de Einstein; NO fingir fotos del
    # propio espacio-tiempo, que es un concepto físico abstracto.
    # Se preservan los controles de licencia, autor y tamaño de Commons.
    ((
        "geometria del espacio", "curvatura del espacio",
        "espacio tiempo curvo", "espaciotiempo curvo",
        "espacio tiempo se curva", "relatividad general",
        "lente gravitacional", "lentes gravitacionales",
        "gravitational lensing", "curved spacetime",
    ), (
        ("File:Abell 1689 Gravitational Lensing.jpg",
         ("gravitational lensing",)),
        ("File:Einstein Ring Gravitational Lens- SDSS J095629 77+510006 6 (opo0532c).jpg",
         ("gravitational lens", "einstein ring")),
        ("File:Einstein ring in distant universe (eso0521c).jpg",
         ("einstein ring",)),
        ("File:New Hubble view of galaxy cluster Abell 1689.jpg",
         ("abell 1689",)),
        ("File:Gravitational Lensing (heic9910c).jpg",
         ("gravitational lensing",)),
        ("File:Abell 1689 (heic0805d).jpg",
         ("abell 1689",)),
        ("File:Abell 1689 (captured by the Hubble Space Telescope).jpg",
         ("abell 1689",)),
        ("gravitational lensing Hubble telescope",
         ("gravitational lensing", "einstein ring", "abell 1689")),
        ("Einstein ring astronomy telescope",
         ("einstein ring", "gravitational lensing")),
    )),
    # DN-101: fotografías reconstruidas a partir de observaciones del EHT.
    # No confundir con arte conceptual ni presentar la sombra del agujero
    # negro como una foto directa del interior.
    ((
        "agujero negro", "agujeros negros", "black hole",
        "sombra de un agujero negro", "fotografia de un agujero negro",
    ), (
        ("File:Black hole - Messier 87.jpg", ("black hole",)),
        ("File:First image of our black hole (eso2208-eht-mwa).jpg",
         ("black hole",)),
        ("File:Apjlab0ec7f3 EHT-image-of-M87-black-hole.jpg",
         ("black hole",)),
        ("File:Side by side of the first two images of black holes (eso2208-eht-mwd).jpg",
         ("black holes",)),
        ("File:A view of the Milky Way supermassive black hole Sagittarius A* in polarised light (eso2406a).jpg",
         ("black hole",)),
        ("File:A view of the jet and shadow of M87’s black hole (eso2305a).jpg",
         ("black hole",)),
        ("File:Making of the image of the black hole at the centre of the Milky Way (eso2208-eht-mwb).jpg",
         ("black hole",)),
        ("Event Horizon Telescope M87 black hole",
         ("black hole", "m87")),
        ("Sagittarius A black hole EHT",
         ("black hole", "sagittarius")),
    )),
    # DN-100: Pluto y radiotelescopios; solo fotos verificables del tema.
    # No se aceptan recursos genéricos si Commons no alcanza el mínimo.
    (("pluton", "pluto", "planeta enano"), (
        ("Pluto New Horizons NASA", ("pluto",)),
        ("Pluto dwarf planet photograph", ("pluto",)),
        ("New Horizons Pluto surface", ("pluto",)),
        ("Pluto NASA July 2015", ("pluto",)),
        ("Pluto Tombaugh Regio New Horizons", ("pluto",)),
        ("Pluto Sputnik Planitia photograph", ("pluto",)),
        ("Pluto dwarf planet New Horizons", ("pluto",)),
        ("Pluto space mission photograph", ("pluto",)),
    )),
    (("radiotelescopio", "radiotelescopios", "radio telescope", "radiotelescope"), (
        ("radio telescope astronomy photograph", ("radio telescope", "radiotelescope")),
        ("Very Large Array radio telescope", ("very large array", "radio telescope")),
        ("Arecibo radio telescope", ("arecibo", "radio telescope")),
        ("radio telescope dish observatory", ("radio telescope", "radiotelescope")),
        ("FAST radio telescope China", ("fast telescope", "radio telescope")),
        ("radio astronomy antenna telescope", ("radio telescope", "radiotelescope")),
        ("VLA radio telescope antennas", ("very large array", "vla", "radio telescope")),
        ("Lovell radio telescope", ("lovell", "radio telescope")),
    )),
    # DN-99: rayos, Luna terrestre y eclipses para tres Shorts privados.
    # Todas las fotos se vuelven a verificar en Commons (título y licencia).
    # Las pistas específicas evitan imágenes genéricas sin relación temática.
    (("relampago", "relampagos", "trueno", "truenos", "lightning", "thunder"), (
        ("lightning storm sky photograph", ("lightning",)),
        ("lightning thunderstorm clouds", ("lightning", "thunderstorm")),
        ("lightning strike landscape", ("lightning",)),
        ("thunderstorm lightning sky", ("lightning", "thunderstorm")),
        ("lightning bolt storm night", ("lightning",)),
        ("lightning cloud discharge", ("lightning",)),
        ("lightning electric storm photo", ("lightning",)),
        ("lightning NOAA weather", ("lightning",)),
    )),
    (("eclipse lunar", "eclipses lunares", "eclipses lunar"), (
        ("lunar eclipse Moon photograph", ("lunar eclipse", "moon eclipse")),
        ("total lunar eclipse Moon", ("lunar eclipse", "moon eclipse")),
        ("blood moon lunar eclipse", ("lunar eclipse", "moon eclipse")),
        ("partial lunar eclipse photograph", ("lunar eclipse", "moon eclipse")),
        ("lunar eclipse NASA", ("lunar eclipse", "moon eclipse")),
        ("lunar eclipse sequence Moon", ("lunar eclipse", "moon eclipse")),
        ("lunar eclipse night sky", ("lunar eclipse", "moon eclipse")),
        ("lunar eclipse telescope photo", ("lunar eclipse", "moon eclipse")),
    )),
    (("la luna siempre", "cara de la luna", "luna terrestre", "la luna nos"), (
        ("Moon lunar near side NASA photograph", ("moon", "lunar")),
        ("Moon near side photograph", ("moon", "lunar")),
        ("Full Moon telescope photo", ("moon", "lunar")),
        ("Moon Apollo photograph", ("moon", "lunar")),
        ("Moon lunar surface NASA", ("moon", "lunar")),
        ("Moon lunar face close up", ("moon", "lunar")),
        ("Moon Earth view NASA", ("moon", "lunar")),
        ("Moon crater telescope", ("moon", "lunar")),
    )),
    # DN-98: temas planetarios y auroras; fotografías reales verificables.
    # No sustituir por recursos genéricos si Wikimedia Commons no entrega 3 fotos.
    (("saturno", "saturn", "anillos de saturno"), (
        ("Saturn rings Cassini", ("saturn",)),
        ("Saturn planet NASA", ("saturn",)),
        ("Saturn rings Hubble", ("saturn",)),
        ("Cassini Saturn planet rings", ("saturn",)),
        ("Saturn spacecraft photograph", ("saturn",)),
        ("Saturn ring system astronomy", ("saturn",)),
        ("Saturn telescope photo", ("saturn",)),
        ("Saturn NASA image", ("saturn",)),
    )),
    (("aurora", "auroras", "aurora boreal", "luces del norte"), (
        ("aurora borealis photograph", ("aurora", "northern lights")),
        ("northern lights sky landscape", ("aurora", "northern lights")),
        ("aurora australis photograph", ("aurora", "southern lights")),
        ("aurora borealis Iceland", ("aurora", "northern lights")),
        ("aurora polar lights Alaska", ("aurora", "northern lights")),
        ("aurora northern lights Norway", ("aurora", "northern lights")),
        ("aurora borealis NASA", ("aurora", "northern lights")),
        ("aurora borealis sky stars", ("aurora", "northern lights")),
    )),
    # DN-96: lágrimas humanas; se exige coincidencia fotográfica en el título.
    # Conserva el bloqueo de seguridad si Commons no devuelve 3 fotografías.
    (("lagrima", "lagrimas", "lagrimal", "llorar", "llanto"), (
        ("crying tears human eye", ("tear", "tears", "crying", "lacrimal")),
        ("human crying face tears", ("crying", "tears", "tear")),
        ("tears eye close up", ("tears", "tear", "crying", "lacrimal")),
        ("lacrimal tears eye", ("lacrimal", "tears", "tear")),
        ("crying person tears portrait", ("crying", "tears", "tear")),
        ("teardrop cheek face", ("teardrop", "tear", "crying")),
        ("human tear film eye", ("lacrimal", "tears", "tear")),
        ("tear drop on eyelid", ("tears", "tear", "crying")),
        ("crying eyes photograph", ("crying", "tears", "tear")),
    )),
    (("arcoiris","arco iris","rainbow"), (
        ("rainbow atmospheric optics", ("rainbow",)),
        ("double rainbow sky", ("rainbow",)),
        ("rainbow clouds landscape", ("rainbow",)),
        ("rainbow reflection weather", ("rainbow",)),
        ("rainbow sunlight raindrops", ("rainbow",)),
        ("rainbow meteorology NOAA", ("rainbow",)),
        ("rainbow sky after rain", ("rainbow",)),
    )),
    (("flamencos", "ave flamenco", "aves flamenco", "phoenicopterus"), (
        # DN-58.1: archivos EXACTOS CC BY 2.0/4.0 comprobados en Commons.
        # No cambiar por búsquedas generales si no hay fotos suficientes.
        ("File:Greater Flamingo aka (Phoenicopterus roseus).jpg", ("flamingo","phoenicopterus")),
        ("File:Greater Flamingo (Phoenicopterus roseus) (8520157647).jpg", ("flamingo","phoenicopterus")),
        ("File:Flamingo-comum (Phoenicopterus roseus) (48629429742).jpg", ("flamingo","phoenicopterus")),
        ("File:Flamingo Phoenicopterus roseus (51405429271).jpg", ("flamingo","phoenicopterus")),
        ("File:Phoenicopterus roseus 237172900.jpg", ("flamingo","phoenicopterus")),
        ("File:Phoenicopterus roseus 232534951.jpg", ("flamingo","phoenicopterus")),
        ("File:Phoenicopterus roseus (15797869468).jpg", ("flamingo","phoenicopterus")),
        ("File:Phoenicopterus roseus 157953700.jpeg", ("flamingo","phoenicopterus")),
        # DN-58: especies reales de flamencos con fotos Commons; nada de
        # bailes, hoteles, juguetes o figuras decorativas.
        ("Phoenicopterus roseus", ("flamingo", "phoenicopterus")),
        ("greater flamingo wildlife", ("flamingo", "phoenicopterus")),
        ("flamingo lagoon bird", ("flamingo", "phoenicopterus")),
        ("Phoenicopterus ruber", ("flamingo", "phoenicopterus")),
        ("flamingo feeding water", ("flamingo", "phoenicopterus")),
        ("flamingos flock", ("flamingo", "phoenicopterus")),
        ("flamingo feathers", ("flamingo", "phoenicopterus")),
        ("flamingo lake photography", ("flamingo", "phoenicopterus")),
        ("Phoenicopterus chilensis", ("flamingo", "phoenicopterus")),
    )),
    (("orca", "orcas", "orcinus orca", "ballena asesina", "ballenas asesinas"), (
        # Fotografías de naturaleza: Wikimedia cataloga al animal también
        # como «killer whale» y «Orcinus orca», no «Orca microscope».
        # Archivos fotografiados y revisados: verificar igualmente autor y
        # licencia del archivo en cada descarga; no usar assets embebidos.
        ("File:OCNMS Orca breaching (50040737978).jpg", ("orca", "killer whale")),
        ("File:Orcinus orca NOAA Photo Library.jpg", ("orca", "orcinus")),
        ("File:Orca porpoising.jpg", ("orca", "killer whale")),
        ("File:Orcinus orca NOAA.jpg", ("orca", "orcinus")),
        ("Orca breaching", ("orca", "killer whale", "orcinus")),
        ("OCNMS Orca breaching", ("orca", "killer whale")),
        ("Orcinus orca NOAA", ("orca", "orcinus", "killer whale")),
        ("NOAA killer whale", ("orca", "killer whale", "orcinus")),
        ("killer whale dorsal fin", ("orca", "killer whale", "orcinus")),
        ("killer whale pod Alaska", ("orca", "killer whale", "orcinus")),
        ("Orca sea wildlife photograph", ("orca", "killer whale", "orcinus")),
        ("Orcinus orca photograph", ("orca", "orcinus", "killer whale")),
        ("killer whale breaching photograph", ("killer whale", "orca")),
    )),
    (("espectroscopio", "espectroscopios", "espectrometro",
      "espectrometros", "espectroscopia"), (
        # Wikimedia Commons no suele indexar frases largas y descriptivas.
        # Empezar por el nombre exacto del instrumento recupera más ficheros
        # y permite solicitar la siguiente fotografía sin repetir la primera.
        ("spectroscope", ("spectroscope",)),
        ("spectrometer", ("spectrometer",)),
        ("spectrograph", ("spectrograph",)),
        ("spectroscopy", ("spectroscopy", "spectroscope", "spectrometer")),
        ("spectroscope scientific instrument", ("spectroscope", "spectrometer")),
        ("optical spectrometer", ("spectrometer", "spectroscope")),
        ("spectroscope prism", ("spectroscope",)),
        ("spectroscope laboratory", ("spectroscope", "spectrometer")),
        ("spectrometer laboratory", ("spectrometer", "spectroscope")),
    )),
    (("huracan", "huracanes", "ciclon tropical", "ciclones tropicales",
      "tifon", "tifones"), (
        ("hurricane satellite", ("hurricane", "cyclone", "typhoon")),
        ("tropical cyclone satellite", ("cyclone", "hurricane", "typhoon")),
        ("hurricane eye", ("hurricane", "cyclone")),
        ("hurricane clouds space", ("hurricane", "cyclone")),
        ("atlantic hurricane NASA", ("hurricane", "cyclone")),
        ("tropical storm satellite", ("tropical storm", "cyclone", "hurricane")),
        ("hurricane landfall", ("hurricane", "cyclone")),
        ("hurricane NOAA", ("hurricane", "cyclone")),
        ("cyclone earth satellite", ("cyclone", "hurricane")),
    )),
    (("tornado", "tornados", "tornades"), (
        ("tornado storm", ("tornado",)),
        ("tornado funnel cloud", ("tornado",)),
        ("supercell tornado", ("tornado", "supercell")),
        ("tornado landscape", ("tornado",)),
        ("tornado weather", ("tornado",)),
        ("tornado photograph", ("tornado",)),
    )),
    (("volcan", "volcanes", "erupcion"), (
        ("volcano eruption", ("volcano", "eruption")),
        ("volcanic lava", ("volcanic", "volcano", "lava")),
        ("volcano aerial", ("volcano", "volcanic")),
        ("volcano ash plume", ("volcano", "volcanic")),
        ("active volcano crater", ("volcano", "volcanic")),
        ("volcano landscape", ("volcano", "volcanic")),
    )),
    (("camello", "camellos", "dromedario", "dromedarios"), (
        ("camel desert", ("camel", "dromedary", "bactrian")),
        ("bactrian camel", ("camel", "bactrian")),
        ("dromedary camel", ("camel", "dromedary")),
        ("camel Sahara", ("camel", "dromedary")),
        ("camel herd", ("camel",)),
        ("camel portrait", ("camel",)),
    )),
    (("pinguino", "pinguinos"), (
        ("penguin Antarctic", ("penguin",)),
        ("penguin colony", ("penguin",)),
        ("penguin chick", ("penguin",)),
        ("penguin ice", ("penguin",)),
        ("penguin diving", ("penguin",)),
        ("penguin Antarctica", ("penguin",)),
    )),
    (("isotopo", "isotopos"), (
        ("isotope chemistry laboratory", ("isotope",)),
        ("isotope laboratory", ("isotope",)),
        ("mass spectrometer isotope", ("spectrometer", "isotope")),
        ("helium isotope nucleus", ("isotope", "helium")),
        ("isotope scientific equipment", ("isotope",)),
        ("isotope spectrometry", ("isotope",)),
    )),
    (("radiacion termica", "radiacion infrarroja", "camara termica",
      "infrarrojo", "termografia"), (
        ("infrared thermography", ("infrared", "thermal", "thermography")),
        ("thermal imaging camera", ("thermal", "infrared", "thermography")),
        ("infrared heat camera", ("infrared", "thermal")),
        ("thermal infrared human", ("infrared", "thermal")),
        ("thermography building", ("thermography", "thermal")),
        ("infrared thermal image", ("infrared", "thermal")),
    )),
    (("terremoto", "terremotos", "sismo", "seismo"), (
        ("earthquake damage", ("earthquake", "seismic")),
        ("earthquake fault", ("earthquake", "seismic")),
        ("earthquake ground crack", ("earthquake", "seismic")),
        ("seismograph earthquake", ("earthquake", "seismograph")),
        ("earthquake earthquake fault", ("earthquake", "seismic")),
        ("earthquake epicenter", ("earthquake", "seismic")),
    )),
)


def _normal(texto):
    import unicodedata
    v=unicodedata.normalize("NFKD",str(texto).casefold())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(
        c for c in v if not unicodedata.combining(c)
    )))


def _contiene(texto,frase):
    return " "+_normal(frase)+" " in " "+_normal(texto)+" "


def plan_busquedas(tema, guion=""):
    """Selecciona un campo semántico por el tema, no por una frase incidental."""
    from visuales_navidad_2026 import consultas
    nav = consultas("dato_nebular", tema)
    if nav:
        return nav
    # DN-122: conceptos específicos antes de coincidencias genéricas.
    from familias_visuales_dn122 import FAMILIAS as familias_precisas
    for claves, consultas, pistas in familias_precisas:
        if any(_contiene(tema, clave) for clave in claves.split("|")):
            return [(q,tuple(pistas.split("|"))) for q in consultas.split("|")]
    for vocabulario, consultas in FAMILIAS:
        if any(_contiene(tema, palabra) for palabra in vocabulario):
            return list(consultas)
    from familias_visuales_dn108 import FAMILIAS as familias_offline
    for claves, consultas, pistas in familias_offline:
        if any(_contiene(tema, clave) for clave in claves.split('|')):
            return [(q, tuple(pistas.split('|'))) for q in consultas.split('|')]
    # Para ciencias no catalogadas, aprovechar clases verificadas existentes,
    # manteniendo TODO el vocabulario positivo de ese concepto.
    from generar_video_nebular import elegir_concepto
    seleccionado=elegir_concepto(tema)
    if not seleccionado:
        # Extiende la cobertura de los 507 temas sin inventar términos
        # ni añadir inferencia local de IA: consulta el enlace en inglés de
        # un artículo español relacionado. En caso de ambigüedad o falta
        # de datos, el vídeo se detiene de manera segura.
        from consultas_generales_dn45 import consultas_genericas
        return consultas_genericas(tema)[:MAX_CONSULTAS]
    _, _, termino, pistas = seleccionado
    pistas=tuple(pistas)
    base=[
        (termino, pistas),
        (termino+" photograph", pistas),
        (termino+" science", pistas),
        (termino+" research", pistas),
        (termino+" close up", pistas),
        (termino+" image", pistas),
        (termino+" NASA", pistas),
        (termino+" illustration", pistas),
    ]
    return base[:MAX_CONSULTAS]


def validar_titulo(tema, titulo, pistas):
    """Rechazo por denominación de fuente, NO visión por computadora."""
    nombre = _normal(titulo)
    if not any(_contiene(nombre, pista) for pista in pistas):
        return False
    descartes=(
        "oceangate", "titan submarine", "titanic submarine", "video game",
        "simulation game", "fan art", "poster", "logo", "album cover",
        "football", "advertisement", "movie poster",
    )
    if any(_contiene(nombre, x) for x in descartes):
        return False
    if any(_contiene(tema, x) for x in ("orca", "orcas", "orcinus orca")):
        # Wikimedia incluye láminas biológicas, diagramas y fotos
        # históricas que no sirven como imágenes fotográficas del animal.
        no_foto=("fmib", "old tom", "whaler", "whaling", "echolocation",
                 "illustration", "diagram", "drawing", "anatomy",
                 "historic", "historical", "sketch", "engraving",
                 "painting", "orca atra", "museum", "postcard",
                 "false killer whale", "pseudorca", "orca falsa")
        if any(_contiene(nombre, x) for x in no_foto):
            return False
    if any(_contiene(tema,x) for x in ("flamencos","ave flamenco")):
        descarte=("plastic","toy","ornament","garden decoration","statue",
                  "sculpture","casino","las vegas","dance","dancer",
                  "flamenco dress","flamingo hotel","flamingo resort",
                  "cartoon","drawing","sketch","painting","plush","costume")
        if any(_contiene(nombre,x) for x in descarte):
            return False
        if not any(_contiene(nombre,x) for x in ("flamingo","phoenicopterus")):
            return False
    # DN-69: el término "rainbow" aparece en minerales, celebraciones,
    # gráficos y manuales. No son fotografías del fenómeno óptico.
    if any(_contiene(tema,x) for x in ("arcoiris","arco iris","rainbow")):
        no_meteorologia=(
            "white house", "scotus", "same sex", "gay marriage",
            "rainbow flag", "pride", "body painting", "rainbow obsidian",
            "obsidian", "density rainbow", "density chart", "density lab",
            "document", "handout", "workbook", "handbook", "worksheet",
            "spectrum graph", "spectrum chart", "rainbow trout", "rainbow fish",
            "rainbow cake", "rainbow cupcake", "rainbow art",
            "rainbow six", "rainbow warrior", "rainbow loom",
            # DN-77: regresión de títulos ambiguos del MP4 real.
            "rainbow rising", "rainbow lights", "rainbow lighting",
            "rainbow illuminated", "rainbow illumination",
            "rainbow building", "rainbow facade", "rainbow hotel",
            "rainbow stadium", "rainbow architecture",
            "rainbow installation", "rainbow neon", "rainbow bridge lights",
        )
        if any(_contiene(nombre,x) for x in no_meteorologia):
            return False
        if not _contiene(nombre,"rainbow"):
            return False
    # Defensa explícita contra el falso positivo del workflow DN-44.
    if any(_contiene(tema, x) for x in
           ("huracan","huracanes","ciclon tropical","tifon")):
        if not any(_contiene(nombre,k) for k in
                   ("hurricane","cyclone","typhoon","tropical storm")):
            return False
    return True


def buscar_banco(tema, guion, buscar=None, minimo=MIN_FOTOS):
    """Acopia 3–6 imágenes de Commons, reusando consultas fructíferas.

    Primero busca una vez por variante temática. Si reúne al menos tres
    fotografías, intenta ampliar hasta cinco sin exigirlas ni bloquear el
    vídeo si no se encuentran. Recupera otras imágenes desde búsquedas
    exitosas y respeta las restricciones HTTP 429 del proveedor.
    Máximo 15 solicitudes a Commons por vídeo.
    """
    produccion_real=buscar is None
    if buscar is None:
        from generar_video_nebular import buscar_foto as buscar
    consultas=plan_busquedas(tema,guion)
    if not consultas and not (produccion_real and (__import__("proveedor_inaturalist_dn112").taxon(tema) or __import__("ilustraciones_dn110").clave(tema))):
        raise RuntimeError(
            "DN-45: no hay consultas específicas verificables para el "
            "tema; se bloquea el vídeo en lugar de usar tarjetas genéricas"
        )
    usados=set()
    fotos=[]
    huellas=set()
    from reutilizar_visual_bv120 import huella_exacta, distintas, candidatos as fichas_previas
    incidencias=[]
    exito=[]
    llamadas=0
    max_llamadas=15

    def intentar(consulta,pistas):
        nonlocal llamadas
        if len(fotos)>=MAX_FOTOS or llamadas>=max_llamadas:
            return False
        if estado_commons()["bloqueado"]:
            incidencias.append(
                "Commons limitó la ejecución; se respetan sus restricciones"
            )
            return False
        llamadas+=1
        try:
            hallazgo=buscar(consulta,pistas,usados)
        except (OSError,TimeoutError,ValueError) as e:
            incidencias.append(str(e)[:150])
            return False
        if not hallazgo:
            incidencias.append("Sin imagen: "+consulta)
            return False
        imagen,atribucion=hallazgo
        fuente=str(atribucion.get("fuente",""))
        titulo=str(atribucion.get("titulo",""))
        if (fuente in usados or
                not fuente.startswith("https://commons.wikimedia.org/") or
                not __import__("visuales_evidencia_dn109").validar(tema,atribucion,pistas)):
            incidencias.append("Título o fuente no pertinente: "+titulo[:95])
            return False
        if (not atribucion.get("licencia") or
                not atribucion.get("autor")):
            incidencias.append("Metadatos incompletos: "+titulo[:70])
            return False
        if not isinstance(imagen,Image.Image) or min(imagen.size)<280:
            incidencias.append("Imagen pequeña/no válida: "+titulo[:70])
            return False
        usados.add(fuente)
        if produccion_real:
            h=huella_exacta(imagen)
            if h in huellas:
                incidencias.append("BV-120: píxeles idénticos descartados")
                return False
            huellas.add(h)
        fotos.append({
            "imagen":imagen.convert("RGB"),
            "atribucion":{**atribucion,"consulta":consulta},
            "consulta":consulta,
            "pistas":list(pistas),
        })
        return True

    if produccion_real and not estado_commons()["bloqueado"]:
        for consulta,pistas in fichas_previas("dato_nebular",tema,consultas,lambda t,p:validar_titulo(tema,t,p)):
            if len(fotos)>=minimo:break
            if intentar(consulta,pistas):
                exito.append((consulta,pistas))
                incidencias.append("BV-120: ficha histórica revalidada en su fuente")
    for consulta,pistas in consultas[:MAX_CONSULTAS]:
        if len(fotos)>=MAX_FOTOS or estado_commons()["bloqueado"]:
            break
        if intentar(consulta,pistas):
            exito.append((consulta,pistas))
    # Si una consulta encontró una foto válida, suele haber otras
    # en la misma búsqueda. Probar como máximo dos fotografías extra
    # por consulta con las URLs ya seleccionadas en "usados".
    objetivo=min(MAX_FOTOS,max(minimo,5))
    if len(fotos)<objetivo and exito and not estado_commons()["bloqueado"]:
        for consulta,pistas in exito:
            if len(fotos)>=objetivo or llamadas>=max_llamadas:
                break
            for _ in range(2):
                if len(fotos)>=objetivo or llamadas>=max_llamadas:
                    break
                if not intentar(consulta,pistas):
                    break
    # BV-118: índice de búsqueda alternativo, derechos revalidados en Commons.
    if len(fotos)<minimo and produccion_real and not estado_commons()["bloqueado"]:
        from descubrimiento_openverse_bv118 import descubrir
        # Presupuesto separado y pequeño, sin ignorar un 429 de Commons.
        max_llamadas=21
        for consulta,pistas in [(q,p) for q,p in consultas if not q.startswith("File:")][:2]:
            if len(fotos)>=minimo or estado_commons()["bloqueado"]:break
            for titulo in descubrir(consulta)[:3]:
                if len(fotos)>=minimo or estado_commons()["bloqueado"]:break
                if intentar(titulo,pistas):
                    incidencias.append("BV-118: recurso descubierto por Openverse y verificado en Commons")
    if len(fotos)<minimo and produccion_real:
        from proveedor_inaturalist_dn112 import obtener
        alternativas=obtener(tema,usados,min(MAX_FOTOS-len(fotos),max(minimo-len(fotos),3)))
        if alternativas:
            fotos=distintas(fotos+alternativas)
            incidencias.append("DN-112: banco independiente de iNaturalist CC0")
    if len(fotos)<minimo and produccion_real:
        from ilustraciones_dn110 import crear
        propios=crear(tema)
        if propios:
            fotos=distintas(fotos+propios)[:MAX_FOTOS]
            incidencias.append("DN-110: esquemas originales específicos; no son fotografías reales")
    if len(fotos)<minimo:
        raise RuntimeError(
            f"DN-45: solo {len(fotos)} de {minimo} fotografías verificadas "
            f"del tema tras {llamadas} consultas; "
            "NO se genera ni publica un vídeo de tarjetas. "
            "Razones: "+("; ".join(incidencias[-5:]) or "sin resultados")
        )
    print("DN-45.2: banco",len(fotos),"fotos temáticas;",
          llamadas,"consultas a Commons",flush=True)
    return fotos,incidencias


def asignar_fotos(plan, fotos):
    """Balancea variedad y coincidencia entre frase y títulos temáticos."""
    usados=[0]*len(fotos)
    seleccion=[]
    anterior=-1
    from banco_visual_bv113 import huella
    # La proximidad perceptual solo desempata: no suplanta relevancia.
    firmas=[int(huella(f["imagen"]),16) if isinstance(f.get("imagen"),Image.Image) else None for f in fotos]
    for i,escena in enumerate(plan):
        # El tema se ha verificado previamente; las escenas complejas pueden
        # necesitar revisión editorial, que no suplimos con una foto genérica.
        from relevancia_escenas_dn50 import medir
        opciones=[]
        for j,foto in enumerate(fotos):
            evaluacion=medir(escena.get("frase",""),foto["atribucion"]["titulo"],foto["consulta"],foto["atribucion"].get("evidencia_semantica",""))
            penalizacion=100 if j==anterior else 0
            similar=(anterior>=0 and firmas[j] is not None and firmas[anterior] is not None and (firmas[j]^firmas[anterior]).bit_count()<=5)
            puntuacion=evaluacion["puntuacion"] - usados[j]*5 - penalizacion - (2 if similar else 0)
            opciones.append((puntuacion,-usados[j],-((j-i)%len(fotos)),j))
        indice=max(opciones)[-1]
        seleccion.append(indice)
        usados[indice]+=1
        anterior=indice
    return seleccion


def _font(size):
    for nombre in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ):
        try: return ImageFont.truetype(nombre,size)
        except OSError: pass
    return ImageFont.load_default()


def _texto_lineas(draw,texto,font,ancho):
    lineas=[]
    actual=""
    for palabra in str(texto).split():
        v=(actual+" "+palabra).strip()
        if actual and draw.textbbox((0,0),v,font=font)[2]>ancho:
            lineas.append(actual)
            actual=palabra
        else: actual=v
    if actual:lineas.append(actual)
    return lineas


def _marco_foto(foto,frame_variante,w=540,h=960):
    # Fotografía a pantalla completa; zoom suave de 1.00 a 1.08.
    # Mantiene una foto vertical nítida o recorta la horizontal.
    ampliacion=1.02+(frame_variante%9)*.007
    src=ImageOps.fit(foto,(
        int(w*ampliacion),int(h*ampliacion)
    ),method=Image.Resampling.LANCZOS,
       centering=(.48 if frame_variante%2 else .52,.48))
    sx=max(0,(src.width-w)//2)
    sy=max(0,(src.height-h)//2)
    return src.crop((sx,sy,sx+w,sy+h)).convert("RGB")


def _render_frame(base,titulo,subtitulo,progreso,w=540,h=960):
    imagen=base.copy().convert("RGBA")
    overlay=Image.new("RGBA",(w,h),(0,0,0,0))
    d=ImageDraw.Draw(overlay)
    # Superposición oscura ligera inferior, sin tarjetas ni fondo abstracto.
    for y in range(h):
        alpha=(min(218,int(25+196*((y/h-.44)/.56)**1.8))
               if y>h*.44 else max(10,int(40*(1-y/(h*.44)))))
        d.line((0,y,w,y),fill=(3,9,20,max(0,alpha)))
    d.rounded_rectangle((20,25,218,65),radius=14,
                        fill=(4,22,38,211),outline=(42,235,226,255),width=2)
    d.text((34,34),"DATO NEBULAR",font=_font(18),fill="white")
    # Etiqueta corta arriba; la fotografía sigue siendo protagonista.
    etiqueta=" ".join(str(titulo).upper().split()[:6])[:55]
    d.text((25,99),etiqueta,font=_font(21),fill=(246,251,255,240),
           stroke_width=2,stroke_fill=(3,13,20,180))
    texto=str(subtitulo).strip()
    for size in (35,32,29,26,23):
        font=_font(size)
        lineas=_texto_lineas(d,texto,font,w-65)
        if len(lineas)<=4:
            break
    y=max(int(h*.69),int(h*.84)-len(lineas)*int(size*1.28))
    for linea in lineas[:4]:
        d.text((w//2,y),linea,font=font,fill="white",anchor="mt",
               stroke_width=3,stroke_fill=(0,8,18,255))
        y+=int(size*1.3)
    d.rounded_rectangle((25,h-31,w-25,h-23),radius=4,
                        fill=(34,72,95,170))
    d.rounded_rectangle((25,h-31,25+max(1,int((w-50)*progreso)),h-23),
                        radius=4,fill=(84,229,235,255))
    from visuales_navidad_2026 import decorar
    return decorar(Image.alpha_composite(imagen,overlay).convert("RGB"), titulo)


def montar(tema,guion,duracion):
    """Genera MP4 interno 540x960, informes, créditos y portada temática."""
    import generar_video_nebular as motor
    if os.getenv("CANAL","dato_nebular")!="dato_nebular":
        raise RuntimeError("DN-45 solo Dato Nebular")
    VIDEOS.mkdir(parents=True,exist_ok=True)
    BANCO.mkdir(parents=True,exist_ok=True)
    plan=motor.plan_de_escenas(tema,guion,duracion)
    if not plan:
        raise RuntimeError("DN-45: plan visual vacío")
    if motor.TIEMPO_ESCENA>MAX_PLANO:
        raise RuntimeError("DN-45: plano demasiado largo")
    # DN-104: reutilizar exactamente las fotografías descargadas y
    # auditadas ANTES de generar el guion/voz. Evita repetir peticiones
    # a Commons y que cambie el material entre preflight y render.
    from preparacion_visual_dn45 import cargar as cargar_preflight
    fotos=cargar_preflight(tema)
    if fotos is not None:
        incidencias=["DN-104: banco fotográfico prevalidado y reutilizado"]
        print("DN-104:",len(fotos),"fotos prevalidada(s) recuperadas",flush=True)
    else:
        # Retrocompatibilidad con ejecuciones antiguas sin preflight.
        fotos,incidencias=buscar_banco(tema,guion)
    # Proteger los créditos antes de generar el MP4; si no caben, no publicar.
    externos=[f["atribucion"] for f in fotos if f["atribucion"].get("origen")!="generado_localmente"]
    motor.insertar_creditos(externos)
    for j,foto in enumerate(fotos):
        ruta=BANCO/f"imagen_{j:02}.jpg"
        foto["imagen"].save(ruta,"JPEG",quality=87,optimize=True)
        foto["ruta"]=ruta
    # Portada temática elegida del banco de fotos verificadas.
    (VIDEOS/"portada_fuente_dn40.jpg").write_bytes(
        fotos[0]["ruta"].read_bytes()
    )
    indices=asignar_fotos(plan,fotos)
    subtitles,info_sub=motor.subtitulos_fase25(guion,duracion,motor.AUDIO)
    if not subtitles:
        raise RuntimeError("DN-45: no hay subtítulos")
    contadores={}
    for i,escena in enumerate(plan):
        k=indices[i]
        f=fotos[k]
        escena.update({
            "tipo":"fotografia",
            "imagen_dn45":str(f["ruta"].relative_to(RAIZ)),
            "foto_fuente":f["atribucion"]["fuente"],
            "foto_titulo":f["atribucion"]["titulo"],
            "ilustracion_local_especifica":f["atribucion"].get("origen")=="generado_localmente",
        })
        contadores[k]=contadores.get(k,0)+1
    total_frames=math.ceil(duracion*motor.FPS)
    if total_frames<20:
        raise RuntimeError("DN-45: vídeo demasiado corto")
    # Cachear 9 variantes por fotografía; no volver a descargar ni
    # sintetizar voz cuando cambia el encuadre.
    cache={}
    for k in set(indices):
        cache[k]=[
            _marco_foto(fotos[k]["imagen"],v,motor.W,motor.H)
            for v in range(9)
        ]
    destino=motor.VIDEO
    cmd=[
        "ffmpeg","-nostdin","-y","-hide_banner","-loglevel","error",
        "-f","rawvideo","-pix_fmt","rgb24",
        "-s",f"{motor.W}x{motor.H}","-r",str(motor.FPS),"-i","-",
        "-i",str(motor.AUDIO),"-map","0:v:0","-map","1:a:0",
        "-c:v","libx264","-preset","veryfast","-crf","23",
        "-pix_fmt","yuv420p","-c:a","aac","-b:a","128k",
        "-t",f"{duracion:.3f}","-movflags","+faststart",str(destino),
    ]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        si=0
        for n in range(total_frames):
            t=n/motor.FPS
            indice=min(len(plan)-1,int(t/motor.TIEMPO_ESCENA))
            escena=plan[indice]
            k=indices[indice]
            fase=max(0.,min(.999,(t-escena["inicio"])/motor.TIEMPO_ESCENA))
            variante=min(8,int(fase*9))
            while si+1<len(subtitles) and t>=subtitles[si][1]:
                si+=1
            frame=_render_frame(cache[k][variante],tema,
                                subtitles[si][2],t/max(.001,duracion),
                                motor.W,motor.H)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        stderr=proc.stderr.read().decode("utf-8","replace")
        codigo=proc.wait(timeout=100)
        if codigo:
            raise RuntimeError("DN-45: FFmpeg: "+stderr[-800:])
    except Exception:
        if proc.poll() is None:proc.kill()
        proc.wait()
        destino.unlink(missing_ok=True)
        raise
    finally:
        if proc.stdin and not proc.stdin.closed: proc.stdin.close()
        if proc.stderr:proc.stderr.close()
    if not destino.is_file() or destino.stat().st_size<30000:
        raise RuntimeError("DN-45: MP4 de imágenes vacío")
    recursos=[]
    for i,escena in enumerate(plan):
        f=fotos[indices[i]]
        meta=f["atribucion"]
        inicio=float(escena["inicio"])
        longitud=min(duracion-inicio,motor.TIEMPO_ESCENA)
        recursos.append({
            "inicio":round(inicio,3),
            "duracion":round(longitud,3),
            "origen":meta.get("origen","commons_foto"),
            "titulo":meta["titulo"],
            "fuente":meta["fuente"],
            "licencia":meta["licencia"],
            "licencia_url":meta["licencia_url"],
            "autor":meta["autor"],
            "consulta":f["consulta"],
            "requiere_atribucion":meta.get("origen")!="generado_localmente",
            "archivo":str(f["ruta"].relative_to(RAIZ)),
        })
    reporte={
        "canal":"dato_nebular","fase":"DN-45",
        "formato":"short","modo":"imagen_primero",
        "tema":tema,"duracion":round(duracion,3),
        "imagenes_unicas":len(fotos),"escenas_con_foto":len(plan),
        "escenas_totales":len(plan),"cobertura_visual":1.0,
        "plano_max_segundos":round(max(x["duracion"] for x in recursos),3),
        "fotos":[{**{k:v for k,v in f["atribucion"].items()},
                   "archivo":str(f["ruta"].relative_to(RAIZ)),
                   "pistas":f["pistas"]}
                 for f in fotos],
        "plan":recursos,
        "avisos":incidencias,
        "relevancia_escenas_dn50": __import__("relevancia_escenas_dn50").resumen(plan,fotos,indices,tema=tema),
        "limitacion":"Título, licencia y palabras clave no certifican la imagen. Revisar manualmente.",
    }
    from mapa_narracion_seguridad import guardar_mapa
    guardar_mapa(destino, subtitles, VIDEOS/"mapa_narracion_seguridad.json")
    INFORME.write_text(json.dumps(reporte,ensure_ascii=False,indent=2)+"\n",
                       encoding="utf-8")
    recursos_externos=[x for x in recursos if x["origen"]!="generado_localmente"]
    recursos_locales=[x for x in recursos if x["origen"]=="generado_localmente"]
    (VIDEOS/"informe_clips_nebular.json").write_text(
        json.dumps({
            "canal":"dato_nebular","formato":"short","modo":"DN-45",
            "clips_planificados":0,"fotos_planificadas":len(plan),
            "esquemas_planificados":len(recursos_locales),
            "clips_incorporados":0,"fotos_incorporadas":len(recursos_externos),
            "animaciones_incorporadas":len(recursos_locales),
            "clips":[],"fotografias":recursos_externos,"animaciones":recursos_locales,
            "avisos":incidencias,
            "imagen_portada_dn40":{
                "fuente":fotos[0]["atribucion"]["fuente"],
                "titulo":fotos[0]["atribucion"]["titulo"],
                "licencia":fotos[0]["atribucion"]["licencia"],
                "origen":fotos[0]["atribucion"].get("origen","commons_foto"),
            },
            "precision_sincronizacion":"aproximada_piper",
            "tiempos_audio_precisos":False,
        },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DN-45: montaje fotográfico",len(fotos),"imágenes distintas;",
          len(plan),"planos; cobertura 100%;",
          "sin tarjetas genéricas",flush=True)
    return plan,len(externos),info_sub
