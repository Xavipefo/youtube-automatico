"""AB-47: impedir repetir un tutorial de permisos con SMS o fotos genéricas."""
import unittest

from revisar_guion_alerta import revisar, errores_permisos_aplicaciones
from comprobar_montaje_ab42 import relevancia_permisos
from categorias_commons_alerta_ab43 import titulo_pertinente
from PIL import Image
import montar_fotografico_alerta_ab42 as montaje
from imagenes_tematicas_alerta_ab42 import consultas


TEMA = "Cómo revisar permisos de aplicaciones en el móvil"
MALO = (
    "En tu móvil, las aplicaciones pueden acceder a tus datos sin que te lo sepas. "
    "Si ves un mensaje con un enlace que te pide datos personales, es un riesgo. "
    "La señal es el enlace en color rojo. Un ejemplo: un SMS que te pide una clave de acceso. "
    "La primera medida es no hacer clic en el enlace. "
    "La segunda es revisar los permisos de la aplicación. "
    "Recuerda: siempre pregunta a la aplicación por qué necesita esos datos. "
    "Suscríbete a Alerta Binaria para aprender más sobre seguridad digital."
)
BUENO = (
    "Abre los ajustes del móvil para revisar los permisos de tus aplicaciones. "
    "Busca la sección de aplicaciones y elige una aplicación concreta. "
    "Entra en permisos y comprueba si puede utilizar la cámara o ubicación. "
    "Si un acceso no es necesario para sus funciones, puedes limitarlo. "
    "El nombre exacto de la sección depende de tu versión del sistema. "
    "Revisa especialmente las aplicaciones que no utilizas desde hace semanas. "
    "Repasa estos ajustes periódicamente para controlar mejor los datos que compartes."
)


class CoherenciaAB47(unittest.TestCase):
    def test_catalogo_revisado_tambien_exige_ajustes_concretos(self):
        tema = "Cómo comprobar los permisos de privacidad de una aplicación"
        self.assertTrue(errores_permisos_aplicaciones(tema, MALO))
        self.assertFalse(errores_permisos_aplicaciones(tema, BUENO))
        with self.assertRaisesRegex(ValueError,"ajustes/permisos"):
            relevancia_permisos(tema, [{"titulo":"File:Person using smartphone.jpg"}])

    def test_no_confundir_grafico_de_orientacion_con_fotografia(self):
        self.assertFalse(titulo_pertinente(
            "privacidad",
            "File:800x518 smartphone portrait vs landscape orientation.png"
        ))
        self.assertTrue(titulo_pertinente(
            "privacidad","File:Person using smartphone in hand.jpg"
        ))

    def test_historial_reaplica_main_antes_de_guardar(self):
        # AB-105: ahora se recalcula desde main con 5 reintentos, sin
        # rebase de JSON. No exigir el algoritmo antiguo de git pull.
        from pathlib import Path
        workflow=(Path(__file__).resolve().parent /
                  ".github/workflows/alerta_binaria_publicar.yml").read_text()
        i=workflow.index("for intento in 1 2 3 4 5; do")
        j=workflow.index("git fetch origin main",i)
        k=workflow.index("git reset --hard FETCH_HEAD",j)
        m=workflow.index("python registrar_tema.py --canal alerta_binaria",k)
        n=workflow.index('git commit -m "Actualizar historial Alerta Binaria',m)
        o=workflow.index("git push origin HEAD:main",n)
        self.assertTrue(i<j<k<m<n<o)
        self.assertIn("Video ya registrado en main; no duplicar.",workflow[i:o])

    def test_rechaza_teclados_antiguos_para_correo(self):
        for nombre in (
            "File:Flexowriter 2201 keyboard.jpg",
            "File:Albert computer keyboard front.JPG",
            "File:22 Keyboards old keyboard museum.jpg",
        ):
            self.assertFalse(titulo_pertinente("correo",nombre))
        self.assertTrue(titulo_pertinente(
            "correo","File:Person using laptop computer at desk.jpg"))

    def test_esquema_remitente_incluye_domino_ficticio(self):
        tema="Cómo identificar un remitente sospechoso en un correo"
        foto=Image.new("RGB",(540,960),(25,92,131))
        self.assertTrue(montaje.tema_remitente_correo(tema))
        sin=montaje._render_capa(foto,tema,"Mira el remitente",.06,False)
        con=montaje._render_capa(foto,tema,"Mira el remitente",.45,False)
        self.assertNotEqual(sin.getpixel((80,200)),con.getpixel((80,200)))
        self.assertFalse(montaje.tema_remitente_correo(
            "Cómo funciona un correo electrónico"))

    def test_solo_fotos_aptas_en_categoria_privacidad(self):
        self.assertFalse(titulo_pertinente(
            "privacidad","File:Laptop privacy smartphone.jpg"
        ))
        self.assertFalse(titulo_pertinente(
            "privacidad","File:Feature phone with keypad.jpg"
        ))
        self.assertTrue(titulo_pertinente(
            "privacidad","File:Smartphone in hand 2026.jpg"
        ))

    def test_esquema_real_de_permisos_se_dibuja_sobre_foto(self):
        tema="Cómo comprobar los permisos de privacidad de una aplicación"
        foto=Image.new("RGB",(540,960),(35,80,125))
        inicio=montaje._render_capa(
            foto,tema,"Revisa los permisos",.06,False
        )
        panel=montaje._render_capa(
            foto,tema,"Revisa los permisos",.45,False
        )
        self.assertNotEqual(inicio.getpixel((70,200)),panel.getpixel((70,200)))
        relevancia_permisos(tema,[{"titulo":"File:Smartphone in hand.jpg"}],esquema=True)
        with self.assertRaisesRegex(ValueError,"ajustes/permisos"):
            relevancia_permisos(tema,[{"titulo":"File:Smartphone in hand.jpg"}])
        with self.assertRaisesRegex(ValueError,"portátiles"):
            relevancia_permisos(tema,[{"titulo":"File:Laptop privacy smartphone.jpg"}],esquema=True)

    def test_guion_real_incorrecto_debe_ser_rechazado(self):
        i = revisar(TEMA, MALO)
        self.assertEqual(i["estado"], "bloqueado")
        self.assertTrue(any("AB-47" in x for x in i["errores"]))

    def test_guion_con_pasosen_ajustes_supera_reglas_ab47(self):
        self.assertEqual(errores_permisos_aplicaciones(TEMA, BUENO), [])

    def test_otro_tema_no_recibe_restricciones_de_permisos(self):
        self.assertEqual(errores_permisos_aplicaciones(
            "Cómo detectar un código QR fraudulento", "Revisa el código QR."
        ), [])

    def test_fotos_reales_malas_rechazadas(self):
        with self.assertRaisesRegex(ValueError, "portátiles"):
            relevancia_permisos(TEMA, [
                {"titulo":"File:Laptop-2411303.jpg"},
                {"titulo":"File:Smart phone device.jpg"},
            ])
        with self.assertRaisesRegex(ValueError, "ajustes/permisos"):
            relevancia_permisos(TEMA, [
                {"titulo":"File:Woman on a mobile phone.jpg"},
                {"titulo":"File:Man using smartphone.jpg"},
            ])

    def test_fotos_del_menu_son_validas(self):
        relevancia_permisos(TEMA, [
            {"titulo":"File:Android app permissions settings.jpg"},
            {"titulo":"File:Modern smartphone.jpg"},
        ])

    def test_banco_privacidad_no_prioriza_portatiles(self):
        categoria, plan=consultas(TEMA)
        self.assertEqual(categoria, "privacidad")
        self.assertTrue(all("laptop" not in q for q,_ in plan))


if __name__ == "__main__":
    unittest.main()
