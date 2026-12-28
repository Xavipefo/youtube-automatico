"""DN-95: regresión con guion real que superó QA-77 el 23/11/2026."""
import json
import tempfile
import unittest
from pathlib import Path

from qa_ciencia_dn95 import errores_verificables
from auditoria_prepublicacion_qa77 import detectar_errores

TEMA="Qué sabemos sobre las tormentas de Júpiter"
GUION_FALLIDO=(
    "Las tormentas de Júpiter no son solo vientos: son grandes burbujas de "
    "aire caliente que suben y se enfrían. Cuando el aire caliente asciende, "
    "se enfría y se convierte en nubes densas que se mueven a gran velocidad. "
    "Este proceso crea zonas de tormenta estables, como las anillos de color "
    "rojizo que vemos en la atmósfera del planeta. La energía que generan "
    "proviene del calor interno, similar al que se produce en un horno al "
    "calentarse el aire. Así, las tormentas no son accidentes, sino un sistema "
    "natural de equilibrio térmico."
)
GUION_APTO=(
    "Júpiter tiene una atmósfera formada principalmente por hidrógeno y helio. "
    "Sus bandas de nubes y sus vientos intensos forman grandes vórtices. "
    "La Gran Mancha Roja es un gigantesco anticiclón observado desde hace "
    "siglos. El calor que asciende desde el interior participa en la "
    "circulación atmosférica y la formación de nubes. La misión Juno "
    "estudia cómo se relacionan las tormentas con los movimientos del gas."
)


class QA95(unittest.TestCase):
    def test_rechaza_guion_real_con_tres_problemas(self):
        errores=errores_verificables(TEMA,GUION_FALLIDO)
        self.assertGreaterEqual(len(errores),3,errores)
        self.assertTrue(any("Concordancia" in x for x in errores))
        self.assertTrue(any("Júpiter" in x for x in errores))
        self.assertTrue(any("Formación de nubes" in x for x in errores))

    def test_no_bloquea_explicacion_corrigida(self):
        self.assertEqual([],errores_verificables(TEMA,GUION_APTO))

    def test_qa77_ahora_bloquea_fallo_aunque_fotos_sean_validas(self):
        with tempfile.TemporaryDirectory() as temporal:
            base=Path(temporal)
            fotos=[{
                "titulo":f"File:Jupiter storm image {i}.jpg",
                "pistas":["jupiter"],
                "fuente":f"https://commons.wikimedia.org/wiki/File:Jupiter_{i}.jpg"
            } for i in range(4)]
            archivo=base/"videos/informe_imagenes_dn45.json"
            archivo.parent.mkdir(parents=True)
            archivo.write_text(json.dumps({
                "tema":TEMA,"fotos":fotos,"relevancia_escenas_dn50":{}
            }),encoding="utf-8")
            guion=base/"guiones/guion.txt"
            guion.parent.mkdir(parents=True)
            guion.write_text(GUION_FALLIDO,encoding="utf-8")
            informe=detectar_errores("dato_nebular","short",base)
            self.assertEqual("bloqueado",informe["estado"])
            self.assertGreaterEqual(len(informe["errores"]),3)
            guion.write_text(GUION_APTO,encoding="utf-8")
            informe=detectar_errores("dato_nebular","short",base)
            self.assertEqual("bloqueado",informe["estado"])
            self.assertTrue(informe["errores"])
            self.assertTrue(all(e.startswith("SEGURIDAD:") for e in informe["errores"]))
            self.assertFalse(informe["revisado_por_persona"])


if __name__=="__main__":
    unittest.main()
