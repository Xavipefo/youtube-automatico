
import argparse
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
TEMA_ACTUAL = RAIZ / "guiones" / "tema_actual.txt"

CANALES = {
    "dato_nebular": RAIZ / "canales" / "dato_nebular",
    "alerta_binaria": RAIZ / "canales" / "alerta_binaria",
}


def obtener_historial(canal):
    # Compatibilidad con el workflow antiguo
    # de Dato Nebular.
    if canal is None:
        return RAIZ / "historial_temas.json"

    carpeta = CANALES[canal]
    config_path = carpeta / "config.json"

    if not config_path.is_file():
        raise FileNotFoundError(
            f"No existe {config_path}"
        )

    config = json.loads(
        config_path.read_text(encoding="utf-8")
    )

    if config.get("id") != canal:
        raise ValueError(
            "El ID del canal no coincide con "
            "la configuración."
        )

    ruta = (RAIZ / config["historial"]).resolve()
    carpeta = carpeta.resolve()

    if not ruta.is_relative_to(carpeta):
        raise ValueError(
            "El historial debe estar dentro "
            "de la carpeta del canal."
        )

    return ruta


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=list(CANALES),
        default=None,
        help="Canal cuyo historial se actualiza"
    )

    args = parser.parse_args()

    historial_path = obtener_historial(args.canal)

    if not TEMA_ACTUAL.is_file():
        raise FileNotFoundError(
            "No existe guiones/tema_actual.txt"
        )

    tema = TEMA_ACTUAL.read_text(
        encoding="utf-8"
    ).strip()

    if not tema:
        raise RuntimeError(
            "El tema actual está vacío."
        )

    if historial_path.is_file():
        historial = json.loads(
            historial_path.read_text(
                encoding="utf-8"
            )
        )
    else:
        historial = []

    if not isinstance(historial, list):
        raise ValueError(
            "El historial debe contener "
            "una lista JSON."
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

    # CE-90: solo se llama a este registro tras la subida confirmada
    # por el workflow; los fallos de render dejan el tema pendiente.
    if args.canal in CANALES:
        from cola_editorial import retirar
        retirar(args.canal, "short", tema)

    print("Canal:", args.canal or "dato_nebular")
    print("Tema registrado:", tema)
    print("Historial:", historial_path)
    print("Total utilizados:", len(historial))


if __name__ == "__main__":
    main()
