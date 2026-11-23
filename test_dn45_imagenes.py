"""DN-45: tests sin red, sin TTS y sin acceso a YouTube.

Se prueba la selección estricta, asignación, rendering y QA de licencia.
"""
import json
import math
import shutil
import subprocess
import tempfile
import unittest
import wave
from array import array
from pathlib import Path
from unittest.mock import patch

from PIL import Image

import generar_video_nebular as motor
import montar_imagenes_dn45 as visual
import validar_imagenes_dn45 as qa


TEMA="Cómo se forman los huracanes"


def foto_ficticia(indice,consulta):
    return (
        Image.new("RGB",(880,1020),
                  (30+20*indice,90+10*indice,135+10*indice)),
        {
            "titulo":f"File:Hurricane satellite image {indice}.jpg",
            "autor":"Científico de prueba", "licencia":"CC BY 4.0",
            "licencia_url":"https://creativecommons.org/licenses/by/4.0/",
            "fuente":f"https://commons.wikimedia.org/wiki/File:Hurricane_Test_{indice}.jpg",
            "consulta":consulta,
        }
    )


class SeleccionDN45(unittest.TestCase):
    def test_huracan_no_busca_océano_submarino(self):
        plan=visual.plan_busquedas(TEMA,"El huracán se organiza en espiral.")
        self.assertGreaterEqual(len(plan),6)
        self.assertTrue(all("hurricane" in q or "cyclone" in q or "storm" in q
                            for q,_ in plan))
        self.assertFalse(any("underwater" in q or "submarine" in q
                             for q,_ in plan))

    def test_rechaza_oceangate_y_un_poster(self):
        self.assertFalse(visual.validar_titulo(
            TEMA,"File:OceanGate Titan underwater wreck.jpg",("ocean",)
        ))
        self.assertFalse(visual.validar_titulo(
            TEMA,"File:Video game Hurricane screenshot.jpg",("hurricane",)
        ))
        self.assertTrue(visual.validar_titulo(
            TEMA,"File:Hurricane Isabel satellite.jpg",("hurricane","cyclone")
        ))

    def test_banco_tres_fotos_y_sin_repeticiones_inmediatas(self):
        cont=[0]
        def fake(consulta,pistas,usados):
            cont[0]+=1
            return foto_ficticia(cont[0],consulta)
        with patch.object(visual,"estado_commons",return_value={"bloqueado":False}):
            fotos,avisos=visual.buscar_banco(TEMA,"Huracanes",buscar=fake)
        self.assertGreaterEqual(len(fotos),3)
        escenas=[{"frase":"El ciclón tiene nubes en espiral",
                  "inicio":i*2.7} for i in range(11)]
        indices=visual.asignar_fotos(escenas,fotos)
        self.assertEqual(len(indices),11)
        self.assertTrue(all(indices[i]!=indices[i+1]
                            for i in range(len(indices)-1)))

    def test_intenta_cinco_fotos_sin_subir_minimo_obligatorio(self):
        # Se busca más variedad para el editor, pero tres siguen siendo suficientes.
        cuenta=[0]
        def buscar(consulta,pistas,usados):
            cuenta[0]+=1
            return foto_ficticia(cuenta[0],consulta)
        with patch.object(visual,"estado_commons",return_value={"bloqueado":False}):
            fotos,_=visual.buscar_banco(TEMA,"",buscar=buscar)
        self.assertGreaterEqual(len(fotos),5)
        self.assertLessEqual(cuenta[0],15)
        self.assertEqual(len({f["atribucion"]["fuente"] for f in fotos}),len(fotos))

    def test_arcoiris_no_usa_fotos_de_minerales_politica_ni_manuales(self):
        tema="Por qué aparecen los arcoíris"
        consultas=visual.plan_busquedas(tema,"La luz se refracta en gotas")
        self.assertTrue(consultas)
        self.assertIn("rainbow",consultas[0][0])
        for titulo in (
            "File:White House rainbow for SCOTUS ruling on same-sex marriage.jpg",
            "File:Density Rainbow.png",
            "File:Rainbow obsidian 3.jpg",
            "File:Rainbow Cake.jpg",
            "File:Rainbow trout.jpg",
        ):
            self.assertFalse(visual.validar_titulo(
                tema,titulo,("rainbow",)),titulo)
        for titulo in (
            "File:Rainbow with reflection - NOAA.jpg",
            "File:(PANORAMA) Just a Rainbow (6696824735).jpg",
            "File:Double Rainbow sky after rain.jpg",
        ):
            self.assertTrue(visual.validar_titulo(
                tema,titulo,("rainbow",)),titulo)

    def test_flamencos_tienen_consultas_reales_y_no_figuras_decorativas(self):
        tema="Cómo consiguen su color los flamencos"
        plan=visual.plan_busquedas(tema,"Los pigmentos proceden de su dieta")
        self.assertGreaterEqual(len(plan),5)
        self.assertIn("flamingo", " ".join(x[0] for x in plan).lower())
        self.assertTrue(visual.validar_titulo(
            tema,"File:Phoenicopterus roseus flamingo in lagoon.jpg",
            ("flamingo","phoenicopterus")))
        for titulo in (
            "File:Plastic flamingo garden decoration.jpg",
            "File:Flamingo hotel Las Vegas.jpg",
            "File:Flamingo cartoon illustration.jpg",
        ):
            self.assertFalse(visual.validar_titulo(
                tema,titulo,("flamingo","phoenicopterus")))

    def test_cdn_oficial_wikimedia_y_redirecciones_sin_credenciales(self):
        from generar_video_nebular import url_wikimedia_foto_valida
        self.assertTrue(url_wikimedia_foto_valida(
            "https://upload.wikimedia.org/wikipedia/commons/a/a1/foto.jpg"))
        self.assertTrue(url_wikimedia_foto_valida(
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/a1/foto.jpg/900px-foto.jpg"))
        self.assertFalse(url_wikimedia_foto_valida(
            "https://thumb.wikimedia.org.atacante.invalid/archivo.jpg"))
        self.assertFalse(url_wikimedia_foto_valida(
            "http://thumb.wikimedia.org/archivo.jpg"))
        self.assertFalse(url_wikimedia_foto_valida(
            "https://usuario:password@upload.wikimedia.org/archivo.jpg"))

    def test_descarga_acepta_miniatura_con_redirect_oficial(self):
        from generar_video_nebular import descargar
        class Respuesta:
            def __enter__(self):return self
            def __exit__(self,*_args):return False
            def geturl(self):return "https://thumb.wikimedia.org/foto.jpg"
            def read(self,_n):return b"ejemplo de imagen"
        with patch("generar_video_nebular.abrir_commons",return_value=Respuesta()):
            self.assertEqual(descargar("https://thumb.wikimedia.org/foto.jpg"),b"ejemplo de imagen")
        class Inseguro(Respuesta):
            def geturl(self):return "https://malicioso.example/foto.jpg"
        with patch("generar_video_nebular.abrir_commons",return_value=Inseguro()):
            with self.assertRaisesRegex(ValueError,"Redirección"):
                descargar("https://thumb.wikimedia.org/foto.jpg")

    def test_flamencos_empieza_por_archivos_exactos_licenciados(self):
        plan=visual.plan_busquedas("Cómo consiguen su color los flamencos")
        self.assertGreaterEqual(len(plan),9)
        self.assertTrue(all(x[0].startswith("File:") for x in plan[:8]))
        self.assertIn("Phoenicopterus roseus",plan[0][0])

    def test_recupera_tercera_imagen_de_consulta_ya_verificada(self):
        """Dos consultas exitosas pueden aportar tres archivos distintos."""
        historial={}
        def buscar(consulta,pistas,usados):
            historial[consulta]=historial.get(consulta,0)+1
            # Primera vuelta: 2 fotos. Segunda vuelta: otra imagen del
            # espectroscopio, sin devolver una fuente ya utilizada.
            j=1 if consulta=="spectroscope" else 2
            if consulta=="spectroscope" and historial[consulta]>1:
                j=3
            imagen,meta=foto_ficticia(j,consulta)
            meta["titulo"]=f"File:Spectroscope instrument {j}.jpg"
            return imagen,meta
        plan=[
            ("spectroscope",("spectroscope",)),
            ("spectrometer",("spectrometer","spectroscope")),
        ]
        with (patch.object(visual,"plan_busquedas",return_value=plan),
              patch.object(visual,"estado_commons",
                           return_value={"bloqueado":False})):
            fotos,_=visual.buscar_banco(
                "Cómo funcionan los espectroscopios","",buscar=buscar
            )
        self.assertEqual(len(fotos),3)
        self.assertEqual(len({f["atribucion"]["fuente"] for f in fotos}),3)
        self.assertGreater(historial["spectroscope"],1)

    def test_perfil_espectroscopios_empieza_por_consultas_cortas(self):
        plan=visual.plan_busquedas("Cómo funcionan los espectroscopios")
        self.assertEqual([x[0] for x in plan[:3]],
                         ["spectroscope","spectrometer","spectrograph"])
        self.assertTrue(all(x[1] for x in plan))

    def test_rechaza_cero_y_dos_fotos(self):
        with patch.object(visual,"estado_commons",return_value={"bloqueado":False}):
            with patch("consultas_generales_dn45.consultas_genericas",
                       return_value=[]):
                with self.assertRaisesRegex(RuntimeError,"no hay consultas"):
                    visual.buscar_banco("Un fenómeno desconocido xyz","",
                                       buscar=lambda *x:None)
            count=[0]
            def solo_dos(consulta,pistas,usados):
                count[0]+=1
                if count[0]>2:return None
                return foto_ficticia(count[0],consulta)
            with self.assertRaisesRegex(RuntimeError,"solo 2 de 3"):
                visual.buscar_banco(TEMA,"",buscar=solo_dos)

    def test_fotograma_con_fotografia_grande_y_subtitulo(self):
        img=Image.new("RGB",(1100,800),(20,90,160))
        fondo=visual._marco_foto(img,3)
        self.assertEqual(fondo.size,(540,960))
        out=visual._render_frame(fondo,TEMA,"El aire caliente asciende",0.2)
        self.assertEqual(out.size,(540,960))
        self.assertNotEqual(out.getpixel((60,400)),out.getpixel((60,830)))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "FFmpeg requiere Ubuntu")
class RenderCompletoDN45(unittest.TestCase):
    def test_render_fotos_voz_y_auditoria_de_archivos(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)
            videos=t/"videos"
            banco=videos/"imagenes_dn45"
            videos.mkdir()
            audio=t/"audio.wav"
            descripcion=t/"descripcion.txt"
            descripcion.write_text("Cómo se forman los huracanes. "
                                   "Curiosidad científica original.",
                                   encoding="utf-8")
            with wave.open(str(audio),"wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(12000)
                wav.writeframes(bytes(12000*2*4))
            plan=[
                {"inicio":i*.5,"frase":"Los huracanes muestran nubes "
                 "en espiral desde el espacio",
                 "clave":"general","consulta":"","pistas":()}
                for i in range(8)
            ]
            n=[0]
            def buscar(consulta,pistas,usados):
                n[0]+=1
                return foto_ficticia(n[0],consulta)
            original=(
                visual.VIDEOS,visual.BANCO,visual.INFORME,
                motor.VIDEO,motor.CREDITOS,motor.DESCRIPCION,
                motor.AUDIO,motor.TIEMPO_ESCENA
            )
            with (patch.object(visual,"RAIZ",t),
                  patch.object(visual,"VIDEOS",videos),
                  patch.object(visual,"BANCO",banco),
                  patch.object(visual,"INFORME",videos/"informe_imagenes_dn45.json"),
                  patch.object(visual,"estado_commons",return_value={"bloqueado":False}),
                  patch.object(motor,"VIDEO",videos/"short.mp4"),
                  patch.object(motor,"CREDITOS",videos/"creditos.txt"),
                  patch.object(motor,"DESCRIPCION",descripcion),
                  patch.object(motor,"AUDIO",audio),
                  patch.object(motor,"TIEMPO_ESCENA",.5),
                  patch.object(motor,"plan_de_escenas",return_value=plan),
                  patch.object(motor,"subtitulos_fase25",
                               return_value=([(0,4,"El huracán gira sobre el mar")],
                                             {"bloques":1,"pausas_detectadas":0})),
                  patch.object(motor,"buscar_foto",side_effect=buscar)):
                resultados=visual.montar(TEMA,"El huracán gira sobre el mar",4)
                self.assertEqual(resultados[1],6)
                self.assertTrue((videos/"short.mp4").stat().st_size>30000)
                (videos/"formato_nebular.json").write_text(
                    json.dumps({"formato":"cientifico","escenas":resultados[0]})
                )
                # El validador usa RAIZ para rutas del repositorio, pero en
                # esta prueba se emplean rutas locales independientes.
                with patch.object(qa,"RAIZ",t):
                    informe=qa.comprobar(
                        videos/"informe_imagenes_dn45.json",
                        videos/"informe_clips_nebular.json",
                        videos/"formato_nebular.json"
                    )
                self.assertEqual(informe["imagenes_unicas"],6)
                self.assertEqual(informe["planos"],8)
                self.assertEqual(informe["cobertura_visual"],1.0)
                info=subprocess.run([
                    "ffprobe","-v","error","-show_entries",
                    "stream=width,height","-of","json",
                    str(videos/"short.mp4")
                ],capture_output=True,text=True,check=True)
                self.assertIn('"width": 540',info.stdout)
                self.assertIn('"height": 960',info.stdout)


if __name__=="__main__":
    unittest.main()
