#!/usr/bin/env python3
# ============================================================
# AB-35.2 - GUIONES RESISTENTES Y FIELES AL TEMA
# Exclusivo de Alerta Binaria.
# No modifica generar_guion_local.py
# ============================================================

import argparse
import itertools
import re
from pathlib import Path

import generar_guion_local as original

from revisar_guion_alerta import (
    DOMINIOS,
    relacion_tema,
    revisar,
)


# ============================================================
# CONSERVAR FUNCIONES ORIGINALES
# ============================================================

GENERAR_ORIGINAL = original.generar

PROMPT_ORIGINAL = original.crear_prompt

CORRECCION_ORIGINAL = (
    original.correccion_siguiente_alerta
)

VALIDO_ORIGINAL = original.generar_guion_valido


# ============================================================
# IDENTIFICADORES INTERNOS
# ============================================================

ETIQUETAS_INTERNAS = [
    nombre
    for nombre in DOMINIOS
    if "_" in nombre
]

EXPLICACIONES = {
    "enlace_pulsado": (
        "haber pulsado un enlace sospechoso "
        "y los pasos posteriores"
    ),
    "enlaces": "enlaces web y su destino real",
    "correo": "mensajes de correo electrónico",
    "contrasenas": "contraseñas de las cuentas",
    "copias": "copias de seguridad",
}


# ============================================================
# ELIMINAR ETIQUETAS DE AUDITORÍA
# ============================================================

def limpiar_etiquetas(texto):

    texto = str(texto or "")

    for nombre in sorted(
        ETIQUETAS_INTERNAS,
        key=len,
        reverse=True
    ):

        reemplazo = EXPLICACIONES.get(
            nombre,
            nombre.replace("_", " ")
        )

        texto = re.sub(
            r"\b" + re.escape(nombre) + r"\b",
            reemplazo,
            texto,
            flags=re.I
        )

    return texto


# ============================================================
# DETECTAR TEMA DE ENLACE YA PULSADO
# ============================================================

def tema_de_enlace_ya_pulsado(tema):

    try:

        relacion = relacion_tema(
            tema,
            ""
        )

        return (
            "enlace_pulsado"
            in relacion["dominios_tema"]
        )

    except (
        KeyError,
        TypeError,
        ValueError
    ):

        return False


# ============================================================
# CREAR PROMPT MEJORADO
# ============================================================

def crear_prompt_mejorado(
    tema,
    ruta_prompt,
    correccion="",
    borrador=""
):

    # Mantener Dato Nebular independiente.

    if Path(ruta_prompt).parent.name != "alerta_binaria":

        return PROMPT_ORIGINAL(
            tema,
            ruta_prompt,
            correccion,
            borrador
        )

    # ========================================
    # CORREGIR ETIQUETAS INTERNAS
    # ========================================

    correccion = limpiar_etiquetas(
        correccion
    )

    # No permitir que Qwen copie un borrador
    # que contiene identificadores técnicos.

    contiene_etiquetas = any(

        re.search(
            r"\b" + re.escape(etiqueta) + r"\b",
            borrador,
            re.I
        )

        for etiqueta in ETIQUETAS_INTERNAS
    )

    if contiene_etiquetas:

        borrador = ""

    # ========================================
    # GENERAR PROMPT ORIGINAL
    # ========================================

    prompt = PROMPT_ORIGINAL(
        tema,
        ruta_prompt,
        correccion,
        borrador
    )

    # ========================================
    # REFORZAR CALIDAD DEL GUION
    # ========================================

    prompt += (
        "\n\nIMPORTANTE: "
        "Escribe únicamente la narración. "
        "No uses identificadores técnicos, "
        "nombres de comprobaciones ni "
        "palabras con guiones bajos. "
        "No inventes señales de fraude. "
        "El color, la negrita o el aspecto "
        "de un enlace no prueban que sea peligroso. "
        "AB-41 RETENCIÓN: la PRIMERA frase debe mostrar "
        "la situación exacta de riesgo o señal verificable, "
        "sin saludo ni explicación genérica. "
        "En las frases siguientes explica qué indicio "
        "debe comprobar el espectador y ofrece medidas "
        "proporcionales, concretas y seguras. "
        "No adelantes conclusiones no respaldadas. "
        "Escribe exactamente 7 frases completas, con un total de "
        "80–88 palabras (objetivo 84, unas 12 palabras por frase). "
        "Cuenta las palabras antes de responder; nunca superes 100. "
        "No añadas un saludo ni una segunda llamada a la acción."
    )

    # AB-47: los tutoriales de permisos requieren una ruta real de menú.
    tema_normal = original.normalizar(tema)
    if ("permis" in tema_normal and "aplicacion" in tema_normal):
        prompt += (
            "\\nAB-47: ENSEÑA A REVISAR PERMISOS: abrir Ajustes o "
            "Configuración del móvil, entrar en Aplicaciones o Privacidad, "
            "seleccionar la aplicación, comprobar cámara, micrófono o "
            "ubicación y revocar accesos innecesarios. "
            "No sustituyas este procedimiento por SMS, enlaces ni phishing. "
            "No inventes nombres exactos de menús universales: pueden "
            "variar según Android, iOS y versión. Respeta las siete frases."
        )

    # ========================================
    # CORRECCIÓN PARA ENLACES YA PULSADOS
    # ========================================

    if tema_de_enlace_ya_pulsado(tema):

        prompt += (
            "\nEL TEMA DESCRIBE UNA ACCIÓN "
            "YA REALIZADA: el usuario ya pulsó "
            "un enlace sospechoso. "

            "NO expliques solamente cómo evitar "
            "pulsarlo. "

            "Menciona literalmente "
            "'Si pulsaste un enlace sospechoso' "
            "y explica las acciones DESPUÉS del clic. "

            "Distingue entre abrir una página "
            "y haber introducido datos o "
            "descargado archivos: abrirla no implica "
            "por sí solo el robo de contraseñas. "

            "Recomienda cerrar la página, "
            "no introducir datos, acceder al "
            "sitio oficial y, solo si introdujo "
            "una contraseña, cambiarla desde "
            "la web o aplicación legítima. "

            "Si facilitó datos bancarios, "
            "contactar con su entidad. "

            "Escribe 7 frases completas "
            "de 80 a 88 palabras en total."
        )

    return prompt


# ============================================================
# CORREGIR INSTRUCCIONES ENTRE INTENTOS
# ============================================================

def correccion_siguiente_segura(
    tema,
    guion,
    error
):

    ajuste = CORRECCION_ORIGINAL(
        tema,
        guion,
        error
    )

    # Traducir identificadores de auditoría.

    ajuste = limpiar_etiquetas(
        ajuste
    )

    if tema_de_enlace_ya_pulsado(tema):

        ajuste += (
            " El espectador YA pulsó el enlace: "
            "explica cómo actuar ahora; "
            "no confundas esta situación "
            "con prevenir el clic."
        )

    if len(guion.split())>100 or "demasiado largo" in str(error).casefold():
        ajuste = ("Reescribe las siete frases en 80–88 palabras en total. "
                  "Conserva el riesgo, la comprobación y las acciones seguras; "
                  "elimina reiteraciones y adjetivos. No cortes frases. " + ajuste)
    return ajuste[:900]


# ============================================================
# DIVIDIR TEXTO EN FRASES COMPLETAS
# ============================================================

def dividir_frases(texto):

    return [

        frase.strip()

        for frase in re.split(
            r"(?<=[.!?])\s+",
            str(texto).strip()
        )

        if frase.strip()
    ]


# ============================================================
# DETECTAR SEÑALES DE ENLACES NO FIABLES
# ============================================================

def senal_de_enlace_no_fiable(
    frase,
    tema
):

    tema_normalizado = original.normalizar(
        tema
    )

    if not any(
        palabra in tema_normalizado

        for palabra in (
            "enlace",
            "link",
            "url"
        )
    ):

        return False

    frase_normalizada = original.normalizar(
        frase
    )

    indica_color = (

        any(
            palabra in frase_normalizada

            for palabra in (
                "enlace",
                "link",
                "url"
            )
        )

        and

        any(
            palabra in frase_normalizada

            for palabra in (
                "color",
                "rojo",
                "negrita"
            )
        )
    )

    aclaracion = any(

        expresion in frase_normalizada

        for expresion in (
            "no demuestra",
            "no prueba",
            "no permite saber",
            "no es una senal"
        )
    )

    return (
        indica_color
        and not aclaracion
    )


# ============================================================
# VALIDACIÓN COMPLETA
# ============================================================

def candidato_valido(
    tema,
    guion
):

    try:

        # ====================================
        # VALIDACIÓN ORIGINAL
        # ====================================

        original.validar_guion(
            guion,
            tema,
            "alerta_binaria"
        )

        # ====================================
        # AUDITORÍA EDITORIAL
        # ====================================

        cierre = original.FRASES[
            "alerta_binaria"
        ][0]

        informe = revisar(
            tema,
            guion.rstrip() + " " + cierre
        )

        return not informe.get(
            "errores"
        )

    except (
        ValueError,
        RuntimeError,
        TypeError,
        KeyError
    ):

        return False


# ============================================================
# RECUPERAR BORRADORES DEMASIADO LARGOS
# ============================================================

def recortar_frases_completas(
    texto,
    tema
):

    frases = dividir_frases(
        texto
    )

    total = len(
        frases
    )

    if not 5 <= total <= 12:

        return None

    # ========================================
    # IDENTIFICAR FRASES NO APTAS
    # ========================================

    descartadas = set()

    for indice, frase in enumerate(frases):

        senal_incorrecta = (
            senal_de_enlace_no_fiable(
                frase,
                tema
            )
        )

        etiqueta_interna = any(

            re.search(
                r"\b" + re.escape(etiqueta) + r"\b",
                frase,
                re.I
            )

            for etiqueta in ETIQUETAS_INTERNAS
        )

        if (
            senal_incorrecta
            or etiqueta_interna
        ):

            descartadas.add(
                indice
            )

    # No eliminar apertura o cierre
    # para fabricar una narración incompleta.

    if (
        0 in descartadas
        or total - 1 in descartadas
    ):

        return None

    centrales = [

        indice

        for indice in range(
            1,
            total - 1
        )

        if indice not in descartadas
    ]

    mejor = None

    mejor_puntuacion = None

    # ========================================
    # BUSCAR COMBINACIONES VÁLIDAS
    # ========================================

    for cantidad in range(
        5,
        min(9, total) + 1
    ):

        for seleccion in itertools.combinations(
            centrales,
            cantidad - 2
        ):

            indices = (
                (0,)
                + seleccion
                + (total - 1,)
            )

            candidato = " ".join(

                frases[indice]

                for indice in indices
            )

            palabras = len(
                candidato.split()
            )

            if not 70 <= palabras <= 100:

                continue

            # No aprobar automáticamente
            # sin superar las auditorías.

            if not candidato_valido(
                tema,
                candidato
            ):

                continue

            puntuacion = (
                cantidad,
                -abs(palabras - 88)
            )

            if (
                mejor_puntuacion is None
                or puntuacion > mejor_puntuacion
            ):

                mejor = candidato

                mejor_puntuacion = puntuacion

    return mejor


# ============================================================
# GENERADOR RESISTENTE AB-35.2
# ============================================================

def generar_robusto(
    tema,
    ruta_prompt,
    temperatura,
    correccion="",
    borrador=""
):

    # ========================================
    # GENERAR MEDIANTE QWEN3
    # ========================================

    texto = GENERAR_ORIGINAL(
        tema,
        ruta_prompt,
        temperatura,
        correccion=correccion,
        borrador=borrador
    )

    # ========================================
    # PROTEGER DATO NEBULAR
    # ========================================

    if Path(ruta_prompt).parent.name != "alerta_binaria":

        return texto

    # ========================================
    # DETECTAR IDENTIFICADORES INTERNOS
    # ========================================

    filtradas = [

        etiqueta

        for etiqueta in ETIQUETAS_INTERNAS

        if re.search(
            r"\b" + re.escape(etiqueta) + r"\b",
            texto,
            re.I
        )
    ]

    if filtradas:

        raise ValueError(
            "Qwen copió identificadores internos: "
            + ", ".join(filtradas[:3])
            + ". Reescribe el tema con lenguaje natural."
        )

    # ========================================
    # NO MODIFICAR GUIONES CORTOS
    # ========================================

    if len(texto.split()) <= 100:

        return texto

    # ========================================
    # RECUPERAR GUIONES LARGOS
    # ========================================

    recuperado = recortar_frases_completas(
        texto,
        tema
    )

    if recuperado:

        print(
            "AB-35.2: recuperadas frases completas:",
            len(texto.split()),
            "->",
            len(recuperado.split()),
            "palabras.",
            flush=True
        )

        return recuperado

    # ========================================
    # SOLICITAR NUEVA REDACCIÓN
    # ========================================

    print(
        "AB-35.2: sin recorte seguro; "
        "se solicitará reescritura.",
        flush=True
    )

    return texto


# ============================================================
# GUION DE CONTINGENCIA ESPECÍFICO
# ============================================================

# Exclusivamente para los temas indicados.
# No se utiliza para otros asuntos.
# Solo se acepta si supera las auditorías.

GUIÓN_ENLACE = (
    "Si pulsaste un enlace sospechoso, "
    "evita introducir datos o descargar "
    "archivos desde esa página. "

    "Abrirlo no implica necesariamente "
    "que te hayan robado información, "
    "pero conviene actuar con cuidado. "

    "Cierra la página y entra al servicio "
    "escribiendo su dirección oficial "
    "en el navegador. "

    "Si escribiste una contraseña, "
    "cámbiala desde la aplicación legítima "
    "y activa la verificación en dos pasos. "

    "Si facilitaste datos bancarios, "
    "llama a tu entidad usando su número oficial. "

    "Revisa tus cuentas para detectar accesos "
    "o movimientos que no reconozcas. "

    "Si descargaste algo sospechoso, "
    "no lo abras y analiza el dispositivo "
    "con una herramienta de seguridad."
)



# AB-70: alternativa verificada solo para el tema exacto de asistencia
# técnica fallido en el ciclo de pruebas del 23/11/2026.
GUION_ASISTENCIA = (
    "¿Te llaman ofreciendo una asistencia técnica que nunca solicitaste? Un supuesto técnico afirma que tu ordenador está infectado y te pide instalar una aplicación de acceso remoto. Esa llamada puede ser una suplantación para controlar tu dispositivo o robar información. No compartas contraseñas ni códigos de verificación, y no instales programas indicados por desconocidos. Corta la llamada y no obedezcas las indicaciones. Entra tú mismo en la web oficial del fabricante o servicio y contacta con su soporte desde allí. Si ya diste acceso, desconecta el equipo de internet y busca ayuda especializada para revisarlo."
)

# AB-97: narración verificada y específica para el correo que suplanta
# a una empresa de reparto. No se usa si falla la auditoría editorial.
GUION_REPARTO = (
    "¿Te llegó un correo de reparto que exige pagar una tasa? "
    "Los estafadores pueden suplantar a una empresa de reparto con un mensaje "
    "sobre un paquete retenido. El logotipo conocido no demuestra que el "
    "correo sea auténtico. Fíjate en el remitente, los enlaces sospechosos y "
    "las prisas por introducir datos bancarios. No pulses enlaces ni descargues "
    "archivos adjuntos. Si esperas un pedido, abre por tu cuenta la web oficial "
    "de la empresa y comprueba el seguimiento. Si ya compartiste tus datos, "
    "avisa al banco y cambia las contraseñas afectadas."
)


# AB-98: dos respaldos editoriales de 7 frases para los fallos del 26/11.
# Se usan SOLO si Qwen agota sus intentos y pasan validación y auditoría.
# No relajar el máximo de 100 palabras ni los controles de seguridad.
GUION_CORREO_PAGO_AB98 = (
    "¿Te llegó un correo que exige pagar inmediatamente? "
    "Los estafadores usan mensajes urgentes para que pagues sin verificar al remitente. "
    "El nombre de una empresa y su logotipo no demuestran autenticidad. "
    "Revisa la dirección del remitente y sospecha si el enlace solicita datos bancarios. "
    "No pulses enlaces ni descargues adjuntos bajo presión. "
    "Si tienes una factura pendiente, entra por tu cuenta en la web oficial y comprueba el importe. "
    "Si ya pagaste o compartiste datos, contacta con tu banco desde sus canales oficiales."
)

GUION_SOPORTE_REDES_AB98 = (
    "¿Un perfil de atención al cliente en redes sociales te pide contraseñas? "
    "Los estafadores crean cuentas falsas que imitan el soporte de empresas conocidas. "
    "Un logotipo o muchos seguidores no demuestran que sea una cuenta auténtica. "
    "Comprueba el usuario y busca el contacto oficial desde la web de la empresa. "
    "No compartas contraseñas, códigos ni datos bancarios mediante mensajes privados. "
    "Evita instalar aplicaciones o abrir enlaces enviados por ese perfil sospechoso. "
    "Si ya facilitaste información, cambia tus claves desde el servicio legítimo y reporta la cuenta."
)


# AB-101: recuperación de la auditoría editorial fallida del 27/11.
# Siete frases con instrucciones concretas para comprobar el dominio,
# solo para el tema exacto y solo tras agotar la generación normal.
GUION_DOMINIO_TIENDA_AB101 = (
    "¿Una tienda online ofrece un precio increíble y dudas de su web? "
    "Antes de comprar, comprueba el dominio de la tienda en la barra del navegador. "
    "Lee la dirección completa: una letra cambiada o un subdominio extraño puede indicar suplantación. "
    "No confundas el nombre visible de la página con el dominio real. "
    "Busca la tienda desde una fuente independiente y compara la dirección oficial. "
    "El candado HTTPS cifra la conexión, pero no garantiza que el vendedor sea fiable. "
    "Si la dirección no coincide, evita pagar y contacta con el comercio mediante su web auténtica."
)


# ============================================================
# COMPROBAR SI EXISTE RESPALDO ESPECÍFICO
# ============================================================

GUION_SORTEO_AB86 = (
    "¿Un sorteo en redes sociales te pide datos bancarios? "
    "Una cuenta falsa puede anunciar premios para conseguir tu información. "
    "Que aparezca un logotipo conocido no demuestra que sea auténtica. "
    "Comprueba las bases del sorteo y el perfil del organizador desde su web oficial. "
    "No compartas códigos de acceso ni datos de tu tarjeta. "
    "Si te exigen pagar para recibir el premio, detén la operación y verifica. "
    "Si ya facilitaste datos bancarios, contacta con tu banco mediante sus canales oficiales."
)

def respaldo_especifico(tema):

    normalizado = original.normalizar(
        tema
    )

    # Respuestas específicas, nunca un respaldo genérico para temas distintos.
    ab98 = {
        original.normalizar("Cómo reconocer un sorteo por redes que pide datos bancarios"): GUION_SORTEO_AB86,
        original.normalizar("Cómo reconocer un correo que te presiona para pagar"): GUION_CORREO_PAGO_AB98,
        original.normalizar("Cómo reconocer un falso servicio de atención al cliente por redes"): GUION_SOPORTE_REDES_AB98,
        original.normalizar("Cómo comprobar el dominio de una tienda online"): GUION_DOMINIO_TIENDA_AB101,
    }
    # AB-ENERO-2027: fallo real 50276213724; guion específico sobre
    # menores y juguetes IoT, sin afirmaciones de vulneraciones concretas.
    ab98[original.normalizar("Cómo proteger los datos de los niños en juguetes conectados")] = "¿Ese juguete conectado pide crear una cuenta para tu hijo? Algunos juguetes infantiles recopilan voz, ubicación o datos personales mediante aplicaciones. Antes de conectarlo, identifica al fabricante y lee qué información recoge y por qué. Comprueba los permisos, el acceso al micrófono y las opciones de privacidad. Usa una contraseña exclusiva, instala actualizaciones oficiales y desactiva funciones innecesarias. Evita compartir nombres o fotografías de niños en perfiles públicos vinculados al juguete. Si no puedes controlar los datos, desconecta el juguete y consulta la política del fabricante."
    # AB-ENERO-2027: cuatro narraciones específicas tras fallos editoriales
    # AB-35 (no se generó voz ni se subió ningún vídeo en estos intentos).
    ab98[original.normalizar("Cinco ajustes de seguridad para tu nuevo móvil de Reyes")] = "¿Estrenas móvil por Reyes sin revisar estos cinco ajustes de seguridad? Primero, instala actualizaciones oficiales del sistema y de las aplicaciones. Segundo, activa un código de bloqueo largo o biometría en Ajustes. Tercero, revisa qué aplicaciones acceden al micrófono, cámara y ubicación. Cuarto, activa la verificación en dos pasos para tus cuentas importantes. Quinto, configura una copia de seguridad y comprueba cómo recuperar tus datos. Si es un teléfono usado, verifica que esté desvinculado de la cuenta anterior antes de introducir información personal."
    ab98[original.normalizar("Qué debes borrar antes de devolver un dispositivo electrónico")] = "Antes de devolver un dispositivo electrónico, protege los datos de tu cuenta. Haz una copia de seguridad de las fotos y archivos que quieras conservar. Cierra las sesiones y desactiva los servicios de localización o búsqueda del dispositivo. Retira tarjetas SIM y memorias externas si las utiliza. Después, ejecuta el restablecimiento de fábrica desde los ajustes oficiales del fabricante. Comprueba que ya no aparece asociado a tus cuentas personales y elimina accesos vinculados. Si no puedes encenderlo o borrar los datos, solicita instrucciones al servicio técnico antes de entregarlo."
    ab98[original.normalizar("Cómo detectar extensiones de navegador que recopilan demasiados datos")] = "¿Una extensión del navegador pide leer todas las páginas que visitas? Ese permiso puede darle acceso a información de los sitios abiertos, según el navegador. Abre el administrador de extensiones y consulta sus permisos antes de mantenerla instalada. Comprueba quién la publica, su web oficial y cuándo recibió su última actualización. Desactiva las extensiones que no uses y elimina las que no puedas justificar. Evita instalar complementos mediante anuncios o enlaces que no hayas verificado. Si una extensión sospechosa tuvo acceso a información sensible, revisa tus cuentas desde una sesión segura."
    ab98[original.normalizar("Cómo comprobar los permisos de una aplicación de teclado")] = "¿Una aplicación de teclado necesita acceso completo a lo que escribes? Algunos teclados ofrecen funciones en la nube, pero debes revisar qué datos envían. Abre Ajustes, entra en Aplicaciones y busca el teclado que utilizas. Comprueba sus permisos de micrófono, contactos y otros accesos cuando corresponda. Revisa la política de privacidad y desactiva opciones de sincronización innecesarias. Si no confías en el desarrollador, selecciona el teclado incluido con tu sistema. Después, retira los permisos que no sean imprescindibles y actualiza la aplicación desde la tienda oficial."
    # AB-87: respaldos editoriales de los tres fallos reales del lote semanal.
    ab98.update({
        original.normalizar("Cómo detectar una oferta falsa en una tienda online"): "¿Esa oferta de una tienda online parece demasiado buena? Una tienda falsa puede copiar fotografías y precios de comercios conocidos. Busca opiniones independientes y comprueba quién vende realmente el producto. Compara el precio con otras tiendas antes de comprar. Revisa el dominio, las condiciones de devolución y los datos de contacto. Evita pagar mediante transferencias a desconocidos si no puedes verificar al vendedor. Si ya pagaste y sospechas un engaño, contacta con tu banco y conserva los justificantes.",
        original.normalizar("Qué hacer si alguien te pide un código de verificación"): "¿Alguien te pide un código de verificación por mensaje? Ese código puede permitir que otra persona entre en tu cuenta. Un supuesto empleado podría fingir que lo necesita para solucionar un problema. No compartas el código aunque conozcas a quien parece enviarte el mensaje. Abre directamente la aplicación oficial y revisa las sesiones activas. Si ya lo compartiste, cambia tu contraseña y cierra las sesiones desconocidas. Activa la verificación en dos pasos y contacta con el soporte oficial si pierdes acceso.",
        original.normalizar("Cómo reconocer una encuesta que exige datos para entregar un regalo"): "¿Una encuesta exige tus datos para entregar un regalo? Podría tratarse de una página que busca conseguir información personal o bancaria. Comprueba quién organiza la promoción desde su página oficial. Lee las condiciones antes de rellenar cualquier formulario. No introduzcas datos de tu tarjeta para recibir un regalo inesperado. Si la encuesta exige un pago o una contraseña, abandona la página sin completar el formulario. Si ya compartiste información bancaria, contacta con tu banco mediante sus canales oficiales.",
    })
    # AB-88: dos respaldos específicos adicionales del lote semanal.
    ab98.update({
        original.normalizar("Cómo reconocer un enlace de pago dentro de una conversación de compraventa"): "¿Te envían un enlace de pago durante una compraventa? En una conversación por chat, un supuesto comprador puede intentar sacarte de la plataforma. El enlace podría llevarte a una página que imita el servicio de pago. No introduzcas datos bancarios en páginas enviadas por desconocidos. Abre directamente la aplicación oficial y comprueba el estado de la compraventa. Revisa las condiciones de pago de la plataforma antes de aceptar dinero. Si ya compartiste datos bancarios, contacta con tu banco mediante sus canales oficiales.",
        original.normalizar("Qué hacer si una copia de seguridad no se puede restaurar"): "¿Tu copia de seguridad falla cuando intentas restaurarla? El problema puede estar en el archivo, la contraseña o la versión del programa. Comprueba que tienes espacio suficiente y que puedes acceder al almacenamiento. Verifica la integridad de la copia con la herramienta que la creó. Guarda una copia de los archivos originales antes de probar otra restauración. Restaura primero una muestra de archivos en una ubicación distinta para evitar sobrescribir información. Si el fallo persiste, consulta el soporte oficial del programa.",
    })
    # AB-150: respaldos navideños específicos, sujetos a las auditorías existentes.
    ab98.update({
        original.normalizar("Cómo evitar una estafa con tarjetas regalo de Navidad"): "¿Te piden comprar tarjetas regalo de Navidad para resolver una deuda? Los estafadores pueden hacerse pasar por conocidos o empleados de una empresa. Una vez compartido el código, pueden gastar el saldo rápidamente. No compartas fotos ni códigos de las tarjetas regalo. Comprueba la petición llamando al supuesto remitente mediante un número que ya conozcas. Rechaza cualquier pago urgente mediante tarjetas regalo que no puedas verificar. Si entregaste el código, contacta con el emisor de la tarjeta y conserva el recibo.",
        original.normalizar("Qué hacer si te piden un pago fuera de la tienda por un regalo navideño"): "¿El vendedor de un regalo navideño te pide pagar fuera de la tienda? Puede estar intentando evitar las protecciones de la plataforma. Una transferencia directa podría dejarte sin opciones de reclamación. No pulses enlaces de pago que te envíen por chat. Abre la tienda oficial y comprueba si el pedido figura en tu cuenta. Paga solo mediante los métodos admitidos por la plataforma. Si ya pagaste y sospechas una estafa, contacta con tu banco y guarda los mensajes.",
        original.normalizar("Cómo detectar un código QR fraudulento en una promoción navideña"): "¿Un código QR promete un descuento en una promoción navideña? Un estafador puede colocar otro código encima del original. Al escanearlo, comprueba el dominio de destino antes de abrir la página. No introduzcas contraseñas ni datos bancarios en una web desconocida. Busca la promoción directamente desde la aplicación oficial del comercio. Si el dominio no coincide, cierra la página y evita pagar. Si ya facilitaste información bancaria, contacta con tu banco mediante sus canales oficiales.",
        original.normalizar("Cómo proteger tu privacidad al compartir fotos familiares de Navidad"): "¿Vas a compartir fotos familiares de Navidad en redes sociales? Una imagen puede revelar tu domicilio, ubicación o datos de menores. Protege la privacidad de tu familia antes de publicar cualquier fotografía. Revisa los permisos de ubicación y elimina los metadatos cuando sea necesario. Configura la audiencia para que solo tus contactos de confianza vean las fotos. No publiques imágenes de otras personas sin su consentimiento. Si una foto revela información sensible, retírala y pide a quienes la recibieron que no la difundan.",
        original.normalizar("Cómo reconocer un mensaje de WhatsApp que suplanta a un familiar en Navidad"): "¿Un familiar te escribe por WhatsApp desde un número nuevo en Navidad? Un estafador puede suplantar su identidad y pedir dinero urgentemente. La foto de perfil no demuestra quién envía el mensaje. No hagas transferencias ni compartas códigos de verificación por el chat. Llama a tu familiar utilizando el número que ya tenías guardado. Si no puedes confirmar su identidad, evita pagar y bloquea el contacto sospechoso. Si ya enviaste dinero, contacta con tu banco y conserva los mensajes.",
    })
    ab98[original.normalizar("Cómo detectar una tienda online falsa de regalos de Navidad")] = "¿Una tienda online de regalos de Navidad ofrece descuentos increíbles? Los estafadores pueden copiar las imágenes y el nombre de un comercio conocido. Comprueba el dominio de la tienda antes de introducir datos personales. Busca opiniones independientes y revisa las condiciones de devolución. No pagues por transferencia a un vendedor que no puedas identificar. Abre la web oficial del comercio para comparar su dirección y sus precios. Si ya pagaste y sospechas un engaño, contacta con tu banco y conserva los justificantes."
    ab98[original.normalizar("Cómo reconocer un SMS falso de entrega de regalos navideños")] = "¿Recibes un SMS sobre la entrega de regalos navideños que exige pagar una pequeña tasa? Un delincuente puede hacerse pasar por una empresa de reparto para robar tus datos bancarios. Comprueba el número de seguimiento en la aplicación oficial del transportista. No pulses el enlace del SMS ni introduzcas tu tarjeta en esa página. Consulta también el estado del pedido desde la tienda donde compraste. Si ya facilitaste tus datos bancarios, llama a tu banco y conserva el mensaje. Bloquea el remitente sospechoso."
    # Respaldo específico tras el fallo editorial de FIN-2026; no omitir auditorías.
    ab98[original.normalizar("Cómo detectar una aplicación falsa para gestionar tus inversiones")] = "¿Una aplicación promete gestionar tus inversiones con beneficios garantizados? Una aplicación falsa puede imitar el nombre y la interfaz de una entidad financiera. Comprueba quién publica la aplicación y contrasta su identidad con la web oficial de la entidad. Desconfía si te exige transferir dinero a cuentas desconocidas para gestionar tus inversiones. No introduzcas contraseñas ni datos bancarios en aplicaciones que no hayas verificado. Consulta si la entidad está autorizada por el supervisor financiero. Si ya enviaste dinero, contacta con tu banco y conserva los justificantes."
    # FIN-2026: recuperación de los nueve temas exactos; mantener todas las auditorías.
    ab98[original.normalizar("Cómo reconocer una falsa alerta de virus en el navegador")] = "¿Tu navegador muestra una alerta de virus que exige llamar? Una falsa alerta puede imitar el aviso de un antivirus para asustarte. No llames al número que aparece ni instales el programa que ofrece. Cierra la pestaña desde el navegador o utiliza el administrador de tareas si se bloquea. Revisa los permisos de notificaciones del sitio y retira los que no reconozcas. Abre tu antivirus habitual y comprueba el equipo desde su interfaz oficial. Si compartiste datos bancarios, contacta con tu banco."
    ab98[original.normalizar("Cómo detectar una estafa mediante un falso alquiler de vivienda")] = "¿Encontraste un alquiler de vivienda demasiado barato para ser real? Una estafa de falso alquiler puede utilizar fotos copiadas y pedir una señal antes de visitar el inmueble. Comprueba la identidad del arrendador y visita la vivienda antes de pagar. Busca las fotografías del anuncio en otros portales para detectar copias. No envíes documentos personales ni dinero a una cuenta sin verificar. Lee el contrato y confirma que quien alquila tiene autorización. Si ya pagaste, conserva los justificantes y contacta con tu banco."
    ab98[original.normalizar("Cómo reconocer una estafa con reservas de hoteles para fin de año")] = "¿Te piden confirmar tus reservas de hoteles para fin de año? Una estafa puede utilizar mensajes que imitan al hotel y solicitan un pago urgente. No pulses el enlace ni compartas los datos de tu tarjeta. Abre directamente la plataforma oficial donde hiciste la reserva y comprueba su estado. Llama al hotel utilizando el teléfono de su página oficial, no el del mensaje. Si te solicitan pagar fuera de la plataforma, verifica primero las condiciones. Si ya pagaste, contacta con tu banco."
    ab98[original.normalizar("Cómo detectar enlaces peligrosos en felicitaciones de Año Nuevo")] = "¿Una felicitación de Año Nuevo te invita a abrir un enlace? Los enlaces peligrosos pueden ocultar páginas falsas que solicitan contraseñas o descargan programas. Comprueba la dirección del enlace sin abrirlo y desconfía si no reconoces el dominio. No introduzcas datos personales para ver una felicitación. Si el mensaje parece proceder de un conocido, confirma con esa persona mediante otro canal. Evita descargar archivos inesperados de felicitaciones de Año Nuevo. Si ya introdujiste tu contraseña, cámbiala desde la web oficial y revisa tus sesiones."
    ab98[original.normalizar("Cinco propósitos de ciberseguridad para empezar bien 2027")] = "¿Quieres empezar 2027 con cinco propósitos de ciberseguridad sencillos? Usa contraseñas diferentes para cada cuenta y guárdalas en un gestor fiable. Activa la verificación en dos pasos, especialmente en tu correo. Actualiza el sistema y las aplicaciones para corregir fallos conocidos. Guarda copias de seguridad de tus documentos y comprueba que puedes restaurarlas. Revisa los permisos de tus aplicaciones y elimina los accesos innecesarios. Estos propósitos de ciberseguridad reducen riesgos cotidianos, aunque ninguna medida garantiza protección absoluta. Empieza por tu cuenta de correo."
    ab98[original.normalizar("Cómo detectar falsas aplicaciones para cumplir tus propósitos de Año Nuevo")] = "¿Una aplicación promete ayudarte a cumplir tus propósitos de Año Nuevo? Las falsas aplicaciones pueden imitar herramientas de hábitos o ejercicio para conseguir datos personales. Comprueba quién publica la aplicación y busca su página oficial antes de instalarla. Revisa los permisos que solicita y rechaza el acceso a contactos o ubicación cuando no sea necesario. No introduzcas datos bancarios en una aplicación desconocida. Lee las condiciones de suscripción y verifica el precio. Si sospechas de una aplicación instalada, retira sus permisos y desinstálala."
    ab98[original.normalizar("Cómo detectar una aplicación falsa de seguimiento de paquetes")] = "¿Un mensaje te pide instalar una aplicación de seguimiento de paquetes? Una aplicación falsa puede imitar a la empresa de reparto para conseguir datos personales. No descargues archivos de instalación desde enlaces enviados por mensajes. Abre la web oficial del transportista y comprueba allí el número de seguimiento. Revisa quién publica la aplicación y sus permisos antes de instalarla. Una herramienta de seguimiento no necesita leer tus mensajes personales. Si ya instalaste una aplicación sospechosa, retira sus permisos, desinstálala y revisa tus cuentas."
    ab98[original.normalizar("Cómo evitar que alguien tome el control de tu número de teléfono mediante SIM swapping")] = "¿Tu teléfono pierde cobertura de repente sin motivo aparente? El SIM swapping es un fraude que puede trasladar tu número de teléfono a otra tarjeta SIM. Así podrían interceptar los códigos de acceso enviados por mensaje. Pide a tu operador protección adicional para cambios de SIM y activa métodos de verificación que no dependan del SMS. No compartas códigos ni datos personales con desconocidos. Si pierdes cobertura inesperadamente, contacta con tu operador por un canal oficial y comprueba si hubo cambios en tu línea."
    ab98[original.normalizar("Cómo proteger tus fotografías y documentos con copias de seguridad cifradas")] = "¿Tus fotografías y documentos están protegidos si pierdes el móvil? Las copias de seguridad cifradas ayudan a impedir que otras personas lean los archivos sin la clave. Activa el cifrado en tu herramienta de copia y utiliza una contraseña robusta. Guarda una copia adicional en un dispositivo separado y conserva la clave de recuperación en un lugar seguro. Comprueba que puedes restaurar algunos documentos sin sobrescribir los originales. Actualiza las copias de seguridad periódicamente. Si pierdes la clave, podrías perder el acceso a tus archivos."
    if normalizado in ab98:
        guion = ab98[normalizado]
        if candidato_valido(tema, guion):
            return guion
        # Mostrar solo los motivos del rechazo, no rebajar la auditoría.
        try:
            original.validar_guion(guion, tema, "alerta_binaria")
        except (ValueError, RuntimeError, TypeError) as err:
            print("AB-ENERO: respaldo rechazado en validador:",str(err),flush=True)
        informe = revisar(tema, guion.rstrip()+" "+original.FRASES["alerta_binaria"][0])
        print("AB-ENERO: respaldo rechazado por editorial:",informe.get("errores",[]),flush=True)
        return None

    permitidos = {
        "que hacer si pulsaste un enlace sospechoso",
        "que hacer si pulsaste un enlace falso",
        "que hacer despues de pulsar un enlace sospechoso",
    }

    if normalizado == original.normalizar(
        "Cómo reconocer un correo que suplanta a una empresa de reparto"
    ):
        return GUION_REPARTO if candidato_valido(
            tema, GUION_REPARTO
        ) else None

    if normalizado == original.normalizar(
        "Cómo detectar una falsa asistencia técnica en una llamada"
    ):
        return GUION_ASISTENCIA if candidato_valido(
            tema, GUION_ASISTENCIA
        ) else None

    if normalizado not in permitidos:

        return None

    if candidato_valido(
        tema,
        GUIÓN_ENLACE
    ):

        return GUIÓN_ENLACE

    return None


# ============================================================
# GENERACIÓN CON RESPALDO
# ============================================================

def generar_guion_valido_resistente(
    tema,
    prompt,
    canal,
    cierre=""
):

    if canal != "alerta_binaria":

        return VALIDO_ORIGINAL(
            tema,
            prompt,
            canal,
            cierre
        )

    try:

        # Primero permitir los cuatro intentos
        # de la generación original.

        return VALIDO_ORIGINAL(
            tema,
            prompt,
            canal,
            cierre
        )

    except RuntimeError as error:

        # No ocultar problemas técnicos
        # del modelo o de llama.cpp.

        if (
            "No se consiguió generar un guion válido"
            not in str(error)

            or

            "Fallo al generar el guion"
            in str(error)
        ):

            raise

        # ====================================
        # BUSCAR ALTERNATIVA ESPECÍFICA
        # ====================================

        respaldo = respaldo_especifico(
            tema
        )

        if respaldo is None:

            raise

        # ====================================
        # VALIDAR ANTES DE ACEPTAR
        # ====================================

        original.validar_guion(
            respaldo,
            tema,
            canal
        )

        informe = revisar(
            tema,
            respaldo + " " + cierre
        )

        if informe.get("errores"):

            raise

        print(
            "AB-35.2: agotados los intentos de Qwen3; "
            "se utiliza una alternativa específica "
            "verificada.",
            flush=True
        )

        return respaldo


# ============================================================
# PROGRAMA PRINCIPAL
# ============================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--canal",
        choices=["alerta_binaria"],
        required=True
    )

    parser.parse_args()

    # ========================================
    # INTEGRAR SIN CAMBIAR ARCHIVO ORIGINAL
    # ========================================

    original.crear_prompt = (
        crear_prompt_mejorado
    )

    original.correccion_siguiente_alerta = (
        correccion_siguiente_segura
    )

    original.generar = (
        generar_robusto
    )

    original.generar_guion_valido = (
        generar_guion_valido_resistente
    )

    # ========================================
    # EJECUTAR GENERADOR EXISTENTE
    # ========================================

    original.main()


# ============================================================
# EJECUCIÓN
# ============================================================

if __name__ == "__main__":

    main()
