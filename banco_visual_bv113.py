"""BV-113: banco visual reutilizable en almacenamiento de caché.

Conserva manifiestos originales, fechas de validación y bytes exactos.
El almacenamiento de Actions es desalojable, no un archivo permanente.
No modifica licencias, no confunde similitud perceptual con relevancia.
"""
import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image, ImageOps

RAIZ=Path(os.environ.get("BV113_RAIZ",".cache/banco_visual_v1"))
MAX_BYTES=160*1024*1024
MAX_TEMAS=60
DIAS=7
CANALES=("dato_nebular","alerta_binaria")

def clave(tema):
    return hashlib.sha256(tema.encode("utf-8")).hexdigest()

def carpeta(canal,tema,raiz=None):
    if canal not in CANALES: raise ValueError("Canal desconocido")
    return (Path(raiz) if raiz is not None else RAIZ)/canal/clave(tema)

def huella(imagen):
    """dHash de 64 bits. Similitud orientativa, no clasificación semántica."""
    im=ImageOps.exif_transpose(imagen).convert("L").resize((9,8),Image.Resampling.LANCZOS)
    px=list(im.getdata())
    n=0
    for y in range(8):
        for x in range(8):
            n=(n<<1)|int(px[y*9+x]>px[y*9+x+1])
    return f"{n:016x}"

def diversidad(imagenes):
    registros=[]
    pares=[]
    for i,im in enumerate(imagenes):
        rgb=ImageOps.exif_transpose(im).convert("RGB")
        exacta=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
        perceptual=huella(rgb)
        for j,r in enumerate(registros):
            distancia=(int(perceptual,16)^int(r["dhash"],16)).bit_count()
            if exacta==r["sha_pixels"] or distancia<=5:
                pares.append({"a":j,"b":i,"exacta":exacta==r["sha_pixels"],"distancia":distancia})
        registros.append({"indice":i,"sha_pixels":exacta,"dhash":perceptual,"ancho":rgb.width,"alto":rgb.height})
    return {"imagenes":registros,"pares_similares":pares,"revision_humana_pendiente":bool(pares),"umbral_dhash":5}

def _archivos(manifiesto):
    if not isinstance(manifiesto,dict) or not isinstance(manifiesto.get("fotos"),list):
        raise ValueError("Manifiesto visual inválido")
    fotos=manifiesto["fotos"]
    if not 3<=len(fotos)<=7:raise ValueError("Cantidad de recursos fuera de rango")
    nombres=[]
    for foto in fotos:
        nombre=foto.get("archivo",foto.get("archivo_preflight"))
        if not isinstance(nombre,str) or Path(nombre).name!=nombre or not nombre.endswith(".png") or nombre in nombres:
            raise ValueError("Nombre visual inválido")
        if not isinstance(foto.get("sha256"),str) or len(foto["sha256"])!=64:
            raise ValueError("Huella de archivo ausente")
        nombres.append(nombre)
    return nombres

def _fecha(manifiesto):
    return datetime.fromisoformat(manifiesto["verificado_utc"])

def _leer(origen,tema):
    origen=Path(origen)
    data=json.loads((origen/"manifest.json").read_text(encoding="utf-8"))
    if data.get("tema")!=tema:raise ValueError("Tema de banco distinto")
    edad=datetime.now(timezone.utc)-_fecha(data)
    if not timedelta(0)<=edad<=timedelta(days=DIAS):
        raise ValueError("Banco pendiente de revalidación")
    nombres=_archivos(data)
    for nombre,foto in zip(nombres,data["fotos"]):
        p=origen/nombre
        if p.is_symlink() or not p.is_file() or p.stat().st_size>24*1024*1024:
            raise ValueError("Archivo de banco no válido")
        if hashlib.sha256(p.read_bytes()).hexdigest()!=foto["sha256"]:
            raise ValueError("Banco modificado")
        from seguridad_cuarentena import exigir_no_cuarentena
        registro = os.environ.get("MEDIA_QA_QUARANTINE_DIR")
        if not registro:
            raise ValueError("Registro de cuarentena obligatorio para banco visual")
        exigir_no_cuarentena(p, registro)
    return data,nombres

def _copiar(origen,destino,nombres):
    destino=Path(destino)
    destino.mkdir(parents=True,exist_ok=True)
    for n in nombres+["manifest.json"]:
        temporal=destino/(n+".bv113.tmp")
        shutil.copyfile(Path(origen)/n,temporal)
        os.replace(temporal,destino/n)

def restaurar(canal,tema,destino,raiz=None):
    """El llamador DEBE ejecutar su validador específico tras restaurar."""
    origen=carpeta(canal,tema,raiz)
    try:
        _,nombres=_leer(origen,tema)
        _copiar(origen,destino,nombres)
        return True
    except (OSError,ValueError,TypeError,KeyError):
        return False

def conservar(canal,tema,origen,raiz=None):
    """Solo llamar DESPUÉS de pasar la auditoría específica de canal."""
    data,nombres=_leer(origen,tema)
    destino=carpeta(canal,tema,raiz)
    destino.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destino.parent,prefix=".tmp-") as tmp:
        _copiar(origen,tmp,nombres)
        ims=[]
        for n in nombres:
            with Image.open(Path(tmp)/n) as im: ims.append(im.convert("RGB"))
        informe={"tema":tema,"canal":canal,"verificado_utc":data["verificado_utc"],"diversidad":diversidad(ims)}
        (Path(tmp)/"diversidad.json").write_text(json.dumps(informe,ensure_ascii=False,indent=2),encoding="utf-8")
        destino.mkdir(exist_ok=True)
        for n in nombres+["manifest.json","diversidad.json"]:
            os.replace(Path(tmp)/n,destino/n)
    podar(destino.parent)
    return informe

def podar(directorio):
    """No guardar indefinidamente ni llenar la cuota de caché."""
    entradas=[]
    for p in Path(directorio).iterdir():
        if not p.is_dir() or p.is_symlink() or len(p.name)!=64:continue
        try:
            d=json.loads((p/"manifest.json").read_text(encoding="utf-8"))
            fecha=_fecha(d)
            if not timedelta(0)<=datetime.now(timezone.utc)-fecha<=timedelta(days=DIAS):
                shutil.rmtree(p);continue
            peso=sum(f.stat().st_size for f in p.iterdir() if f.is_file())
            entradas.append((fecha,p,peso))
        except (OSError,ValueError,TypeError,KeyError):
            shutil.rmtree(p)
    total=0
    for i,(_,p,peso) in enumerate(sorted(entradas,reverse=True)):
        total+=peso
        if i>=MAX_TEMAS or total>MAX_BYTES:shutil.rmtree(p)

def habilitado():
    return os.getenv("BV113_ACTIVO")=="1"

def guardar_seguro(canal,tema,origen):
    if not habilitado():return
    try:
        informe=conservar(canal,tema,origen)
        print("BV-113:",tema,"pares similares:",len(informe["diversidad"]["pares_similares"]),flush=True)
    except (OSError,ValueError,KeyError,TypeError) as e:
        print("::warning::BV-113 no pudo conservar el banco: "+str(e)[:160],flush=True)

def restaurar_seguro(canal,tema,destino):
    return habilitado() and restaurar(canal,tema,destino)
