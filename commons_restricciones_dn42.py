"""DN-42: límite compartido, cortacircuitos y UA identificable para Wikimedia.

Wikimedia puede responder 429 aunque la búsqueda sea correcta. No se eluden
los límites cambiando de IP o User-Agent: un 429 cancela consultas posteriores
durante la ejecución y activa el respaldo gráfico local.
"""
import os
import time
import urllib.error
import urllib.parse
import urllib.request

AGENTE = os.getenv(
    "COMMONS_USER_AGENT",
    "DatoNebular/42.0 (project: https://github.com/Xavipefo/youtube-automatico)"
)
_INTERVALO = max(1.0, float(os.getenv("DN_COMMONS_INTERVAL", "1.25")))
_Siguiente = 0.0
_Bloqueado = 0.0
_REQUERIDOS = {"commons.wikimedia.org", "upload.wikimedia.org",
               "thumb.wikimedia.org"}


class CommonsEnfriamiento(OSError):
    """Petición omitida para respetar la respuesta del proveedor."""


def estado():
    return {
        "bloqueado": time.monotonic() < _Bloqueado,
        "segundos_restantes": round(max(0, _Bloqueado-time.monotonic()), 2),
    }


def abrir(peticion, timeout=25):
    global _Siguiente, _Bloqueado
    url = peticion.full_url if hasattr(peticion, "full_url") else str(peticion)
    host = urllib.parse.urlsplit(url).hostname
    if host not in _REQUERIDOS:
        return urllib.request.urlopen(peticion, timeout=timeout)
    ahora = time.monotonic()
    if ahora < _Bloqueado:
        raise CommonsEnfriamiento(
            "Wikimedia limitó las descargas (429); "
            "se omiten más solicitudes esta ejecución"
        )
    if ahora < _Siguiente:
        time.sleep(_Siguiente-ahora)
    _Siguiente = time.monotonic() + _INTERVALO
    try:
        return urllib.request.urlopen(peticion, timeout=timeout)
    except urllib.error.HTTPError as error:
        if error.code in (429, 503):
            # No hacer reintentos encadenados: respetar las cuotas del sitio.
            espera = 90 if error.code == 429 else 30
            try:
                espera = max(espera, int(error.headers.get("Retry-After", "0")))
            except (TypeError, ValueError, AttributeError):
                pass
            _Bloqueado = time.monotonic() + min(300, espera)
            error.close()
            raise CommonsEnfriamiento(
                "Wikimedia devolvió HTTP "
                + str(error.code)
                + "; se activa respaldo local sin más descargas"
            ) from error
        raise
