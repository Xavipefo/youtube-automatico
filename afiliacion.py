"""Planificacion comercial offline. No contacta plataformas ni genera anuncios."""
import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

CANALES = {'dato_nebular', 'alerta_binaria', 'pixel_feroz'}
FORMATOS = {'short', 'largo'}
AVISO = 'Publicidad de afiliacion: podemos recibir una comision por compras elegibles.'
MARCADOR = '[AFILIACION]'


def cargar_registro(ruta):
    datos = json.loads(Path(ruta).read_text(encoding='utf-8'))
    if datos.get('version') != 1 or not isinstance(datos.get('marcas'), list):
        raise ValueError('Registro comercial incompatible')
    return datos


def vigente(valor, hoy):
    try:
        return date.fromisoformat(valor) >= hoy
    except (ValueError, TypeError):
        return False


def url_segura(valor):
    try:
        u = urlsplit(valor)
        return u.scheme == 'https' and bool(u.hostname) and not u.username and not u.password and not u.fragment
    except (ValueError, TypeError):
        return False


def activos_validos(marca, raiz):
    activos = marca.get('activos', [])
    if not activos:
        return False
    raiz = Path(raiz).resolve()
    for activo in activos:
        try:
            p = (raiz / activo['archivo']).resolve()
            if not p.is_relative_to(raiz) or activo.get('autorizado') is not True or not activo.get('evidencia'):
                return False
            if hashlib.sha256(p.read_bytes()).hexdigest() != activo['sha256']:
                return False
        except (OSError, KeyError, TypeError, ValueError):
            return False
    return True


def planificar(registro, canal, formato, tema_id, etiquetas, historial, raiz_activos, hoy=None):
    """Devuelve un borrador comercial o None. Nunca autoriza publicacion."""
    hoy = hoy or date.today()
    if canal not in CANALES or formato not in FORMATOS or not tema_id:
        raise ValueError('Contexto comercial invalido')
    if registro.get('habilitado') is not True:
        return None
    if not isinstance(historial, list) or not isinstance(etiquetas, (list, tuple, set)):
        raise ValueError('Se requiere historial y etiquetas editoriales')
    # Historial de todos los videos, comerciales o no, en orden cronologico.
    anteriores = [x for x in historial if x.get('canal') == canal]
    if any(x.get('tema_id') == tema_id and x.get('formato') == formato for x in anteriores):
        return None
    intervalo = registro.get('intervalo_minimo', 5)
    if type(intervalo) is not int or intervalo < 2:
        raise ValueError('Intervalo comercial inseguro')
    if any(x.get('marca') for x in anteriores[-(intervalo-1):]):
        return None
    etiquetas = {str(x).casefold().strip() for x in etiquetas}
    for marca in sorted(registro['marcas'], key=lambda x: x['id']):
        if marca.get('habilitada') is not True or marca.get('estado') != 'aprobada':
            continue
        if canal not in marca.get('canales', []) or formato not in marca.get('formatos', []):
            continue
        if not etiquetas.intersection(str(x).casefold().strip() for x in marca.get('temas', [])):
            continue
        permisos = marca.get('permisos', {})
        if not all(permisos.get(k) is True for k in ('youtube', 'ia_original', 'activos')):
            continue
        if not permisos.get('evidencia') or not vigente(permisos.get('revisar_antes'), hoy):
            continue
        if not marca.get('contrato_revisado') or not url_segura(marca.get('enlace')):
            continue
        if not activos_validos(marca, raiz_activos):
            continue
        codigo = marca.get('codigo') or {}
        codigo_valido = (codigo.get('autorizado') is True and codigo.get('evidencia')
                         and vigente(codigo.get('caduca'), hoy))
        return {'marca': marca['id'], 'canal': canal, 'formato': formato, 'tema_id': tema_id,
                'enlace': marca['enlace'], 'codigo': codigo.get('valor') if codigo_valido else None,
                'activos': [x['archivo'] for x in marca['activos']], 'aviso': AVISO,
                'estado': 'borrador_revision_humana', 'publicacion_autorizada': False}
    return None


def descripcion_borrador(descripcion, plan, limite=5000):
    """Solo vista previa local: aviso anterior al enlace, sin truncar ni duplicar."""
    if plan is None:
        return descripcion
    if plan.get('estado') != 'borrador_revision_humana' or not url_segura(plan.get('enlace')):
        raise ValueError('Plan comercial invalido')
    if MARCADOR in descripcion or plan['enlace'] in descripcion:
        raise ValueError('Bloque comercial duplicado')
    bloque = MARCADOR + '\n' + AVISO + '\n' + plan['enlace']
    texto = bloque + '\n\n' + descripcion
    if len(texto.encode('utf-8')) > limite:
        raise ValueError('Descripcion comercial demasiado larga')
    return texto


def barrera_subida(descripcion, carpeta):
    """Fase 1: bloqueo absoluto de publicidad nueva en las rutas de subida.

    No se puede activar por variable de entorno. La futura fase de render y
    revision necesitara otra integracion explicita. No modifica texto organico.
    """
    if (Path(carpeta) / 'afiliacion_plan.json').exists():
        raise RuntimeError('Subida comercial bloqueada: fase de preparacion')
    if MARCADOR.casefold() in descripcion.casefold() or re.search(
            r'(?i)\b(?:[a-z0-9-]+\.)?(?:sjv\.io|pxf\.io|p0j\.us|7eer\.net|evyy\.net|anrdoezrs\.net|awin1\.com)\b', descripcion):
        raise RuntimeError('Enlace o marcador comercial bloqueado: fase de preparacion')
    return descripcion


def registrar_evento(ruta, evento):
    """Registro local append-only; no guardar secretos ni enlaces en el historial."""
    campos = ('canal', 'formato', 'tema_id', 'marca', 'video_id', 'fecha', 'estado')
    limpio = {k: evento.get(k) for k in campos}
    if limpio['canal'] not in CANALES or limpio['formato'] not in FORMATOS or not limpio['tema_id']:
        raise ValueError('Evento comercial invalido')
    with Path(ruta).open('a', encoding='utf-8') as f:
        f.write(json.dumps(limpio, ensure_ascii=False) + '\n')
