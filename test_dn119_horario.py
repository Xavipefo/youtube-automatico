import tempfile,unittest
from pathlib import Path
from comprobar_actividad_shorts_dn36 import leer_programaciones
class DN119(unittest.TestCase):
    def test_manual_no_inventa_horarios(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"flujo.yml"
            p.write_text("on:\n  workflow_dispatch:\n",encoding="utf-8")
            self.assertEqual(leer_programaciones(p),[])
            p.write_text("on:\n  schedule:\n    - cron: '0 12 * * 1'\n",encoding="utf-8")
            with self.assertRaises(RuntimeError):leer_programaciones(p)
