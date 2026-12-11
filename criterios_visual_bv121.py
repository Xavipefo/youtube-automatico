"""BV-121: criterios medibles. No convierte ausencia de datos en 5/5."""
def medir_cobertura(informe,objetivo):
    temas=informe.get("temas",[])
    ids={t.get("tema") for t in temas if t.get("tema")}
    aptos=[t for t in temas if t.get("estado")=="cobertura_aprobada"]
    minimo=3 if informe.get("canal")=="dato_nebular" else 4
    suficientes=[t for t in aptos if t.get("fuentes_distintas",0)>=minimo and t.get("pixeles_distintos",0)>=minimo]
    total=len(temas)
    medido=total==objetivo and len(ids)==objetivo
    return {"objetivo":objetivo,"evaluados":total,"aptos":len(aptos),"aptos_con_diversidad":len(suficientes),
            "porcentaje_cobertura":round(100*len(suficientes)/objetivo,2) if objetivo else 0,
            "muestra_completa":medido,"cobertura_5_de_5":medido and len(suficientes)==objetivo,
            "certifica_calidad_audiovisual":False,"certifica_publicacion":False,
            "nota":"El criterio solo mide cobertura y diversidad exacta; revisión humana de relevancia y licencia vigente sigue siendo necesaria."}
