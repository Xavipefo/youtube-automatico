import tempfile
import unittest
from pathlib import Path
from seguridad_cuarentena import bloquear, exigir_no_cuarentena

class CuarentenaTests(unittest.TestCase):
    def test_copia_renombrada(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            a, b = raiz / "a.jpg", raiz / "b.jpg"
            a.write_bytes(b"fixture")
            b.write_bytes(a.read_bytes())
            registro = raiz / "registro"
            bloquear(a, registro, "fixture")
            with self.assertRaises(ValueError):
                exigir_no_cuarentena(b, registro)
            b.write_bytes(b"otro")
            self.assertTrue(exigir_no_cuarentena(b, registro))

    def test_registro_ausente(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                exigir_no_cuarentena(Path(tmp) / "a", Path(tmp) / "registro")
