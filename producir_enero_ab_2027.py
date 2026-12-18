"""Lote AB 4-10 enero 2027: exclusivamente Shorts autorizados y privados.

No produce CES futuro, no incluye DN ni vídeos largos. Los bancos se reservan
con AB-80 y la licencia se audita en el workflow individual antes del modelo.
"""
import argparse
import base64
import json
import os
import subprocess
from pathlib import Path
from despacho_resistente_dn111 import enviar_lote

MANIFIESTO = Path("planes/manifest_short_2027_01_04_10.json")
CATALOGO = Path("canales/alerta_binaria/temas.json")
CONFIG = Path("canales/alerta_binaria/config.json")
PRIMER_TEMA_SOLICITADO_APARTE = "Qué debes comprobar antes de conectar una cámara inteligente"
FLUJO = "alerta_binaria_publicar.yml"


def validar_plan():
    plan = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))
    if not (plan.get("inicio") == "2027-01-04" and plan.get("fin") == "2027-01-10"
            and plan.get("formato") == "short" and plan.get("privacidad") == "private"
            and plan.get("publicacion_automatica") is False
            and plan.get("publicidad") is False and plan.get("afiliacion") is False):
        raise ValueError("AB-ENERO: manifiesto no es exclusivamente privado/sin publicidad")
    if config.get("id") != "alerta_binaria" or config.get("publicacion_habilitada") is not False:
        raise ValueError("AB-ENERO: configuracion insegura del canal")
    if not isinstance(catalogo, list) or not isinstance(plan.get("slots"), list):
        raise ValueError("AB-ENERO: catalogo o slots invalidos")
    if len(plan["slots"]) != 44 or any(not isinstance(s.get("tema"), str) or not s["tema"].strip()
                                       for s in plan["slots"]):
        raise ValueError("AB-ENERO: calendario incorrecto")
    ab = [s for s in plan["slots"] if s["canal"] == "alerta_binaria"]
    if len(ab) != 21 or any(s["estado"] not in ("pendiente_preflight", "pendiente_evento") for s in ab):
        raise ValueError("AB-ENERO: 21 temas o estados no coinciden")
    if len([s for s in ab if s["estado"] == "pendiente_evento"]) != 2:
        raise ValueError("AB-ENERO: se requiere excluir los dos temas CES")
    pendientes = [s["tema"] for s in ab if s["estado"] == "pendiente_preflight"]
    if len(pendientes) != 19 or len(set(pendientes)) != 19:
        raise ValueError("AB-ENERO: 19 temas seguros o unicidad incorrecta")
    if pendientes[0] != PRIMER_TEMA_SOLICITADO_APARTE:
        raise ValueError("AB-ENERO: el primer tema no coincide con la solicitud ya lanzada")
    if not all(t in catalogo for t in pendientes):
        raise ValueError("AB-ENERO: temas aprobados ausentes del catalogo")
    print("AB-ENERO: 44 slots, 21 AB, 19 candidatos, 2 CES bloqueados; 1 solicitud previa excluida.", flush=True)
    return pendientes[1:]


def historial_remoto():
    repo = os.environ.get("GH_REPO", "")
    if repo != "Xavipefo/youtube-automatico":
        raise RuntimeError("AB-ENERO: repositorio no autorizado")
    ruta = f"repos/{repo}/contents/canales/alerta_binaria/historial_temas.json?ref=main"
    r = subprocess.run(["gh", "api", ruta], capture_output=True, text=True, check=True)
    data = json.loads(r.stdout)
    historial = json.loads(base64.b64decode(data["content"]))
    if not isinstance(historial, list):
        raise RuntimeError("AB-ENERO: historial no valido; detener")
    return set(x if isinstance(x, str) else x.get("id") for x in historial)


def producir(inicio, cantidad):
    temas = validar_plan()
    if inicio < 0 or cantidad < 1 or inicio + cantidad > len(temas):
        raise ValueError("AB-ENERO: segmento fuera de los 18 temas seleccionados")
    bloque = temas[inicio:inicio + cantidad]
    usados = historial_remoto()
    por_generar = [t for t in bloque if t not in usados]
    print("AB-ENERO: segmento", inicio, cantidad, "pendientes", json.dumps(por_generar, ensure_ascii=False), flush=True)
    if por_generar:
        try:
            enviar_lote({"canal": "alerta_binaria", "formato": "short",
                         "workflow": FLUJO, "input_key": "tema_prueba",
                         "temas": por_generar})
        except RuntimeError as error:
            if "vídeos no completados; revisar sin repetir automáticamente:" not in str(error):
                raise
            print("::warning::" + str(error), flush=True)
    nuevos = historial_remoto()
    print("AB-ENERO: registrados", sum(t in nuevos for t in bloque), "/", len(bloque),
          "sin reintentar subidas fallidas o inciertas", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--validar", action="store_true")
    parser.add_argument("--inicio", type=int, default=0)
    parser.add_argument("--cantidad", type=int, default=6)
    args = parser.parse_args()
    if args.validar:
        validar_plan()
    else:
        producir(args.inicio, args.cantidad)
