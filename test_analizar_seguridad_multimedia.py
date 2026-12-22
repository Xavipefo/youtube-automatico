import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from analizar_seguridad_multimedia import analizar

class DetectorTests(unittest.TestCase):
    def ejecutar(self, detecciones, total=2):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "fixture.mp4"
            video.write_bytes(b"fixture")
            cv = MagicMock()
            cap = cv.VideoCapture.return_value
            cap.isOpened.return_value = True
            cap.get.return_value = total
            cap.read.side_effect = [(True, object()), (True, object()), (False, None)]
            cv.imwrite.return_value = True
            detector = MagicMock()
            detector.detect.return_value = detecciones
            with patch.dict("sys.modules", {"cv2": cv}):
                return analizar(video, detector)

    def test_desnudez_bloqueada(self):
        r = self.ejecutar([{"class": "FEMALE_BREAST_EXPOSED", "score": .9}])
        self.assertEqual(r["estado"], "bloqueado")
        self.assertEqual(len(r["hallazgos"]), 2)

    def test_limpio_no_equivale_a_aprobado(self):
        r = self.ejecutar([])
        self.assertEqual(r["estado"], "requiere_revision_semantica")
        self.assertEqual(r["fotogramas_analizados"], 2)

    def test_decodificacion_incompleta(self):
        with self.assertRaises(ValueError):
            self.ejecutar([], total=3)

    def test_respuesta_invalida(self):
        with self.assertRaises(ValueError):
            self.ejecutar(None)

    def test_score_nan(self):
        with self.assertRaises(ValueError):
            self.ejecutar([{"class": "FEMALE_BREAST_EXPOSED", "score": float("nan")}])

if __name__ == "__main__":
    unittest.main()
