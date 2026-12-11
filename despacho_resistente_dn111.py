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
    def consultar(ruta):
        # Solo GET: repetir lecturas transitorias, nunca acciones de escritura.
        for intento in range(3):
            r=gh(["api",ruta])
            if not r.returncode:
                try:
                    dato=json.loads(r.stdout)
                    if isinstance(dato,dict):return dato
                except (ValueError,TypeError):pass
            elif not any(f"HTTP {n}" in r.stderr for n in (500,502,503,504)):
                raise RuntimeError("GitHub no permite comprobar el estado; no repetir la generación")
            if intento<2:dormir(2**(intento+1))
        raise RuntimeError("Estado de GitHub incierto tras comprobar; no repetir la generación")
    def lista():
        r=consultar(f"repos/{repo}/actions/workflows/{flujo}/runs?per_page=100")
        if not isinstance(r.get("workflow_runs"),list):raise RuntimeError("Lista de ejecuciones inválida; no relanzar")
        return r["workflow_runs"]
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
            # Una respuesta 5xx NO prueba que el servidor rechazara el dispatch.
            # Correlacionar por identificador y esperar, sin enviar un segundo POST.
            run=hallar(key)
            if run is None:
                comando=["workflow","run",flujo,"--repo",repo,"--ref","main",
                         "-f",plan["input_key"]+"="+tema,"-f","solicitud_id="+key]
                if plan["canal"]=="alerta_binaria" and plan["formato"]=="short":
                    comando+=["-f","modo_minijuego=sin"]
                r=gh(comando)
                ambiguo=not r.returncode or any(f"HTTP {n}" in r.stderr for n in (500,502,503,504))
                for _ in range(24 if ambiguo else 3):
                    run=hallar(key)
                    if run is not None:break
                    dormir(10)
                if run is None:
                    # Un nuevo lote con otro ID tampoco debe utilizarse para
                    # recuperar esta solicitud hasta verificar historial y subida.
                    raise RuntimeError("Solicitud sin confirmar; revisar historial y YouTube antes de relanzar: "+key)
        rid=run["id"]
        print("Solicitud",key,tema,f"https://github.com/{repo}/actions/runs/{rid}",flush=True)
        for _ in range(365 if plan["formato"]=="largo" else 245):
            actual=consultar(f"repos/{repo}/actions/runs/{rid}")
            if not actual.get("status"):
                raise RuntimeError("Estado incierto; no relanzar: "+key)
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
