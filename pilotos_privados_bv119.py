"""BV-119: una prueba por formato y canal, con preflight y sin duplicados."""
import argparse,json,os
from pathlib import Path
from despacho_resistente_dn111 import enviar_lote

PILOTOS={
    ("dato_nebular","short"):("Cómo detecta la lengua diferentes sabores","dato_nebular_publicar.yml","tema_prueba"),
    ("alerta_binaria","short"):("Cómo reconocer un sorteo por redes que pide datos bancarios","alerta_binaria_publicar.yml","tema_prueba"),
    ("dato_nebular","largo"):("anillos-de-saturno","dato_nebular_documentales.yml","tema_id"),
    ("alerta_binaria","largo"):("whatsapp-cuenta-robada","alerta_binaria_largos.yml","tema_id"),
}

def ejecutar(canal,formato):
    tema,flujo,entrada=PILOTOS[(canal,formato)]
    nombre="historial_temas.json" if formato=="short" else "historial_largos.json"
    hist=json.loads((Path("canales")/canal/nombre).read_text(encoding="utf-8"))
    usados={x if isinstance(x,str) else x.get("id") for x in hist}
    if tema in usados:
        print("Piloto ya registrado, no duplicar:",tema)
        return
    if formato=="short":
        from validar_lote_visual_bv114 import preparar
        fotos=preparar(canal,tema)
        assert len(fotos)>=(3 if canal=="dato_nebular" else 4)
    elif canal=="dato_nebular":
        from generar_guion_largo import elegir_tema
        os.environ["DN_TEMA_LARGO"]=tema
        t=elegir_tema()
        from montar_imagenes_dn45 import buscar_banco
        fotos,_=buscar_banco(t["tema"],t["enfoque"])
        assert len(fotos)>=3
    else:
        from generar_documental_alerta import elegir,leer,CATALOGO,HISTORIAL
        from imagenes_tematicas_alerta_ab42 import seleccionar
        t=elegir(leer(CATALOGO),leer(HISTORIAL),tema)
        fotos,_=seleccionar(t["visual_tema"],minimo=3)
        assert len(fotos)>=3
    print("BV-119: preflight piloto aprobado",canal,formato,tema,len(fotos),flush=True)
    enviar_lote({"canal":canal,"formato":formato,"workflow":flujo,"input_key":entrada,"temas":[tema]})

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--canal",choices=("dato_nebular","alerta_binaria"),required=True)
    p.add_argument("--formato",choices=("short","largo"),required=True)
    a=p.parse_args()
    ejecutar(a.canal,a.formato)
