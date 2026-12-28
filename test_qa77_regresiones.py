"""QA-77: pruebas basadas en errores reales de seis vídeos privados."""
import json
import tempfile
import unittest
from pathlib import Path

from auditoria_prepublicacion_qa77 import detectar_errores
from categorias_commons_alerta_ab43 import titulo_pertinente
from montar_imagenes_dn45 import validar_titulo


class CasosRealesQA77(unittest.TestCase):
    def test_barco_telephone_y_movil_obsoleto_no_son_llamadas_modernas(self):
        for titulo in (
            "File:Telephone (sternwheeler) 01.jpg",
            "File:Mobile phone evolution.jpg",
            "File:Cell phone Sagem my202X ubt.jpeg",
            "File:Zombie phone call (6301827495).jpg",
            "File:Rotary telephone in museum.jpg",
        ):
            self.assertFalse(titulo_pertinente("llamadas",titulo),titulo)
        for titulo in (
            "File:Woman calling with smartphone.jpg",
            "File:Person holding mobile phone 2024.jpg",
            "File:Smartphone video call in hand.jpg",
        ):
            self.assertTrue(titulo_pertinente("llamadas",titulo),titulo)

    def test_qr_cupcake_cuerpo_y_codigo_barras_no_valen(self):
        for titulo in (
            "File:Body painting - QR code.jpg",
            "File:CCD Barcode Scanner-1.jpg",
            "File:QR Code Cupcake (3985603967).jpg",
        ):
            self.assertFalse(titulo_pertinente("qr",titulo),titulo)
        self.assertTrue(titulo_pertinente(
            "qr","File:Smartphone scanning QR code sticker.jpg"))

    def test_arcoiris_meteorologico_excluye_luz_urbana_y_mineral(self):
        tema="Por qué aparecen los arcoíris"
        for titulo in (
            "File:White House rainbow for SCOTUS ruling on same-sex marriage.jpg",
            "File:Rainbow Rising.jpg",
            "File:Rainbow illumination building facade.jpg",
            "File:Density Rainbow.png",
            "File:Rainbow obsidian 3.jpg",
        ):
            self.assertFalse(validar_titulo(tema,titulo,("rainbow",)),titulo)
        for titulo in (
            "File:Double rainbow sky after rain.jpg",
            "File:Rainbow with reflection - NOAA.jpg",
        ):
            self.assertTrue(validar_titulo(tema,titulo,("rainbow",)),titulo)

    def _guardar(self,base,ruta,dato):
        p=Path(base)/ruta
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(dato,ensure_ascii=False),encoding="utf-8")

    def test_prepublicacion_short_alerta_rechaza_barco_y_guion_incoherente(self):
        with tempfile.TemporaryDirectory() as tmp:
            t="Cómo detectar una falsa asistencia técnica en una llamada"
            fotos=[
                {"titulo":"File:Woman calling with smartphone.jpg","fuente":"https://commons.wikimedia.org/wiki/File:Woman.jpg"},
                {"titulo":"File:Telephone (sternwheeler) 01.jpg","fuente":"https://commons.wikimedia.org/wiki/File:Telephone.jpg"},
                {"titulo":"File:Person holding mobile phone.jpg","fuente":"https://commons.wikimedia.org/wiki/File:Person.jpg"},
                {"titulo":"File:Smartphone video call.jpg","fuente":"https://commons.wikimedia.org/wiki/File:Smartphone.jpg"},
            ]
            self._guardar(tmp,"videos/informe_visuales_alerta.json",
                          {"tema":t,"fotos_banco":fotos})
            self._guardar(tmp,"guiones/informe_editorial_alerta.json",
                          {"coherente":True,"errores":[]})
            p=Path(tmp)/"guiones/guion.txt"
            p.write_text("Tu ordenador indica que necesitas ayudar.",encoding="utf-8")
            reporte=detectar_errores("alerta_binaria","short",tmp)
            self.assertEqual(reporte["estado"],"bloqueado")
            self.assertTrue(any("Telephone" in e for e in reporte["errores"]))
            fotos[1]["titulo"]="File:Man using smartphone.jpg"
            p.write_text("Corta la llamada y contacta por medios oficiales.",encoding="utf-8")
            self._guardar(tmp,"videos/informe_visuales_alerta.json",
                          {"tema":t,"fotos_banco":fotos})
            reporte=detectar_errores("alerta_binaria","short",tmp)
            self.assertEqual(reporte["estado"],"bloqueado")
            self.assertTrue(all(e.startswith("SEGURIDAD:") for e in reporte["errores"]))
            self.assertTrue(reporte["errores"])

    def test_prepublicacion_largo_alerta_rechaza_cupcake(self):
        with tempfile.TemporaryDirectory() as tmp:
            fotos=[
                {"titulo":"File:QR Code Cupcake.jpg","fuente":"https://commons.wikimedia.org/wiki/File:Cake.jpg"},
                {"titulo":"File:QR code sticker on sign.jpg","fuente":"https://commons.wikimedia.org/wiki/File:Sign.jpg"},
                {"titulo":"File:Smartphone scanning QR code.jpg","fuente":"https://commons.wikimedia.org/wiki/File:Mobile.jpg"},
            ]
            self._guardar(tmp,"canales/alerta_binaria/temas_largos.json",[
                {"id":"codigos-qr","visual_tema":"Cómo detectar un código QR fraudulento"}])
            self._guardar(tmp,"videos_largos_alerta/trabajo/control_calidad.json",{
                "tema_id":"codigos-qr","licencias":fotos,
                "clips_animados_ab64":{"clips_originales":7},
                "seleccion_visual_ab62":{"coincidencias_textuales_en_titulo":2},
            })
            reporte=detectar_errores("alerta_binaria","largo",tmp)
            self.assertTrue(any("Cupcake" in e for e in reporte["errores"]))

    def test_prepublicacion_short_dn_rechaza_rainbow_obsidian(self):
        with tempfile.TemporaryDirectory() as tmp:
            fotos=[
                {"titulo":"File:Double rainbow sky after rain.jpg","fuente":"https://commons.wikimedia.org/1","pistas":["rainbow"]},
                {"titulo":"File:Rainbow with reflection NOAA.jpg","fuente":"https://commons.wikimedia.org/2","pistas":["rainbow"]},
                {"titulo":"File:Rainbow obsidian 3.jpg","fuente":"https://commons.wikimedia.org/3","pistas":["rainbow"]},
            ]
            self._guardar(tmp,"videos/informe_imagenes_dn45.json",{
                "tema":"Por qué aparecen los arcoíris","fotos":fotos})
            reporte=detectar_errores("dato_nebular","short",tmp)
            self.assertEqual(reporte["estado"],"bloqueado")
            self.assertTrue(any("obsidian" in e for e in reporte["errores"]))

    def test_documental_dn_con_avisos_se_mantiene_privado(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._guardar(tmp,"videos_largos/trabajo/control_calidad.json",{
                "audio_validado":True,"montaje_generado":True,
                "revision_tematico_visual_pendiente":True})
            self._guardar(tmp,"videos_largos/trabajo/auditoria_editorial.json",{
                "errores":[],"avisos":[{"codigo":"repeticion"}],
                "afirmaciones_a_contrastar":[{"texto":"pendiente"}]})
            reporte=detectar_errores("dato_nebular","largo",tmp)
            self.assertEqual(reporte["estado"],"bloqueado")
            self.assertTrue(all(e.startswith("SEGURIDAD:") for e in reporte["errores"]))
            self.assertTrue(reporte["errores"])
            self.assertTrue(reporte["avisos"])
            self.assertFalse(reporte["permite_publicacion_publica_automatica"])

if __name__=="__main__":
    unittest.main()
