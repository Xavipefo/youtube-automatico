"""DN/AB-111: ejecución correlacionada, secuencial y reintentos limitados.
No repetir una subida fallida o incierta. El identificador permanece
estable al reejecutar el lanzador; cada tema se comprueba por historial.
"""
import hashlib
import json
import os
import subprocess
import time

def identificador(plan,tema):
    material="|".join((os.environ["GH_REPO"],os.environ["GITHUB_RUN_ID"],plan["canal"],plan["formato"],tema))
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:24]

def enviar_lote(plan,runner=subprocess.run,dormir=time.sleep):
    repo=os.environ["GH_REPO"]
    flujo=plan["workflow"]
    def gh(cmd):
        return runner(["gh",*cmd],check=False,text=True,capture_output=True)
    def lista():
        r=gh(["api",f"repos/{repo}/actions/workflows/{flujo}/runs?per_page=100"])
        if r.returncode:
            raise RuntimeError("No se pudo comprobar el estado de GitHub: "+r.stderr[-200:])
        return json.loads(r.stdout)["workflow_runs"]
    def hallar(key):
        encontrados=[x for x in lista() if x.get("display_title","").endswith(" | solicitud "+key)]
        if len(encontrados)>1:
            raise RuntimeError("Hay solicitudes duplicadas; verificar antes de continuar")
        return encontrados[0] if encontrados else None
    def esperar_libre():
        for _ in range(240):
            if not any(x.get("status")!="completed" for x in lista()):
                return
            dormir(15)
        raise TimeoutError("Flujo ocupado; lote reservado, no duplicar")
    enviados=[]
    fallos=[]
    for tema in plan["temas"]:
        key=identificador(plan,tema)
        run=hallar(key)
        if run is None:
            esperar_libre()
            # Una solicitud 5xx puede haberse aceptado aunque devuelva error.
            # Correlacionar por ID antes de repetir, nunca por 'último run'.
            for intento in range(2):
                run=hallar(key)
                if run is not None:break
                comando=["workflow","run",flujo,"--repo",repo,"--ref","main",
                         "-f",plan["input_key"]+"="+tema,"-f","solicitud_id="+key]
                if plan["canal"]=="alerta_binaria" and plan["formato"]=="short":
                    comando+=["-f","modo_minijuego=sin"]
                r=gh(comando)
                for _ in range(12):
                    run=hallar(key)
                    if run is not None:break
                    dormir(10)
                if run is not None:break
                if r.returncode==0:
                    raise RuntimeError("Solicitud aceptada pero no visible; no duplicar: "+key)
                if not any(f"HTTP {n}" in r.stderr for n in (500,502,503,504)):
                    raise RuntimeError("Solicitud rechazada: "+r.stderr[-250:])
                # Espera extra y comprueba el identificador de nuevo.
                if intento==0:dormir(60)
            if run is None:
                raise RuntimeError("Solicitud sin confirmar; lote detenido antes de duplicar: "+key)
        rid=run["id"]
        print("Solicitud",key,tema,f"https://github.com/{repo}/actions/runs/{rid}",flush=True)
        for _ in range(365 if plan["formato"]=="largo" else 245):
            r=gh(["api",f"repos/{repo}/actions/runs/{rid}"])
            if r.returncode:
                raise RuntimeError("Estado incierto; no relanzar: "+key)
            actual=json.loads(r.stdout)
            if actual.get("status")=="completed":
                if actual.get("conclusion")=="success":
                    enviados.append(tema)
                else:
                    fallos.append(tema)
                break
            dormir(15)
        else:
            raise TimeoutError("Producción sin terminar; no relanzar: "+key)
    if fallos:
        raise RuntimeError(f"{len(fallos)} vídeos no completados; revisar sin repetir automáticamente: "+str(fallos))
    return enviados
