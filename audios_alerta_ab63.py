"""AB-63: unir voz Piper con pausas naturales y duraciones sincronizadas."""
import math
import wave
from pathlib import Path

PAUSA_CAPITULO=0.32

def unir_capitulos(fragmentos, salida, pausa_segundos=PAUSA_CAPITULO):
    """Escribe un solo WAV y devuelve duraciones exactas por capítulo.

    Incluye la pausa en el capítulo anterior para mantener sincronizadas
    las imágenes y las marcas de tiempo de YouTube.
    """
    if not fragmentos:
        raise ValueError("Sin fragmentos de narración")
    if not math.isfinite(pausa_segundos) or not 0<=pausa_segundos<=1:
        raise ValueError("Pausa inválida")
    primero=fragmentos[0][0]
    if primero.nchannels!=1 or primero.sampwidth!=2 or primero.framerate<=0:
        raise ValueError("Se exige narración WAV mono PCM 16 bits")
    muestras_pausa=round(pausa_segundos*primero.framerate)
    pausa=b"\x00"*(muestras_pausa*primero.sampwidth)
    longitudes=[]
    ruta=Path(salida)
    ruta.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(ruta),"wb") as wav:
        wav.setparams(primero)
        for indice,(params,datos) in enumerate(fragmentos):
            if (params.nchannels,params.sampwidth,params.framerate)!=(primero.nchannels,primero.sampwidth,primero.framerate):
                raise RuntimeError("Fragmentos Piper incompatibles")
            if len(datos)==0 or len(datos)%(params.nchannels*params.sampwidth):
                raise RuntimeError("Fragmento de voz vacío o truncado")
            wav.writeframes(datos)
            duracion=len(datos)/(params.nchannels*params.sampwidth*params.framerate)
            if indice<len(fragmentos)-1:
                wav.writeframes(pausa)
                duracion+=muestras_pausa/primero.framerate
            longitudes.append(duracion)
    return longitudes
