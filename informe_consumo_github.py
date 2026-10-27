"""Fase 13: informe manual de tiempos de GitHub Actions.

Consulta exclusivamente las ejecuciones de workflows de este repositorio.
NO consulta YouTube Analytics, NO publica, NO edita workflows.
Las duraciones son aproximaciones basadas en fechas de jobs, NO facturación.
"""

import csv
import io
import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path


# ==========================================
# CONFIGURACIÓN
# ==========================================

SALIDA = Path("informes_dato_nebular")

WORKFLOWS = {
    "dato_nebular_publicar.yml": "Dato Nebular - Shorts",
    "dato_nebular_documentales.yml": "Dato Nebular - Documentales",
    "alerta_binaria_publicar.yml": "Alerta Binaria - Shorts",
}

CUOTA_REFERENCIA = int(
    os.getenv("CUOTA_REFERENCIA_MINUTOS", "2000")
)

PAGINAS_MAXIMAS = 10


# ==========================================
# FECHAS
# ==========================================

def fecha_iso(valor):

    if not valor:
        return None

    return datetime.fromisoformat(
        valor.replace("Z", "+00:00")
    )


def diferencia_minutos(inicio, fin):

    a = fecha_iso(inicio)
    b = fecha_iso(fin)

    if a is None or b is None or b < a:
        return None

    return (
        b - a
    ).total_seconds() / 60


# ==========================================
# CONSULTAR API DE GITHUB
# ==========================================

def obtener_json(
    ruta,
    parametros=None,
    permitir_404=False
):

    base = "https://api.github.com" + ruta

    if parametros:
        base += "?" + urllib.parse.urlencode(parametros)

    peticion = urllib.request.Request(
        base,
        headers={
            "Authorization": (
                "Bearer " + os.environ["GH_TOKEN"]
            ),
            "Accept": "application/vnd.github+json",
            "User-Agent": "DatoNebular-Informe-Consumo/1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        }
    )

    for intento in range(3):

        try:

            with urllib.request.urlopen(
                peticion,
                timeout=30
            ) as respuesta:

                return json.load(respuesta)

        except urllib.error.HTTPError as error:

            if error.code == 404 and permitir_404:
                return None

            if (
                error.code in (429, 500, 502, 503, 504)
                and intento < 2
            ):

                time.sleep(2 ** intento)
                continue

            raise RuntimeError(
                f"GitHub API devolvio HTTP {error.code} "
                f"al consultar {ruta}. "
                "Comprueba el permiso actions: read."
            ) from error

        except (
            urllib.error.URLError,
            TimeoutError
        ) as error:

            if intento < 2:
                time.sleep(2 ** intento)
                continue

            raise RuntimeError(
                f"Fallo de red al consultar {ruta}: {error}"
            ) from error


# ==========================================
# RECUPERAR EJECUCIONES
# ==========================================

def listar_ejecuciones(
    repositorio,
    workflow,
    desde,
    hasta,
    avisos
):

    ruta = (
        f"/repos/{repositorio}/actions/workflows/"
        f"{urllib.parse.quote(workflow, safe='')}/runs"
    )

    resultados = []

    for pagina in range(
        1,
        PAGINAS_MAXIMAS + 1
    ):

        datos = obtener_json(
            ruta,
            {
                "created": (
                    desde.date().isoformat()
                    + ".."
                    + hasta.date().isoformat()
                ),
                "per_page": 100,
                "page": pagina,
            },
            permitir_404=True,
        )

        if datos is None:

            avisos.append(
                f"No se encontro el workflow "
                f"{workflow} en la API."
            )

            return []

        lote = datos.get(
            "workflow_runs",
            []
        )

        resultados.extend(lote)

        if len(lote) < 100:
            break

    else:

        avisos.append(
            f"Se alcanzo el limite de "
            f"{PAGINAS_MAXIMAS * 100} "
            f"ejecuciones al consultar {workflow}: "
            "informe parcial."
        )

    return resultados


# ==========================================
# RECUPERAR TRABAJOS
# ==========================================

def listar_jobs(
    repositorio,
    run_id,
    avisos
):

    ruta = (
        f"/repos/{repositorio}/actions/runs/"
        f"{run_id}/jobs"
    )

    trabajos = []

    for pagina in range(
        1,
        PAGINAS_MAXIMAS + 1
    ):

        datos = obtener_json(
            ruta,
            {
                "filter": "all",
                "per_page": 100,
                "page": pagina,
            }
        )

        lote = datos.get(
            "jobs",
            []
        )

        trabajos.extend(lote)

        if len(lote) < 100:
            break

    else:

        avisos.append(
            f"El run {run_id} tiene demasiados jobs: "
            "datos parciales."
        )

    return trabajos


# ==========================================
# ESTADÍSTICAS
# ==========================================

def cuantiles(lista):

    if not lista:
        return 0.0, 0.0

    lista = sorted(lista)

    posicion = (
        math.ceil(0.90 * len(lista)) - 1
    )

    return (
        round(statistics.mean(lista), 2),
        round(lista[max(0, posicion)], 2)
    )


def agregar_tiempo(registros):

    return round(
        sum(
            r["minutos_estimados"]
            for r in registros
        ),
        2
    )


# ==========================================
# RESUMEN POR CANAL
# ==========================================

def resumen_por_canal(registros):

    resumen = {}

    for archivo, nombre in WORKFLOWS.items():

        elementos = [
            r for r in registros
            if r["workflow"] == archivo
        ]

        duraciones = [
            r["minutos_estimados"]
            for r in elementos
        ]

        media, p90 = cuantiles(
            duraciones
        )

        resumen[archivo] = {
            "canal": nombre,

            "ejecuciones_terminadas": len(elementos),

            "correctas": sum(
                r["resultado"] == "success"
                for r in elementos
            ),

            "fallidas": sum(
                r["resultado"] == "failure"
                for r in elementos
            ),

            "canceladas": sum(
                r["resultado"] == "cancelled"
                for r in elementos
            ),

            "minutos_estimados": agregar_tiempo(
                elementos
            ),

            "media_minutos_por_ejecucion": media,

            "p90_minutos_por_ejecucion": p90,
        }

    return resumen


# ==========================================
# GENERAR INFORME MARKDOWN
# ==========================================

def elaborar_markdown(informe):

    bloques = [
        "# Dato Nebular — Informe de GitHub Actions",
        "",

        f"Fecha: **{informe['fecha_generacion_utc']}**",

        f"Repositorio: `{informe['repositorio']}`",

        "",

        "**IMPORTANTE:** son duraciones observadas "
        "de los jobs (aproximaciones), no minutos "
        "facturados. El informe solo incluye los "
        "tres workflows indicados de este repositorio. "
        "No incluye otros repositorios ni trabajos "
        "no consultados.",

        "",

        "## Mes en curso (UTC)",

        "",

        "| Workflow | Ejecuciones | Correctas | "
        "Fallidas | Min estimados | Media | P90 |",

        "|---|---:|---:|---:|---:|---:|---:|",
    ]

    for _, dato in informe[
        "mes_actual"
    ]["por_workflow"].items():

        bloques.append(
            f"| {dato['canal']} "
            f"| {dato['ejecuciones_terminadas']} "
            f"| {dato['correctas']} "
            f"| {dato['fallidas']} "
            f"| {dato['minutos_estimados']:.1f} "
            f"| {dato['media_minutos_por_ejecucion']:.1f} "
            f"| {dato['p90_minutos_por_ejecucion']:.1f} |"
        )

    bloques += [
        "",

        f"**Total analizado este mes:** "
        f"{informe['mes_actual']['total_minutos_estimados']:.1f} "
        "minutos.",

        f"**Proyección orientativa fin de mes:** "
        f"{informe['mes_actual']['proyeccion_mes_minutos']:.1f} "
        "minutos si se mantiene el ritmo "
        "(no es un pronóstico de facturación).",

        f"**Cuota de referencia configurable:** "
        f"{informe['cuota_referencia_minutos']} "
        "minutos; no se ha leído el plan real "
        "ni la facturación.",

        "",

        "## Últimos 30 días (UTC)",

        "",

        "| Workflow | Ejecuciones | "
        "Min estimados | Media por ejecución |",

        "|---|---:|---:|---:|",
    ]

    for _, dato in informe[
        "ultimos_30_dias"
    ]["por_workflow"].items():

        bloques.append(
            f"| {dato['canal']} "
            f"| {dato['ejecuciones_terminadas']} "
            f"| {dato['minutos_estimados']:.1f} "
            f"| {dato['media_minutos_por_ejecucion']:.1f} |"
        )

    bloques += [
        "",

        "## Etapas que más tiempo consumieron "
        "(últimos 30 días)",

        "",

        "| Workflow / etapa | Veces | "
        "Total min | Media min |",

        "|---|---:|---:|---:|",
    ]

    for paso in informe["etapas_costosas"][:15]:

        bloques.append(
            f"| {paso['canal']} / "
            f"{paso['etapa'].replace('|', '/')} "
            f"| {paso['veces']} "
            f"| {paso['total_minutos']:.1f} "
            f"| {paso['media_minutos']:.1f} |"
        )

    if not informe["etapas_costosas"]:

        bloques.append(
            "| Sin datos | 0 | 0 | 0 |"
        )

    bloques += [
        "",

        "## Incidencias y límites",

        "",
    ]

    if informe["avisos"]:

        bloques.extend(
            "- " + aviso
            for aviso in informe["avisos"]
        )

    else:

        bloques.append(
            "- No se han detectado incidencias "
            "en la recopilación."
        )

    bloques += [
        "",

        "Para el consumo facturado consulta "
        "**GitHub → Settings → Billing & licensing** "
        "del propietario de la cuenta. "
        "Este informe no consulta el apartado "
        "de facturación.",

        "Para comparar estas ejecuciones "
        "con visitas y retención, exporta "
        "manualmente los datos de YouTube Studio "
        "y compártelos junto al CSV.",
    ]

    return "\n".join(
        bloques
    ) + "\n"


# ==========================================
# GUARDAR CSV
# ==========================================

def escribir_csv(registros, ruta):

    columnas = [
        "workflow",
        "canal",
        "id_ejecucion",
        "fecha_creacion_utc",
        "resultado",
        "jobs_completos",
        "minutos_estimados",
        "url_ejecucion",
    ]

    with ruta.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as archivo:

        escritor = csv.DictWriter(
            archivo,
            fieldnames=columnas,
            extrasaction="ignore"
        )

        escritor.writeheader()
        escritor.writerows(registros)


# ==========================================
# PROGRAMA PRINCIPAL
# ==========================================

def main():

    repositorio = os.environ.get(
        "GITHUB_REPOSITORY",
        ""
    ).strip()

    if (
        not repositorio
        or not os.environ.get("GH_TOKEN")
        or "/" not in repositorio
    ):

        raise RuntimeError(
            "Faltan GITHUB_REPOSITORY o GH_TOKEN"
        )

    ahora = datetime.now(
        timezone.utc
    )

    inicio_mes = ahora.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    inicio_30 = (
        ahora - timedelta(days=30)
    )

    desde = min(
        inicio_mes,
        inicio_30
    )

    registros = []
    etapas = defaultdict(list)
    avisos = []
    pendientes = 0

    # ======================================
    # ANALIZAR CADA WORKFLOW
    # ======================================

    for workflow, canal in WORKFLOWS.items():

        ejecuciones = listar_ejecuciones(
            repositorio,
            workflow,
            desde,
            ahora,
            avisos
        )

        print(
            f"Consultando {canal}: "
            f"{len(ejecuciones)} ejecuciones",
            flush=True
        )

        for ejecucion in ejecuciones:

            fecha = fecha_iso(
                ejecucion.get("created_at")
            )

            if (
                not fecha
                or fecha < desde
                or fecha > ahora
            ):
                continue

            if ejecucion.get("status") != "completed":

                pendientes += 1
                continue

            jobs = listar_jobs(
                repositorio,
                ejecucion["id"],
                avisos
            )

            minutos_run = 0.0
            completos = 0

            # ==================================
            # DURACIÓN REAL DE LOS JOBS
            # ==================================

            for job in jobs:

                duracion = diferencia_minutos(
                    job.get("started_at"),
                    job.get("completed_at")
                )

                if duracion is None:
                    continue

                completos += 1
                minutos_run += duracion

                # ==================================
                # DURACIÓN DE CADA ETAPA
                # ==================================

                if fecha >= inicio_30:

                    for etapa in job.get(
                        "steps",
                        []
                    ):

                        segundos = diferencia_minutos(
                            etapa.get("started_at"),
                            etapa.get("completed_at")
                        )

                        if segundos is not None:

                            clave = (
                                canal,
                                str(
                                    etapa.get("name")
                                    or "Etapa"
                                )
                            )

                            etapas[clave].append(
                                segundos
                            )

            if not completos:

                avisos.append(
                    f"Run {ejecucion['id']}: "
                    "sin jobs con tiempos completos."
                )

            registros.append({
                "workflow": workflow,
                "canal": canal,

                "id_ejecucion": ejecucion["id"],

                "fecha_creacion_utc": fecha.isoformat(),

                "resultado": (
                    ejecucion.get("conclusion")
                    or "desconocido"
                ),

                "jobs_completos": completos,

                "minutos_estimados": round(
                    minutos_run,
                    3
                ),

                "url_ejecucion": ejecucion.get(
                    "html_url",
                    ""
                ),
            })

    # ======================================
    # SEPARAR PERIODOS
    # ======================================

    actuales = [
        r for r in registros
        if fecha_iso(
            r["fecha_creacion_utc"]
        ) >= inicio_mes
    ]

    ultimos = [
        r for r in registros
        if fecha_iso(
            r["fecha_creacion_utc"]
        ) >= inicio_30
    ]

    # ======================================
    # CONSUMO MENSUAL
    # ======================================

    minutos_mes = agregar_tiempo(
        actuales
    )

    dias_transcurridos = max(
        1.0,
        (
            ahora - inicio_mes
        ).total_seconds() / 86400
    )

    proximo_mes = (
        inicio_mes.replace(day=28)
        + timedelta(days=4)
    ).replace(day=1)

    dias_mes = (
        proximo_mes - inicio_mes
    ).days

    estimacion = round(
        minutos_mes
        * dias_mes
        / dias_transcurridos,
        1
    )

    # ======================================
    # IDENTIFICAR ETAPAS COSTOSAS
    # ======================================

    mas_caras = []

    for (canal, paso), minutos in etapas.items():

        mas_caras.append({
            "canal": canal,
            "etapa": paso,
            "veces": len(minutos),

            "total_minutos": round(
                sum(minutos),
                2
            ),

            "media_minutos": round(
                statistics.mean(minutos),
                2
            ),
        })

    mas_caras.sort(
        key=lambda x: x["total_minutos"],
        reverse=True
    )

    # ======================================
    # AVISOS
    # ======================================

    if pendientes:

        avisos.append(
            f"{pendientes} ejecuciones en curso "
            "no sumadas."
        )

    if minutos_mes > CUOTA_REFERENCIA * 0.7:

        avisos.append(
            "El total observado en estos workflows "
            "supera el 70 % de la cuota de referencia; "
            "revisa la facturación real."
        )

    if estimacion > CUOTA_REFERENCIA:

        avisos.append(
            "La proyección orientativa supera "
            "la cuota de referencia. "
            "NO equivale a un cargo ni incluye "
            "otros repositorios."
        )

    # ======================================
    # INFORME FINAL
    # ======================================

    informe = {
        "fecha_generacion_utc": ahora.isoformat(),

        "repositorio": repositorio,

        "cuota_referencia_minutos": CUOTA_REFERENCIA,

        "metodo": (
            "suma de duraciones de jobs; "
            "NO minutos facturados"
        ),

        "mes_actual": {
            "desde": inicio_mes.isoformat(),

            "total_minutos_estimados": minutos_mes,

            "proyeccion_mes_minutos": estimacion,

            "por_workflow": resumen_por_canal(
                actuales
            ),
        },

        "ultimos_30_dias": {
            "desde": inicio_30.isoformat(),

            "total_minutos_estimados": agregar_tiempo(
                ultimos
            ),

            "por_workflow": resumen_por_canal(
                ultimos
            ),
        },

        "etapas_costosas": mas_caras,

        "avisos": avisos,
    }

    # ======================================
    # GUARDAR INFORMES
    # ======================================

    SALIDA.mkdir(
        parents=True,
        exist_ok=True
    )

    (
        SALIDA / "informe_consumo.json"
    ).write_text(
        json.dumps(
            informe,
            indent=2,
            ensure_ascii=False
        ) + "\n",
        encoding="utf-8"
    )

    informe_md = elaborar_markdown(
        informe
    )

    (
        SALIDA / "resumen_consumo.md"
    ).write_text(
        informe_md,
        encoding="utf-8"
    )

    escribir_csv(
        sorted(
            registros,
            key=lambda x: x["fecha_creacion_utc"],
            reverse=True
        ),
        SALIDA / "ejecuciones.csv"
    )

    print(informe_md)

    # ======================================
    # MOSTRAR EN GITHUB ACTIONS
    # ======================================

    ruta_resumen = os.environ.get(
        "GITHUB_STEP_SUMMARY"
    )

    if ruta_resumen:

        with open(
            ruta_resumen,
            "a",
            encoding="utf-8"
        ) as salida:

            salida.write(
                informe_md
            )


# ==========================================
# EJECUTAR
# ==========================================

if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print(
            f"ERROR: {error}",
            file=sys.stderr
        )

        raise SystemExit(1)
