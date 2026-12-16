import json
import unittest
from pathlib import Path
from datetime import date
import test_afiliacion
from afiliacion_operativa import preparar_paquete, leer_historial, inventario_retirada
from afiliacion import barrera_subida


class OperativaTests(unittest.TestCase):
    def setUp(self):
        fixture = test_afiliacion.AfiliacionTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.raiz, self.reg = fixture.raiz, fixture.reg
        self.salida = self.raiz/'privada'

    def preparar(self):
        return preparar_paquete(self.reg,'alerta_binaria','short','tema-1',['vpn'],'Editorial',[],
                                self.raiz,self.salida,date(2026,12,16))

    def test_desactivado_no_escribe(self):
        self.reg['habilitado'] = False
        self.assertFalse(self.preparar())
        self.assertFalse(self.salida.exists())

    def test_borrador_no_publicable(self):
        self.assertTrue(self.preparar())
        p = json.loads((self.salida/'afiliacion_plan.json').read_text())
        self.assertFalse(p['publicidad_activa'])
        self.assertFalse(p['publicacion_autorizada'])
        self.assertIsNone(p['guion_publicitario'])
        self.assertEqual(p['duracion_objetivo_segundos'],[10,15])
        with self.assertRaises(RuntimeError):
            barrera_subida('Editorial',self.salida)
        with self.assertRaises(FileExistsError):
            self.preparar()

    def test_historial_e_inventario(self):
        f = self.raiz/'historial.jsonl'
        evento = {'canal':'alerta_binaria','formato':'short','tema_id':'tema-1','marca':'test',
                  'video_id':'id-test','fecha':'2026-12-16T12:00:00Z','estado':'privado'}
        f.write_text(json.dumps(evento)+'\n'+json.dumps(evento)+'\n')
        self.assertEqual(len(inventario_retirada(leer_historial(f),'test')),1)
        self.assertEqual(inventario_retirada(leer_historial(f),'otra'),[])
        f.write_text('{}\n')
        with self.assertRaises(ValueError):
            leer_historial(f)


if __name__ == '__main__':
    unittest.main()
