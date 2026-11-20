"""DN-43: prueba de la generación camellos y control de fallos visuales."""
import hashlib
import unittest

import generar_video_nebular as motor
import insertar_clips_nebular_base as clips
import generar_portadas_neon_nebular as portadas
import generar_guion_local as guiones
from comprobar_calidad_short import requisitos_visuales_dn43
from ilustraciones_camellos_dn43 import dibujar_camello
from rigor_cientifico_dn42 import errores_especificos
from seleccion_visual_nebular import consulta_contextual


TEMA = "Cómo sobreviven los camellos en el desierto"
GUION_ANTERIOR = (
    "Los camellos no pierden agua por la sudoración, su cuerpo la conserva. "
    "Su piel gruesa reduce la evaporación, el sudor se forma en capas que "
    "se evaporan lentamente. El hígado y el riñón regulan el equilibrio "
    "de líquidos, manteniendo un alto nivel de sangre osmótica. "
    "Así, en días de calor extremo, pueden sobrevivir sin beber durante semanas."
)
GUION_ADECUADO = (
    "Los camellos aguantan el calor del desierto con varios trucos biológicos. "
    "Su temperatura corporal puede variar durante el día y esto les ayuda "
    "a evitar perder demasiada agua por sudoración. "
    "Sus riñones producen orina muy concentrada y sus fosas nasales recuperan "
    "parte del agua que normalmente se perdería al respirar. "
    "Las jorobas almacenan grasa, no agua. "
    "Estas adaptaciones les permiten vivir donde escasea el agua."
)


class CorreccionesCamello(unittest.TestCase):
    def test_rechazar_guion_real_anterior(self):
        self.assertGreaterEqual(len(errores_especificos(TEMA, GUION_ANTERIOR)), 2)
        with self.assertRaisesRegex(ValueError, "precisión científica insuficiente"):
            guiones.validar_guion(GUION_ANTERIOR, TEMA, "dato_nebular")
        self.assertEqual(errores_especificos(TEMA, GUION_ADECUADO), [])
        self.assertTrue(guiones.validar_guion(
            GUION_ADECUADO, TEMA, "dato_nebular"
        ))

    def test_todas_las_capas_reconocen_camellos(self):
        x=motor.elegir_concepto(TEMA)
        self.assertIsNotNone(x)
        self.assertEqual(x[1], "camello")
        self.assertIsNotNone(clips.concepto(TEMA))
        self.assertIsNotNone(consulta_contextual(TEMA, ""))
        self.assertEqual(portadas._tema_estilo(TEMA), "camello")
        escenas=motor.plan_de_escenas(TEMA, GUION_ADECUADO, 22.0)
        self.assertTrue(escenas)
        self.assertTrue(all(e["clave"] == "camello" for e in escenas))

    def test_bloqueo_cualquier_formato_generico(self):
        self.assertTrue(requisitos_visuales_dn43("clasico", 0, 0, 0))
        self.assertTrue(requisitos_visuales_dn43("clasico_respaldo", 0, 0, 0))
        self.assertTrue(requisitos_visuales_dn43("cientifico", 0, 0, 0))
        self.assertEqual(requisitos_visuales_dn43("cientifico", 0, 0, 4), [])
        self.assertEqual(requisitos_visuales_dn43("cientifico", 0, 2, 0), [])
        self.assertEqual(requisitos_visuales_dn43("cientifico", 1, 0, 0), [])

    def test_tres_esquemas_distintos(self):
        dibujos=[dibujar_camello(i) for i in range(3)]
        self.assertEqual([im.size for im in dibujos], [(540,590)]*3)
        huellas=[hashlib.sha256(im.tobytes()).hexdigest() for im in dibujos]
        self.assertEqual(len(set(huellas)), 3)
        vistas=[
            portadas.fondo_original((1080,1920),TEMA,i,portadas.PALETAS[i])
            for i in range(3)
        ]
        self.assertEqual([im.size for im in vistas],[(1080,1920)]*3)
        self.assertEqual(len(set(hashlib.sha256(i.tobytes()).hexdigest()
                                 for i in vistas)),3)


if __name__=="__main__":
    unittest.main()
