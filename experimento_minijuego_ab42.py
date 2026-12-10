#!/usr/bin/env python3
"""AB-42: prueba de retención minijuego SÍ/NO, sin cambiar privacidad.

Alterna por orden de temas publicados, no por hora ni tema. 14 Shorts
aproximadamente equilibrados: 7 con juego y 7 sin juego; la variación
se puede forzar en pruebas privadas, pero queda registrada.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
HISTORY=ROOT/"canales/alerta_binaria/historial_temas.json"
REPORT=ROOT/"videos/experimento_ab42.json"
REGISTRY=ROOT/"canales/alerta_binaria/experimento_ab42.json"
BASELINE=28
TAMANO_MUESTRA=14


def asignar(historial,solicitud="alterno"):
    if solicitud not in ("alterno","con","sin"):
        raise ValueError("Modo de minijuego desconocido")
    if not isinstance(historial,list):
        raise ValueError("Historial de temas inválido")
    ordinal=max(0,len(historial)-BASELINE)
    if solicitud=="alterno":
        # Primera generación SIN juego; la siguiente CON.
        # Tras 14 pruebas, restablecer el modo anterior (CON).
        con_juego=bool(ordinal%2==1) if ordinal<TAMANO_MUESTRA else True
        razon="alternancia_por_publicaciones" if ordinal<TAMANO_MUESTRA else "prueba_finalizada"
    else:
        con_juego=solicitud=="con"
        razon="eleccion_manual"
    return {
        "version":"AB-42",
        "variante":"con_minijuego" if con_juego else "sin_minijuego",
        "minijuego":con_juego,
        "grupo":"A" if con_juego else "B",
        "solicitud":solicitud,
        "asignacion":razon,
        "n_publicadas_desde_inicio":ordinal,
        "objetivo":TAMANO_MUESTRA,
        "nota":"Comparar solo Shorts publicados y con días de exposición similares; no prueba causal definitiva."
    }


def preparar(historial=HISTORY,destino=REPORT,solicitud="alterno",
             github_env=None):
    datos=json.loads(Path(historial).read_text(encoding="utf-8"))
    # El grupo se asigna por VÍDEOS PRIVADOS CONFIRMADOS, no por
    # intentos fallidos ni por temas no publicados.
    if REGISTRY.is_file():
        registro=json.loads(REGISTRY.read_text(encoding="utf-8"))
        confirmados=sum(
            x.get("asignacion")=="alternancia_por_publicaciones"
            and not x.get("excluido_por_control_visual",False)
            for x in registro.get("registros",[])
        )
        datos=["registro"]*(BASELINE+confirmados)
    resultado=asignar(datos,"sin")
    resultado["solicitud"]=solicitud
    resultado["asignacion"]="pausa_temporal_minijuego"
    resultado["nota"]="Formato fotográfico a pantalla completa; experimento AB-42 pausado hasta nueva decisión editorial."
    resultado["generado_utc"]=datetime.now(timezone.utc).isoformat()
    destino=Path(destino)
    destino.parent.mkdir(parents=True,exist_ok=True)
    destino.write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+"\n",
                       encoding="utf-8")
    if github_env:
        with open(github_env,"a",encoding="utf-8") as salida:
            salida.write("AB42_MINIJUEGO="+("1" if resultado["minijuego"] else "0")+"\n")
            salida.write("AB42_VARIANTE="+resultado["variante"]+"\n")
    print("AB-42: grupo",resultado["grupo"],resultado["variante"],
          "número",resultado["n_publicadas_desde_inicio"]+1,
          "de",TAMANO_MUESTRA,flush=True)
    return resultado


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--modo",choices=("alterno","con","sin"),default="alterno")
    p.add_argument("--historial",default=str(HISTORY))
    p.add_argument("--informe",default=str(REPORT))
    p.add_argument("--github-env")
    a=p.parse_args()
    preparar(a.historial,a.informe,a.modo,a.github_env)


if __name__=="__main__":
    main()
