import hashlib
import tempfile
import unittest
from datetime import date
from pathlib import Path
from afiliacion import barrera_subida, descripcion_borrador, planificar, registrar_evento


class AfiliacionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        (self.raiz / 'logo.png').write_bytes(b'asset-test')
        self.marca = {'id':'marca_test', 'habilitada':True, 'estado':'aprobada',
                      'canales':['alerta_binaria'], 'formatos':['short','largo'], 'temas':['vpn'],
                      'contrato_revisado':True, 'enlace':'https://example.com/ref',
                      'permisos':{'youtube':True,'ia_original':True,'activos':True,
                                  'evidencia':'test','revisar_antes':'2027-01-01'},
                      'activos':[{'archivo':'logo.png','sha256':hashlib.sha256(b'asset-test').hexdigest(),
                                  'autorizado':True,'evidencia':'test'}],
                      'codigo':{'valor':'TEST','autorizado':True,'evidencia':'test','caduca':'2026-12-01'}}
        self.reg = {'version':1,'habilitado':True,'intervalo_minimo':5,'marcas':[self.marca]}

    def plan(self, canal='alerta_binaria', formato='short', historial=None, etiquetas=('vpn',)):
        return planificar(self.reg, canal, formato, 'tema-1', etiquetas, historial or [], self.raiz, date(2026,12,16))

    def test_desactivado_tres_canales_dos_formatos(self):
        self.reg['habilitado'] = False
        for c in ('alerta_binaria','dato_nebular','pixel_feroz'):
            for f in ('short','largo'):
                self.assertIsNone(self.plan(c,f))

    def test_autorizacion_pendiente(self):
        self.marca['permisos']['youtube'] = False
        self.assertIsNone(self.plan())

    def test_sin_ia(self):
        self.marca['permisos']['ia_original'] = False
        self.assertIsNone(self.plan())

    def test_marca_suspendida(self):
        self.marca['estado'] = 'suspendida'
        self.assertIsNone(self.plan())

    def test_canal_tema(self):
        self.assertIsNone(self.plan('dato_nebular'))
        self.assertIsNone(self.plan(etiquetas=('astronomia',)))

    def test_activo_alterado(self):
        (self.raiz / 'logo.png').write_bytes(b'modificado')
        self.assertIsNone(self.plan())

    def test_permiso_caducado(self):
        self.marca['permisos']['revisar_antes'] = '2026-12-01'
        self.assertIsNone(self.plan())

    def test_frecuencia_y_duplicado(self):
        self.assertIsNone(self.plan(historial=[{'canal':'alerta_binaria','marca':'otra'}]))
        self.assertIsNone(self.plan(historial=[{'canal':'alerta_binaria','tema_id':'tema-1','formato':'short'}]))

    def test_borrador_sin_codigo_caducado(self):
        p = self.plan()
        self.assertIsNone(p['codigo'])
        self.assertFalse(p['publicacion_autorizada'])
        self.assertIn('https://example.com/ref', descripcion_borrador('Texto editorial',p))
        with self.assertRaises(RuntimeError):
            barrera_subida(descripcion_borrador('Texto editorial',p),self.raiz)

    def test_barrera_organica(self):
        self.assertEqual(barrera_subida('Fuentes: https://example.com',self.raiz),'Fuentes: https://example.com')
        with self.assertRaises(RuntimeError):
            barrera_subida('https://marca.sjv.io/test',self.raiz)
        (self.raiz / 'afiliacion_plan.json').write_text('{}')
        with self.assertRaises(RuntimeError):
            barrera_subida('Texto editorial',self.raiz)

    def test_historial_sin_enlaces(self):
        p = self.raiz / 'historial.jsonl'
        registrar_evento(p,{'canal':'alerta_binaria','formato':'short','tema_id':'a','enlace':'privado'})
        self.assertNotIn('privado',p.read_text())


if __name__ == '__main__':
    unittest.main()
