
import argparse
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ARCHIVO_TEMA = RAIZ / "guiones/tema_actual.txt"


def obtener_historial(canal):
    if canal is None:
        # Compatibilidad con Dato Nebular original
        return RAIZ / "historial_temas.json"

    config_path = RAIZ / "canales" / canal / "config.json"

    if not config_path.is_file():
        raise FileNotFoundError(
            f"No existe la configuración: {config_path}"
        )

    config = json.loads(
        config_path.read_text(encoding="utf-8")
    )

    if config.get("id") != canal:
        raise ValueError("Configuración de canal incorrecta")

    ruta = (RAIZ / config["historial"]).resolve()

    if not ruta.is_relative_to(RAIZ):
        raise ValueError("Ruta de historial no permitida")

    return ruta


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=["dato_nebular", "alerta_binaria"],
        default=None
    )

    args = parser.parse_args()

    historial_path = obtener_historial(args.canal)

    if not ARCHIVO_TEMA.is_file():
        raise FileNotFoundError(
            "No existe guiones/tema_actual.txt"
        )

    tema = ARCHIVO_TEMA.read_text(
        encoding="utf-8"
    ).strip()

    if not tema:
        raise RuntimeError("El tema actual está vacío")

    if historial_path.is_file():
        historial = json.loads(
            historial_path.read_text(encoding="utf-8")
        )
    else:
        historial = []

    if not isinstance(historial, list):
        raise ValueError(
            "El historial debe ser una lista JSON"
        )

    if tema not in historial:
        historial.append(tema)

    historial_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    historial_path.write_text(
        json.dumps(
            historial,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print("Canal:", args.canal or "dato_nebular_original")
    print("Tema registrado:", tema)
    print("Historial:", historial_path)
    print("Total de temas utilizados:", len(historial))


if __name__ == "__main__":
    main()
