"""DN-71: impedir duplicados y recuperar historial remoto en concurrencia."""
import unittest
from pathlib import Path

class TestWorkflowHistorialDN71(unittest.TestCase):
    def test_historial_remoto_y_publicacion_confirmada(self):
        f=(Path(__file__).resolve().parent / ".github/workflows/dato_nebular_publicar.yml")
        texto=f.read_text(encoding="utf-8")
        self.assertIn("if [ ! -s guiones/publicacion_realizada.txt ]; then",texto)
        self.assertIn('git fetch origin "$RAMA_DESTINO"',texto)
        self.assertIn('git reset --mixed "origin/$RAMA_DESTINO"',texto)
        self.assertIn('if tema not in historia:',texto)
        self.assertIn('git push origin "HEAD:$RAMA_DESTINO"',texto)
        self.assertIn('for intento in 1 2 3 4 5;',texto)
        self.assertNotIn('git push --force',texto)
        self.assertIn("Publicar en YouTube e Instagram",texto)

if __name__=="__main__":
    unittest.main()
