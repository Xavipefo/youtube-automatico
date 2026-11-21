#!/usr/bin/env python3
"""AB-46: análisis descriptivo prudente del experimento con/sin minijuego.

Solo lee el registro local; no consulta YouTube, no inventa datos,
no cambia fechas, privacidad ni programación y no decide un ganador causal.
"""
import argparse
import json
from pathlib import Path
from statistics import mean, median

REGISTRO = Path(__file__).resolve().parent / "canales/alerta_binaria/experimento_ab42.json"
METRICAS = (
    "visualizaciones_48h",
    "se_quedaron_pct_48h",
    "duracion_media_s_48h",
)


def _valido(reg):
    if reg.get("excluido_por_control_visual"):
        return False
    if reg.get("privacidad") != "public" or not reg.get("fecha_publica"):
        return False
    if reg.get("asignacion") != "alternancia_por_publicaciones":
        return False
    if reg.get("grupo") not in ("A", "B"):
        return False
    esperado = "con_minijuego" if reg["grupo"] == "A" else "sin_minijuego"
    if reg.get("variante") != esperado:
        return False
    try:
        views, stay, seconds = (float(reg[k]) for k in METRICAS)
    except (KeyError, TypeError, ValueError):
        return False
    return (
        views >= 50 and views.is_integer()
        and 0 <= stay <= 100
        and 0 <= seconds <= float(reg.get("segundos", 0)) + 1
    )


def analizar(datos):
    if not isinstance(datos, dict) or not isinstance(datos.get("registros"), list):
        raise ValueError("AB-46: registro de experimento inválido")
    registros = datos["registros"]
    grupos = {"A": [], "B": []}
    for reg in registros:
        if isinstance(reg, dict) and _valido(reg):
            grupos[reg["grupo"]].append(reg)
    salida = {
        "version": "AB-46",
        "objetivo_por_variante": 7,
        "candidatos_registrados": len(registros),
        "validos": sum(map(len, grupos.values())),
        "descartados_o_pendientes": len(registros) - sum(map(len, grupos.values())),
        "grupos": {},
        "estado": "pendiente_de_datos",
        "conclusion": (
            "No se puede declarar un ganador con vídeos privados, "
            "sin 48 h públicas, excluidos o con métricas incompletas."
        ),
    }
    for clave, items in grupos.items():
        est = {"videos": len(items)}
        if items:
            est.update({
                "vistas_totales": sum(int(x["visualizaciones_48h"]) for x in items),
                "se_quedaron_pct_media_por_video": round(
                    mean(float(x["se_quedaron_pct_48h"]) for x in items), 2
                ),
                "se_quedaron_pct_mediana_por_video": round(
                    median(float(x["se_quedaron_pct_48h"]) for x in items), 2
                ),
                "duracion_media_s_por_video": round(
                    mean(float(x["duracion_media_s_48h"]) for x in items), 2
                ),
            })
        salida["grupos"][clave] = est
    if all(len(grupos[x]) >= 7 for x in ("A", "B")):
        diferencia = (
            salida["grupos"]["A"]["se_quedaron_pct_media_por_video"]
            - salida["grupos"]["B"]["se_quedaron_pct_media_por_video"]
        )
        salida["estado"] = "comparacion_descriptiva_disponible"
        salida["diferencia_A_menos_B_puntos"] = round(diferencia, 2)
        salida["conclusion"] = (
            "Comparación descriptiva de vídeos con 48 horas públicas "
            "y un mínimo de 50 vistas cada uno. No prueba causalidad: "
            "los temas, horarios y audiencias pueden ser diferentes."
        )
    return salida


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--registro", type=Path, default=REGISTRO)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    informe = analizar(json.loads(args.registro.read_text(encoding="utf-8")))
    texto = json.dumps(informe, ensure_ascii=False, indent=2) + "\n"
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
