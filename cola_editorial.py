"""Colas editoriales por canal y formato (CE-90).

Los catálogos siguen siendo la fuente de contenido. Cada cola mantiene SOLO
la prioridad de los pendientes. Nunca se consume una reserva por render fallido;
solo se retira tras tener constancia de una subida privada a YouTube.
"""
import json
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
VALIDOS = ("dato_nebular", "alerta_binaria")
FORMATOS = ("short", "largo")


def ruta_cola(canal, formato, base=None):
    if canal not in VALIDOS or formato not in FORMATOS:
        raise ValueError("Canal o formato desconocido")
    return (Path(base) if base is not None else BASE) / "canales" / canal / (
        "cola_shorts.json" if formato == "short" else "cola_documentales.json"
    )


def clave(item):
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        return str(item.get("id") or item.get("tema_id") or "").strip()
    return ""


def historial_ids(historial):
    if not isinstance(historial, list):
        raise ValueError("Historial corrupto")
    return {clave(x) for x in historial if clave(x)}


def leer_cola(canal, formato, base=None):
    path = ruta_cola(canal, formato, base)
    if not path.is_file():
        return None  # Retrocompatibilidad con pruebas y proyectos anteriores
    valores = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(valores, list):
        raise ValueError("Cola editorial inválida: " + str(path))
    llaves = [clave(item) for item in valores]
    if any(not item for item in llaves) or len(set(llaves)) != len(llaves):
        raise ValueError("Temas vacíos o repetidos en cola: " + str(path))
    return llaves


def pendientes(canal, formato, catalogo, historial, base=None, reservados=None):
    disponibles = {clave(x) for x in catalogo if clave(x)}
    usados = historial_ids(historial)
    apartados = set(reservados or [])
    cola = leer_cola(canal, formato, base)
    if cola is None:
        cola = [clave(x) for x in catalogo]
    return [x for x in cola if x in disponibles and x not in usados and x not in apartados]


def elegir(canal, formato, catalogo, historial, solicitado="", base=None,
          reservados=None):
    catalogo_por_id = {clave(x): x for x in catalogo if clave(x)}
    usados = historial_ids(historial)
    if solicitado:
        if solicitado not in catalogo_por_id or solicitado in usados:
            raise ValueError("Tema solicitado inexistente o ya utilizado")
        if solicitado in set(reservados or []):
            raise ValueError("Tema ya reservado por otra ejecución")
        return catalogo_por_id[solicitado]
    candidatos = pendientes(canal, formato, catalogo, historial, base, reservados)
    if not candidatos:
        raise RuntimeError(
            "Cola editorial sin temas elegibles: " + canal + "/" + formato
            + "; no repetir ni improvisar un tema")
    return catalogo_por_id[candidatos[0]]


def retirar(canal, formato, tema, base=None):
    """Retira un ID de su cola, conservándolo en el historial por separado.

    Idempotente: si otra ejecución ya lo retiró, no hay daño ni resubida.
    La operación debe llamarse EXCLUSIVAMENTE tras confirmación privada.
    """
    path = ruta_cola(canal, formato, base)
    if not path.exists():
        return False
    queue = leer_cola(canal, formato, base)
    if tema not in queue:
        return False
    siguiente = [x for x in queue if x != tema]
    temporal = path.with_suffix(path.suffix + ".tmp")
    temporal.write_text(
        json.dumps(siguiente, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    os.replace(temporal, path)
    return True


def estado(canal, formato, catalogo, historial, base=None):
    lista = pendientes(canal, formato, catalogo, historial, base)
    return {"canal": canal, "formato": formato,
            "pendientes": len(lista), "siguientes": lista[:5]}
