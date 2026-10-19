
import json
from pathlib import Path

ARCHIVO_HISTORIAL = Path("historial_temas.json")
ARCHIVO_TEMA = Path("guiones/tema_actual.txt")


def main():
    if not ARCHIVO_TEMA.exists():
        raise FileNotFoundError(
            "No se encuentra guiones/tema_actual.txt"
        )

    tema = ARCHIVO_TEMA.read_text(
        encoding="utf-8"
    ).strip()

    if not tema:
        raise RuntimeError("El tema actual esta vacio.")

    if ARCHIVO_HISTORIAL.exists():
        historial = json.loads(
            ARCHIVO_HISTORIAL.read_text(encoding="utf-8")
        )
    else:
        historial = []

    if not isinstance(historial, list):
        raise RuntimeError(
            "historial_temas.json debe contener una lista."
        )

    if tema not in historial:
        historial.append(tema)

    ARCHIVO_HISTORIAL.write_text(
        json.dumps(
            historial,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    print("Tema registrado:", tema)
    print("Total de temas utilizados:", len(historial))


if __name__ == "__main__":
    main()
