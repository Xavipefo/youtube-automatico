#!/usr/bin/env python3
"""DN/AB-50: planifica y despacha lotes PRIVADOS desde GitHub Actions.

Nunca publica contenido, ni ejecuta vídeos localmente. Los generadores
individuales conservan sus controles y sus propias colas de concurrencia.
Las reservas expiran tras 24 h para no bloquear indefinidamente un tema.
"""
import argparse
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
OPCIONES = {
    ("dato_nebular", "short"): (
        "canales/dato_nebular/temas.json",
        "canales/dato_nebular/historial_temas.json",
        "dato_nebular_publicar.yml",
        "tema_prueba",
        6,
    ),
    ("alerta_binaria", "short"): (
        "canales/alerta_binaria/temas_revisados.json",
        "canales/alerta_binaria/historial_temas.json",
        "alerta_binaria_publicar.yml",
        "tema_prueba",
        6,
    ),
    ("dato_nebular", "largo"): (
        "canales/dato_nebular/temas_largos.json",
        "canales/dato_nebular/historial_largos.json",
        "dato_nebular_documentales.yml",
        "tema_id",
        3,
    ),
    ("alerta_binaria", "largo"): (
        "canales/alerta_binaria/temas_largos.json",
        "canales/alerta_binaria/historial_largos.json",
        "alerta_binaria_largos.yml",
        "tema_id",
        3,
    ),
}
CADUCIDAD_HORAS = 24


def leer(ruta):
    datos = json.loads((BASE / ruta).read_text(encoding="utf-8"))
    if not isinstance(datos, list):
        raise ValueError("El catálogo/historial debe ser una lista: " + ruta)
    return datos


def clave(elemento, formato):
    if isinstance(elemento, str):
        return elemento.strip()
    if formato == "short":
        raise ValueError("Los catálogos de Shorts deben usar temas como texto")
    if not isinstance(elemento, dict) or not isinstance(elemento.get("id"), str):
        raise ValueError("Documental largo sin identificador")
    return elemento["id"].strip()


def nombres_disponibles(canal, formato, ahora=None):
    ahora = ahora or datetime.now(timezone.utc)
    catalogo, historial, _, _, _ = OPCIONES[(canal, formato)]
    valores = [clave(x, formato) for x in leer(catalogo)]
    if len(valores) != len(set(valores)) or any(not v for v in valores):
        raise ValueError("Catálogo vacío, con temas duplicados o mal formados")
    usados = {clave(x, formato) for x in leer(historial)}
    reservados_ruta = BASE / "canales" / canal / "reservas_lotes.json"
    reservas = json.loads(reservados_ruta.read_text(encoding="utf-8")) if reservados_ruta.exists() else []
    if not isinstance(reservas, list):
        raise ValueError("Reservas corruptas")
    activas = []
    for registro in reservas:
        if not isinstance(registro, dict):
            continue
        try:
            instante = datetime.fromisoformat(registro["creado_utc"].replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError):
            continue
        if instante.tzinfo is not None and ahora - instante < timedelta(hours=CADUCIDAD_HORAS):
            activas.append(registro)
    pendientes = {x.get("tema") for x in activas if x.get("formato") == formato}
    # CE-90: respetar el orden persistente de la cola, no del catálogo.
    from cola_editorial import pendientes as cola_pendientes, leer_cola
    if leer_cola(canal, formato, base=BASE) is not None:
        lista = cola_pendientes(canal, formato, leer(catalogo),
                               leer(historial), base=BASE, reservados=pendientes)
    else:
        lista = [x for x in valores if x not in usados and x not in pendientes]
    return lista, activas


def planificar(canal, formato, cantidad, temas="", ahora=None):
    if (canal, formato) not in OPCIONES:
        raise ValueError("Canal o formato inválido")
    _, _, workflow, input_key, limite = OPCIONES[(canal, formato)]
    if not isinstance(cantidad, int) or not 1 <= cantidad <= limite:
        raise ValueError(f"La cantidad debe estar entre 1 y {limite}")
    disponibles, activas = nombres_disponibles(canal, formato, ahora)
    if temas and temas.strip():
        elegidos = [x.strip() for x in temas.split("|")]
        if len(elegidos) != cantidad:
            raise ValueError("Indica exactamente tantos temas como cantidad solicitada")
        if len(set(elegidos)) != cantidad or any(not x or x not in disponibles for x in elegidos):
            raise ValueError("Hay temas repetidos, usados, reservados o fuera del catálogo")
    else:
        elegidos = disponibles[:cantidad]
        if len(elegidos) != cantidad:
            raise ValueError("No quedan suficientes temas nuevos en el catálogo")
    return {
        "canal": canal, "formato": formato, "cantidad": cantidad,
        "workflow": workflow, "input_key": input_key,
        "temas": elegidos, "reservas_anteriores": activas,
        "privacidad": "private", "publicar_automaticamente": False,
    }


def preparar_reservas(plan, ahora=None):
    ahora = ahora or datetime.now(timezone.utc)
    ruta = BASE / "canales" / plan["canal"] / "reservas_lotes.json"
    guardadas = list(plan["reservas_anteriores"])
    for tema in plan["temas"]:
        guardadas.append({
            "tema": tema, "formato": plan["formato"],
            "creado_utc": ahora.isoformat(),
            "estado": "solicitado_privado",
        })
    ruta.write_text(json.dumps(guardadas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta


def despachar(plan, runner=subprocess.run):
    if os.getenv("BATCH_CONFIRM") != "GENERAR_PRIVADO":
        raise PermissionError("Falta confirmación explícita de subida PRIVADA")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", os.getenv("GH_REPO", "")):
        raise RuntimeError("GH_REPO ausente o inválido")
    if not os.getenv("GH_TOKEN"):
        raise RuntimeError("GH_TOKEN ausente")
    # Los Shorts se ejecutan en serie: GitHub conserva como máximo un
    # pendiente por grupo de concurrencia. No encolar seis de golpe.
    if plan["formato"]=="short" and os.getenv("GITHUB_RUN_ID"):
        from despacho_resistente_dn111 import enviar_lote
        return enviar_lote(plan,runner=runner)
    lanzados = []
    for tema in plan["temas"]:
        comando = [
            "gh", "workflow", "run", plan["workflow"], "--ref", "main",
            "-f", plan["input_key"] + "=" + tema,
        ]
        if plan["canal"] == "alerta_binaria" and plan["formato"] == "short":
            comando += ["-f", "modo_minijuego=sin"]
        result = runner(comando, check=False, text=True, capture_output=True)
        if result.returncode:
            raise RuntimeError(
                f"Despachados {len(lanzados)}/{len(plan['temas'])}. "
                f"Error al solicitar {tema!r}: {result.stderr[-400:]}"
            )
        lanzados.append(tema)
    return lanzados


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--canal", choices=("dato_nebular", "alerta_binaria"), required=True)
    p.add_argument("--formato", choices=("short", "largo"), required=True)
    p.add_argument("--cantidad", required=True, type=int)
    p.add_argument("--temas", default="", help="Temas exactos separados por |; vacío = autoselección")
    p.add_argument("--plan", default="lote_privado_plan.json")
    p.add_argument("--preparar", action="store_true")
    p.add_argument("--despachar", action="store_true")
    a = p.parse_args()
    ruta = Path(a.plan)
    if a.despachar:
        plan = json.loads(ruta.read_text(encoding="utf-8"))
        enviados = despachar(plan)
        print(json.dumps({"solicitudes": enviados, "privacidad": "private"}, ensure_ascii=False))
        return
    plan = planificar(a.canal, a.formato, a.cantidad, a.temas)
    if a.preparar:
        preparar_reservas(plan)
    ruta.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in plan.items() if k != "reservas_anteriores"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
