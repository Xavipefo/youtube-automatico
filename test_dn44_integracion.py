"""DN-44: integración de isótopos y del orden de exportación final.

No usa modelos de IA, redes sociales ni Wikimedia.
"""
import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import generar_video_nebular as motor
import generar_portadas_neon_nebular as portadas
import insertar_clips_nebular_base as base
import normalizar_short_final_dn44 as exportador
from ilustraciones_isotopos_dn44 import dibujar_isotopos
from rigor_cientifico_dn42 import errores_especificos, instrucciones_tema
from seleccion_visual_nebular import consulta_contextual


TEMA = "Cómo funcionan los isótopos"
GUION_REAL = (
    "El agua con helio-3 pesa menos que el agua normal, aunque el helio-3 "
    "sea un isótopo del helio. Los isótopos son átomos del mismo elemento "
    "con diferente número de neutrones, lo que cambia su masa pero no su "
    "carga eléctrica. Por ejemplo, el helio-3 tiene dos protones y un neutrón, "
    "mientras que el helio-4 tiene dos protones y dos neutrones. Esta diferencia "
    "en masa afecta ligeramente el comportamiento físico del agua cuando se "
    "mezcla con helio-3. En condiciones extremas, como en el interior de los "
    "planetas fríos, este efecto puede influir en la dinámica de los fluidos."
)


class CienciaDN44(unittest.TestCase):
    def test_guardarrailes_del_guion_real(self):
        errores = errores_especificos(TEMA, GUION_REAL)
        self.assertGreaterEqual(len(errores), 2, errores)
        self.assertIn("2 protones", instrucciones_tema(TEMA))
        self.assertEqual(errores_especificos("Las ballenas", GUION_REAL), [])

    def test_reconocimiento_isotopos_toda_la_ruta(self):
        self.assertEqual(motor.elegir_concepto(TEMA)[1], "isotopos")
        self.assertIsNotNone(base.concepto(TEMA))
        self.assertIsNotNone(base.esquema(TEMA))
        self.assertEqual(portadas._tema_estilo(TEMA), "isotopos")
        self.assertIsNotNone(consulta_contextual(TEMA))
        self.assertEqual(
            motor.plan_de_escenas(TEMA, "El helio-3 y el helio-4 son "
                                      "isótopos del mismo elemento.", 13)[0]["clave"],
            "isotopos"
        )

    def test_esquemas_verdaderos_distintos(self):
        imgs = [dibujar_isotopos(i) for i in range(3)]
        self.assertEqual([x.size for x in imgs], [(540,590)]*3)
        self.assertEqual(len(set(
            hashlib.sha256(im.tobytes()).hexdigest() for im in imgs
        )), 3)
        self.assertEqual(
            base.dibujar_diagrama("isotopos", 0.2, 540, 590).size,
            (540,590)
        )

    def test_workflow_audita_antes_de_escalar(self):
        yml = (Path(__file__).resolve().parent / ".github/workflows/"
               "dato_nebular_publicar.yml").read_text(encoding="utf-8")
        # DN-45 sustituyó la inserción de clips por una verificación
        # de imágenes a pantalla completa; ambos deben preceder auditoría.
        paso_visual = (
            "python validar_imagenes_dn45.py"
            if "python validar_imagenes_dn45.py" in yml
            else "python insertar_clips_nebular_dn376.py"
        )
        pos_visual = yml.index(paso_visual)
        pos_audit = yml.index("python auditar_visuales_nebular.py --tipo short")
        pos_export = yml.index("python normalizar_short_final_dn44.py")
        pos_calidad = yml.index("python comprobar_calidad_short.py")
        self.assertLess(pos_visual, pos_audit)
        self.assertLess(pos_audit, pos_export)
        self.assertLess(pos_export, pos_calidad)
        fuente = (Path(__file__).resolve().parent /
                  "generar_video_nebular_dn377.py").read_text(encoding="utf-8")
        self.assertNotIn("scale=720:1280:flags=lanczos", fuente)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "ffmpeg/ffprobe requieren runner Ubuntu")
class MP4DN44(unittest.TestCase):
    def test_escalado_final_preserva_audio_y_duracion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "short.mp4"
            formato = root / "formato.json"
            auditoria = root / "auditoria.json"
            subprocess.run([
                "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "testsrc2=size=540x960:rate=12",
                "-f", "lavfi", "-i", "sine=frequency=450:sample_rate=16000",
                "-t", "2", "-c:v", "libx264", "-preset", "ultrafast",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(video)
            ], check=True, timeout=90)
            formato.write_text(json.dumps({"formato":"cientifico"}))
            auditoria.write_text(json.dumps({
                "estado":"REVISADO_CON_AVISOS", "bloqueos":[],
            }))
            exportador.exportar(video, formato, auditoria)
            self.assertTrue(video.is_file())
            w,h,dur = exportador.sondar(video)
            self.assertEqual((w,h), (720,1280))
            self.assertAlmostEqual(dur, 2.0, delta=.3)

    def test_no_escalar_un_video_rechazado(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            video=root/"video.mp4"
            video.write_bytes(b"no debe borrarse")
            (root/"formato.json").write_text('{"formato":"cientifico"}')
            (root/"auditoria.json").write_text(
                '{"estado":"BLOQUEADO","bloqueos":["error"]}'
            )
            with self.assertRaises(RuntimeError):
                exportador.exportar(video,root/"formato.json",root/"auditoria.json")
            self.assertEqual(video.read_bytes(), b"no debe borrarse")


if __name__ == "__main__":
    unittest.main()
