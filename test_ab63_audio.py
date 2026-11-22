"""AB-63: comprobar pausas WAV, duración precisa y fragmentos inválidos."""
import tempfile
import unittest
import wave
from pathlib import Path

from audios_alerta_ab63 import unir_capitulos

class TestAB63(unittest.TestCase):
    def _fragmento(self,segundos=1,frecuencia=16000):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"origen.wav"
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(frecuencia)
                w.writeframes(b"\x10\x01"*int(segundos*frecuencia))
            with wave.open(str(p),"rb") as w:
                return (w.getparams(),w.readframes(w.getnframes()))

    def test_pausas_solo_entre_capitulos(self):
        partes=[self._fragmento(0.8),self._fragmento(1.2),
                self._fragmento(1.0)]
        with tempfile.TemporaryDirectory() as td:
            archivo=Path(td)/"voz.wav"
            largos=unir_capitulos(partes,archivo,0.25)
            self.assertEqual(len(largos),3)
            self.assertAlmostEqual(largos[0],1.05,places=3)
            self.assertAlmostEqual(largos[1],1.45,places=3)
            self.assertAlmostEqual(largos[2],1.0,places=3)
            with wave.open(str(archivo),"rb") as w:
                self.assertEqual(w.getnchannels(),1)
                self.assertEqual(w.getsampwidth(),2)
                self.assertAlmostEqual(w.getnframes()/w.getframerate(),
                                       sum(largos),places=3)
                w.setpos(int(0.82*w.getframerate()))
                self.assertEqual(w.readframes(80),b"\x00"*160)

    def test_rechaza_fragmentos_incompatibles_y_pausas_invalidas(self):
        uno=self._fragmento(0.6)
        otro=self._fragmento(0.6,22050)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"voz.wav"
            with self.assertRaisesRegex(RuntimeError,"incompatibles"):
                unir_capitulos([uno,otro],p)
            with self.assertRaisesRegex(ValueError,"Pausa"):
                unir_capitulos([uno],p,-1)
            with self.assertRaisesRegex(ValueError,"Sin fragmentos"):
                unir_capitulos([],p)

if __name__=="__main__":
    unittest.main()
