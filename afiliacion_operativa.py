"""Herramientas offline de preparacion e inventario; sin red ni subida."""
import argparse
import json
from datetime import date
from pathlib import Path

from afiliacion import CANALES, FORMATOS, cargar_registro, descripcion_borrador, planificar


def leer_historial(ruta):
    """Exige un inventario explicitamente proporcionado; no crea uno silenciosamente."""
    filas = []
    for linea in Path(ruta).read_text(encoding='utf-8').splitlines():
        if not linea.strip():
            continue
        x = json.loads(linea)
        if (x.get('canal') not in CANALES or x.get('formato') not in FORMATOS
                or not isinstance(x.get('tema_id'), str) or not x['tema_id']
                or not isinstance(x.get('fecha'), str)):
            raise ValueError('Historial comercial incompleto')
        date.fromisoformat(x['fecha'][:10])
        filas.append(x)
    if any(a['fecha'] > b['fecha'] for a, b in zip(filas, filas[1:])):
        raise ValueError('Historial fuera de orden cronologico')
    return filas


def preparar_paquete(registro, canal, formato, tema_id, etiquetas, descripcion,
                     historial, raiz_activos, salida, hoy=None):
    """Escribe solo un brief privado pendiente de revision, nunca un anuncio final."""
    plan = planificar(registro, canal, formato, tema_id, etiquetas, historial,
                      raiz_activos, hoy=hoy)
    if plan is None:
        return False
    carpeta = Path(salida)
    # No sobrescribir ni mezclar el borrador con archivos de produccion existentes.
    if carpeta.exists():
        raise FileExistsError('Usar una carpeta privada nueva para el borrador')
    texto = descripcion_borrador(descripcion, plan)
    paquete = dict(plan, revision_humana_pendiente=True, publicidad_activa=False,
                   modo='offline_no_publicar', duracion_objetivo_segundos=[10, 15] if formato == 'short' else [30, 45],
                   guion_publicitario=None, afirmaciones_verificadas=[],
                   comprobaciones=['autorizar guion y afirmaciones', 'verificar ofertas y codigo',
                                    'usar originales sin alterar', 'aviso audiovisual y en descripcion',
                                    'revisar montaje y derechos', 'verificar declaracion de YouTube',
                                    'registrar video para retirada posterior'])
    carpeta.mkdir(parents=True, mode=0o700)
    for nombre, contenido in [('afiliacion_plan.json',json.dumps(paquete, ensure_ascii=False, indent=2)+'\n'),
                              ('descripcion_borrador.txt',texto+'\n')]:
        ruta = carpeta / nombre
        ruta.touch(mode=0o600, exist_ok=False)
        ruta.write_text(contenido, encoding='utf-8')
    return True


def inventario_retirada(historial, marca):
    """Lista videos conocidos de una marca; no altera ni elimina videos."""
    resultado = {}
    for x in historial:
        if x.get('marca') == marca and x.get('video_id'):
            clave = (x['canal'], x['video_id'])
            resultado[clave] = {k:x.get(k) for k in ('canal','formato','tema_id','video_id','fecha','estado')}
    return sorted(resultado.values(), key=lambda x:(x['canal'],x['video_id']))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    comandos = p.add_subparsers(dest='comando', required=True)
    preparar = comandos.add_parser('preparar')
    for campo in ('registro','canal','formato','tema-id','descripcion','historial','activos','salida-privada'):
        preparar.add_argument('--'+campo, required=True)
    preparar.add_argument('--etiqueta', action='append', required=True)
    preparar.add_argument('--confirmar-historial-completo', action='store_true')
    retirar = comandos.add_parser('inventario-retirada')
    retirar.add_argument('--historial', required=True)
    retirar.add_argument('--marca', required=True)
    a = p.parse_args()
    historial = leer_historial(a.historial)
    if a.comando == 'inventario-retirada':
        print(json.dumps(inventario_retirada(historial,a.marca),ensure_ascii=False,indent=2))
        return
    if not a.confirmar_historial_completo:
        p.error('Confirmar expresamente que el historial incluye todos los videos')
    r = cargar_registro(a.registro)
    creado = preparar_paquete(r,a.canal,a.formato,a.tema_id,a.etiqueta,
                              Path(a.descripcion).read_text(encoding='utf-8'),historial,
                              a.activos,a.salida_privada)
    print('Borrador privado creado; NO PUBLICAR' if creado else 'Sin promocion elegible; no se ha escrito ningun archivo')


if __name__ == '__main__':
    main()
