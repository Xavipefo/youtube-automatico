#!/usr/bin/env python3

"""
DN-36.5 - Comprobar horarios y actividad de Shorts.

Lee el calendario real de Dato Nebular para
evitar conflictos con la generacion de documentales.

No genera videos ni publica contenido.
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo


WORKFLOW_SHORTS = Path(
    ".github/workflows/dato_nebular_publicar.yml"
)

WORKFLOWS_ACTIVOS = (
    "dato_nebular_publicar.yml",
    "alerta_binaria_publicar.yml",
)

ESTADOS_ACTIVOS = {
    "queued",
    "in_progress",
    "requested",
    "waiting",
    "pending",
}

ZONA = ZoneInfo("Europe/Madrid")


# ==========================================
# LEER CALENDARIO REAL
# ==========================================

def leer_programaciones(ruta):

    if not ruta.is_file():
        raise RuntimeError(
            f"No existe el workflow: {ruta}"
        )

    contenido = ruta.read_text(
        encoding="utf-8"
    )

    patron = re.compile(
        r"^\s*-\s*cron:\s*['\"]([^'\"]+)['\"]"
        r"\s*(?:\#[^\n]*)?\n"
        r"\s*timezone:\s*['\"]?([^'\"\s#]+)",
        re.MULTILINE,
    )

    coincidencias = patron.findall(
        contenido
    )

    if not coincidencias and not re.search(r"^\s*schedule\s*:",contenido,re.MULTILINE) and re.search(r"^\s*workflow_dispatch\s*:",contenido,re.MULTILINE):
        return []
    if not coincidencias:
        raise RuntimeError(
            "No se encontraron programaciones "
            "con zona horaria."
        )

    programaciones = []

    for cron, zona in coincidencias:

        if zona != "Europe/Madrid":
            raise RuntimeError(
                f"Zona horaria inesperada: {zona}"
            )

        partes = cron.split()

        if len(partes) != 5:
            raise RuntimeError(
                f"Cron no reconocido: {cron}"
            )

        minuto, hora, dia_mes, mes, dias_semana = partes

        if dia_mes != "*" or mes != "*":
            raise RuntimeError(
                f"Cron no semanal: {cron}"
            )

        if not (
            minuto.isdigit()
            and hora.isdigit()
        ):
            raise RuntimeError(
                f"Hora no valida: {cron}"
            )

        minuto = int(minuto)
        hora = int(hora)

        if not (
            0 <= minuto <= 59
            and 0 <= hora <= 23
        ):
            raise RuntimeError(
                f"Hora fuera de rango: {cron}"
            )

        dias = set()

        for dia in dias_semana.split(","):

            if (
                not dia.isdigit()
                or not 0 <= int(dia) <= 7
            ):
                raise RuntimeError(
                    f"Dia no reconocido: {dia}"
                )

            dias.add(
                int(dia) % 7
            )

        programaciones.append(
            (hora, minuto, dias)
        )

    return programaciones


# ==========================================
# CALCULAR EL SIGUIENTE SHORT
# ==========================================

def siguiente_short(ahora, programaciones):

    ahora = ahora.astimezone(ZONA)

    candidatos = []

    for desplazamiento in range(8):

        fecha = (
            ahora.date()
            + timedelta(days=desplazamiento)
        )

        dia_cron = (
            fecha.weekday() + 1
        ) % 7

        for hora, minuto, dias in programaciones:

            if dia_cron not in dias:
                continue

            instante = datetime(
                fecha.year,
                fecha.month,
                fecha.day,
                hora,
                minuto,
                tzinfo=ZONA,
            )

            if instante > ahora:
                candidatos.append(
                    instante
                )

    if not candidatos:
        raise RuntimeError(
            "No se encontro ningun Short futuro."
        )

    return min(candidatos)


# ==========================================
# COMPROBAR WORKFLOWS ACTIVOS
# ==========================================

def comprobar_ejecuciones_activas():

    token = os.getenv(
        "GH_TOKEN", ""
    ).strip()

    repositorio = os.getenv(
        "GH_REPOSITORY", ""
    ).strip()

    if (
        not token
        or not re.fullmatch(
            r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
            repositorio,
        )
    ):
        raise RuntimeError(
            "Faltan GH_TOKEN o GH_REPOSITORY."
        )

    for workflow in WORKFLOWS_ACTIVOS:

        url = (
            "https://api.github.com/repos/"
            f"{repositorio}/actions/workflows/"
            f"{workflow}/runs?per_page=100"
        )

        peticion = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "DatoNebular-DN36",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

        with urllib.request.urlopen(
            peticion,
            timeout=20,
        ) as respuesta:

            datos = json.load(
                respuesta
            )

        activos = [
            ejecucion
            for ejecucion in datos.get(
                "workflow_runs", []
            )
            if ejecucion.get("status")
            in ESTADOS_ACTIVOS
        ]

        if activos:
            raise RuntimeError(
                "Documental bloqueado: "
                f"{workflow} tiene "
                f"{len(activos)} ejecuciones activas."
            )

    print(
        "No hay Shorts activos.",
        flush=True,
    )


# ==========================================
# FUNCION PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--solo-calendario",
        action="store_true",
    )

    parser.add_argument(
        "--minutos-minimos",
        type=int,
        default=105,
    )

    argumentos = parser.parse_args()

    if argumentos.minutos_minimos < 1:
        parser.error(
            "El margen debe ser positivo."
        )

    programaciones = leer_programaciones(
        WORKFLOW_SHORTS
    )

    if not programaciones:
        print("DN-36.5: generación manual; no existe horario automático.")
        if not argumentos.solo_calendario:
            comprobar_ejecuciones_activas()
        return

    ahora = datetime.now(
        ZONA
    )

    proximo = siguiente_short(
        ahora,
        programaciones,
    )

    minutos = (
        proximo - ahora
    ).total_seconds() / 60

    print(
        "Hora actual:",
        ahora.isoformat(),
    )

    print(
        "Siguiente Short:",
        proximo.isoformat(),
    )

    print(
        "Minutos disponibles:",
        round(minutos, 1),
    )

    if argumentos.solo_calendario:

        print(
            "Verificacion del calendario completada."
        )

        print(
            "No se han generado videos."
        )

        return

    if minutos < argumentos.minutos_minimos:

        raise RuntimeError(
            "Documental bloqueado: "
            "demasiado cerca del proximo Short."
        )

    comprobar_ejecuciones_activas()

    print(
        "DN-36.5: documental autorizado.",
        flush=True,
    )


if __name__ == "__main__":

    try:
        main()

    except (
        RuntimeError,
        OSError,
        ValueError,
        urllib.error.URLError,
    ) as error:

        print(
            f"DN-36.5: {error}",
            file=sys.stderr,
        )

        sys.exit(1)
