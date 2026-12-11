"""BV-124: GET acotado y enfriamiento independiente de proveedores.
No se aplica a Commons (mantiene su propia política) ni a subidas/dispatch.
No se cambian credenciales, IP, agente ni endpoint para sortear límites.
"""
import time
from datetime import datetime,timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError,URLError

class Enfriamiento(OSError):
    pass

_BLOQUEOS={}
TEMPORALES={500,502,503,504}
MAX_ESPERA=8

def espera_header(headers,defecto):
    valor=headers.get("Retry-After") if headers else None
    if valor is None:return defecto
    try:
        return max(0,int(valor))
    except (ValueError,TypeError):
        try:return max(0,(parsedate_to_datetime(valor)-datetime.now(timezone.utc)).total_seconds())
        except (ValueError,TypeError,OverflowError):return defecto

def leer(proveedor,opener,req,limite,timeout=12,reloj=time.monotonic,dormir=time.sleep):
    if req.get_method()!="GET":raise ValueError("Solo GET idempotente")
    if limite<=0:raise ValueError("Límite inválido")
    if reloj()<_BLOQUEOS.get(proveedor,0):
        raise Enfriamiento("Proveedor en enfriamiento; usar alternativa autorizada")
    for intento in range(2):
        try:
            with opener.open(req,timeout=timeout) as res:
                data=res.read(limite+1)
            if len(data)>limite:raise ValueError("Recurso supera límite")
            return data
        except HTTPError as exc:
            code=exc.code
            espera=espera_header(exc.headers,60 if code==429 else 2)
            exc.close()
            if code==429 or (code==503 and espera>MAX_ESPERA):
                _BLOQUEOS[proveedor]=reloj()+max(1,espera)
                raise Enfriamiento(f"HTTP {code}; respetar espera del proveedor") from None
            if code not in TEMPORALES or intento:
                raise
            if espera>MAX_ESPERA:
                _BLOQUEOS[proveedor]=reloj()+espera
                raise Enfriamiento("Retry-After superior al presupuesto") from None
            dormir(max(1,espera))
        except (TimeoutError,URLError,ConnectionError):
            if intento:raise
            dormir(2)
    raise RuntimeError("GET sin resultado")
