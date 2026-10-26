"""Guiones de documentales de Dato Nebular (independiente de Shorts).

Qwen3/llama.cpp genera nueve secciones. Pide capitulos de 185-255 palabras,
pero admite un margen razonable para no desechar contenido bueno por 4 palabras.
La duracion definitiva se valida y ajusta despues con Piper.
"""

import json
import os
import random
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
TEMAS = RAIZ / "canales/dato_nebular/temas_largos.json"
HISTORIAL = RAIZ / "canales/dato_nebular/historial_largos.json"
TRABAJO = RAIZ / "videos_largos/trabajo"
MODELO = RAIZ / "modelo.gguf"
LLAMA = RAIZ / "llama.cpp/build/bin/llama-cli"

# Solicitamos 185-255, pero aceptamos 160-270 (evita descartes por 4 palabras).
RANGOS = {"apertura": (80, 145, 72, 155),
          "capitulo": (185, 255, 160, 270),
          "cierre": (85, 145, 72, 155)}
MAX_INTENTOS = 3
MIN_TOTAL = 1200
MAX_TOTAL = 2200


def leer_json(ruta, defecto=None):
    if not ruta.is_file():
        if defecto is not None:
            return defecto
        raise FileNotFoundError(f"No existe: {ruta}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def guardar_json(ruta, datos):
    temporal = ruta.with_name(ruta.name + ".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    os.replace(temporal, ruta)


def limpiar(texto):
    """Elimina etiquetas y algunos mensajes de llama-cli sin inventar texto."""
    texto = re.sub(r"\x1b\[[0-9;]*m", "", texto)
    # Qwen3 puede emitir razonamiento: no debe convertirse en narracion.
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.I | re.S)
    if re.search(r"<think>|</think>", texto, flags=re.I):
        raise ValueError("Respuesta de Qwen con razonamiento sin cerrar")
    texto = re.split(r"(?:\n\s*>\s*Exiting\.\.\.|\nllama_perf_|\nprompt eval)",
                     texto, maxsplit=1, flags=re.I)[0]
    texto = re.sub(r"<\|[^>]*\|>", "", texto)
    texto = re.sub(r"^\s*```[^\n]*\n|\n```\s*$", "", texto.strip())
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def consultar_qwen(prompt, max_tokens=680, temperatura=0.65):
    """Funcion publica: generar_voz_larga.py la importa si ajusta duracion."""
    if not LLAMA.is_file() or not MODELO.is_file():
        raise FileNotFoundError("Falta llama-cli o modelo.gguf")
    comando = [str(LLAMA), "-m", str(MODELO), "-p", "/no_think\n" + prompt,
               "-n", str(max_tokens), "-c", "8192", "--temp", str(temperatura),
               "--no-display-prompt", "--simple-io", "--no-show-timings"]
    proceso = subprocess.run(comando, cwd=RAIZ, capture_output=True, text=True,
                             timeout=300, check=False)
    if proceso.returncode != 0:
        raise RuntimeError("Qwen3 no pudo generar texto: " + proceso.stderr[-900:])
    texto = limpiar(proceso.stdout)
    if not texto:
        raise ValueError("Qwen3 devolvio una respuesta vacia")
    return texto


def contar(texto):
    return len(texto.split())


def validar(texto, nombre, minimo, maximo):
    n = contar(texto)
    if not minimo <= n <= maximo:
        raise ValueError(f"{nombre}: {n} palabras (admitidas {minimo}-{maximo})")
    if any(x in texto for x in ("<", ">", "```", "{", "}")):
        raise ValueError(f"{nombre}: etiquetas internas")
    if re.search(r"(?:^|\s)(?:#|\*|•)\s|\b(?:como modelo de lenguaje|"
                 r"a continuacion presento el guion|loading model|tokens predicted)\b",
                 texto, flags=re.I):
        raise ValueError(f"{nombre}: contiene texto no narrable")
    if len(re.findall(r"[.!?]", texto)) < 3:
        raise ValueError(f"{nombre}: muy pocas frases completas")
    return n


def elegir_tema():
    temas = leer_json(TEMAS)
    historial = leer_json(HISTORIAL, [])
    if not isinstance(temas, list) or not temas:
        raise ValueError("temas_largos.json debe ser una lista no vacia")
    if not isinstance(historial, list):
        raise ValueError("historial_largos.json debe ser una lista")
    usados = {x if isinstance(x, str) else x.get("id")
              for x in historial if isinstance(x, (str, dict))}
    disponibles = [t for t in temas
                   if isinstance(t, dict) and t.get("id") not in usados]
    if not disponibles:
        raise RuntimeError("No quedan temas de documentales sin utilizar")
    tema = random.choice(disponibles)
    if (not isinstance(tema.get("tema"), str) or not tema["tema"].strip()
            or not isinstance(tema.get("capitulos"), list)
            or len(tema["capitulos"]) != 7):
        raise ValueError("Tema sin titulo o sin sus 7 capitulos")
    return tema


def titulo_capitulo(item, i):
    if isinstance(item, str) and item.strip():
        return item.strip()
    if isinstance(item, dict):
        for campo in ("titulo", "tema", "nombre"):
            if isinstance(item.get(campo), str) and item[campo].strip():
                return item[campo].strip()
    raise ValueError(f"Capitulo {i} mal configurado")


def prompt_seccion(tema, nombre, tipo, anterior, intento):
    solicit_min, solicit_max, _, _ = RANGOS[tipo]
    enfoque = str(tema.get("enfoque", ""))
    previa = " ".join(anterior[-2:])[-1300:] if anterior else ""
    detalle = {
        "apertura": "Abre con una pregunta intrigante y presenta el problema sin revelar todas las respuestas.",
        "capitulo": "Explica el concepto con claridad, un ejemplo narrativo y una transicion natural; evita repetir lo explicado.",
        "cierre": "Resume ideas, deja una pregunta final e invita de modo natural a suscribirse a Dato Nebular, dar Me gusta y compartir el video.",
    }[tipo]
    aviso = ("El intento anterior quedo demasiado corto. Desarrolla mas las ideas. "
             if intento > 1 else "")
    return (
        f"Escribe UNICAMENTE la narracion de la seccion '{nombre}' de un documental "
        f"cientifico de Dato Nebular en ESPANOL. Tema: {tema['tema']}. "
        f"Enfoque: {enfoque}. "
        f"{detalle} {aviso}"
        f"Objetivo: ENTRE {solicit_min} Y {solicit_max} PALABRAS, con oraciones fluidas. "
        "Asegura precision cientifica, no inventes estudios, cifras o nombres concretos. "
        "Diferencia las hipotesis de los hechos. Evita repetir frases y evita relleno. "
        f"Contexto de secciones anteriores (NO copiar literalmente): {previa or 'ninguno'}. "
        "No incluyas titulares, numeros de capitulos, acotaciones, listas, Markdown, "
        "etiquetas, ni introducciones sobre la tarea. Devuelve solamente la voz narrable."
    )


def generar_seccion(tema, titulo, tipo, textos_anteriores):
    objetivo_min, objetivo_max, acept_min, acept_max = RANGOS[tipo]
    for intento in range(1, MAX_INTENTOS + 1):
        texto = consultar_qwen(
            prompt_seccion(tema, titulo, tipo, textos_anteriores, intento),
            max_tokens=350 if tipo != "capitulo" else 740,
            temperatura=0.55 + 0.07 * (intento-1),
        )
        try:
            numero = validar(texto, titulo, acept_min, acept_max)
        except ValueError as error:
            print(f"{titulo}, intento {intento}, rechazado: {error}", flush=True)
            continue
        # Es aceptable aunque no alcance exactamente el objetivo solicitado.
        if numero < objetivo_min or numero > objetivo_max:
            print(f"{titulo}: {numero} palabras (aceptado con margen)", flush=True)
        else:
            print(f"{titulo}: {numero} palabras (intento {intento})", flush=True)
        return texto
    raise RuntimeError(f"No se consiguio una seccion valida: {titulo}")


def generar_documental(tema):
    secciones = []
    previos = []
    trabajo = [("apertura", "Apertura")]
    trabajo += [("capitulo", titulo_capitulo(t, i))
                for i, t in enumerate(tema["capitulos"], 1)]
    trabajo.append(("cierre", "Conclusión"))
    total = 0
    for i, (tipo, titulo) in enumerate(trabajo):
        texto = generar_seccion(tema, titulo, tipo, previos)
        n = contar(texto)
        secciones.append({"indice": i, "tipo": tipo, "titulo": titulo,
                          "texto": texto, "palabras": n,
                          "palabra_inicial": total, "palabra_final": total+n})
        total += n
        previos.append(texto)
    if not MIN_TOTAL <= total <= MAX_TOTAL:
        raise RuntimeError(
            f"Longitud total del guion fuera de margen: {total} palabras "
            f"(admitidas {MIN_TOTAL}-{MAX_TOTAL}).")
    unido = "\n\n".join(s["texto"] for s in secciones) + "\n"
    TRABAJO.mkdir(parents=True, exist_ok=True)
    # Almacenar solo cuando TODAS las secciones son validas.
    (TRABAJO / "guion.txt").write_text(unido, encoding="utf-8")
    guardar_json(TRABAJO / "capitulos.json", secciones)
    guardar_json(TRABAJO / "tema.json", tema)
    guardar_json(TRABAJO / "control_calidad.json", {
        "canal": "dato_nebular", "tema_id": tema["id"], "palabras": total,
        "secciones": 9, "duracion_pendiente_piper": True,
        "revision_cientifica_manual_obligatoria": True,
        "creado_utc": datetime.now(timezone.utc).isoformat(),
        "estado": "guion_generado_pendiente_voz"
    })
    print(f"GUION COMPLETO: {total} palabras; 9 secciones", flush=True)
    return secciones


def main():
    print("Generador de documentales largos: Dato Nebular", flush=True)
    tema = elegir_tema()
    print(f"Tema seleccionado: {tema['tema']}", flush=True)
    generar_documental(tema)


if __name__ == "__main__":
    main()
