# Generación privada por lotes — Dato Nebular y Alerta Binaria (DN/AB-50)

## Cuatro workflows nuevos

En **GitHub → Actions → elegir workflow → Run workflow (rama main)**:

| Canal | Workflow | Límite por lote | Qué ejecuta |
|---|---|---:|---|
| Dato Nebular | **Dato Nebular - Generar lote de Shorts privados** | 1–6 | `dato_nebular_publicar.yml` para cada Short |
| Dato Nebular | **Dato Nebular - Generar lote de documentales privados** | 1–3 | `dato_nebular_documentales.yml` para cada largo |
| Alerta Binaria | **Alerta Binaria - Generar lote de Shorts privados** | 1–6 | `alerta_binaria_publicar.yml` para cada Short; A/B alterno |
| Alerta Binaria | **Alerta Binaria - Generar lote de vídeos largos privados** | 1–3 | `alerta_binaria_largos.yml` para cada largo |

**Hay que escoger `GENERAR_PRIVADO`** en la confirmación. La opción predeterminada `NO_EJECUTAR` no lanza nada.

**Cantidad:** elegir 1–6 para Shorts o 1–3 para largos. Los catálogos deben contener suficientes temas nuevos.

**Temas (opcional):** escribe el título EXACTO de los Shorts, o el ID EXACTO de los documentales, separados mediante `|` (barra vertical). Debe haber tantos como `cantidad`. Si dejas el campo vacío, el sistema elige los primeros temas del catálogo no registrados ni reservados.

Ejemplo de 2 Shorts de Alerta Binaria:

```text
Qué hacer ante un SMS que pide actualizar datos bancarios|Cómo identificar un remitente sospechoso en un correo
```

Ejemplo de 2 largos de Alerta Binaria:

```text
sms-bancarios|codigos-qr
```

No es posible pedir más vídeos que temas disponibles. La reserva de cada tema dura 24 horas; si hay un fallo de GitHub, consulta la reserva y el historial antes de lanzar otro lote.

## Funcionamiento y seguridad

1. El controlador comprueba el catálogo y el historial. Si detecta duplicados o faltan temas, **falla antes de gastar recursos**.
2. Registra reservas temporales en `canales/<canal>/reservas_lotes.json` y crea una ejecución individual por vídeo.
3. Los workflows de cada canal tienen concurrencia propia: **un lote se pide con un botón, pero los vídeos pueden generarse en cola, no en paralelo**. Esto evita colisiones con las subidas y los historiales.
4. Cada vídeo debe pasar sus controles editoriales, fotográficos, de montaje y de privacidad. Si falla, no se publica ni se fuerza una versión de texto sin imágenes.
5. Todos los vídeos llegan a YouTube **en PRIVADO**. No hay publicación abierta automática, ni llamadas a Instagram desde el nuevo sistema de documentales.
6. GitHub Actions permite inspeccionar cada ejecución. Los artefactos en un repositorio público **no contienen el MP4 privado**: solo imágenes de revisión, miniaturas y resultados técnicos cuando corresponda.

## Documentales de Alerta Binaria

El nuevo workflow **Alerta Binaria - Generar vídeo largo privado** permite escoger un `tema_id` individual, o dejarlo vacío para usar el siguiente. Genera narración española con Piper, siete capítulos de contenido propio, fotografías con atribución y pantallas informativas, MP4 1280×720, tres miniaturas y descripción con capítulos y fuentes.

Temas iniciales:

- `sms-bancarios`: SMS bancarios falsos, comprobación independiente y reacción ante una incidencia.
- `codigos-qr`: códigos QR manipulados, comprobación de destino y protección de pagos y credenciales.

Este motor es **nuevo**. Las pruebas de código y FFmpeg están automatizadas, pero antes de publicar al público debe revisarse un documental real de cada tipo: precisión del audio, fotografías seleccionadas, sincronización, título y miniatura.

## Qué se ha mejorado en Dato Nebular

La búsqueda de Shorts intenta reunir hasta **cinco fotografías** del mismo concepto, manteniendo **tres como mínimo obligatorio** para no impedir contenidos que solo dispongan de tres imágenes auténticas con licencia. Los casos sin las tres imágenes siguen bloqueados. También se conserva el control DN-49 contra especies e imágenes equivocadas.

## Notas sobre cuota y costes

Las voces, descargas, FFmpeg, los modelos locales, la subida a YouTube y el tiempo de GitHub Actions siguen consumiendo recursos. Pedir seis vídeos **no acelera seis veces** la producción. No encadenes múltiples lotes mientras los anteriores estén ejecutándose: comprueba primero Actions e historial.


## DN-50 / AB-56: mejoras de contenido y auditoría (22/11/2026)

**Dato Nebular:** el selector de fotografías de Shorts compara términos del
guion en español con el título de los archivos de Commons en español e inglés,
incluyendo un vocabulario científico limitado y explícito. El informe
`videos/informe_imagenes_dn45.json` muestra qué escenas carecen de coincidencia
textual en el título. **Una coincidencia en metadatos no demuestra que la imagen
represente el concepto**; la revisión visual continúa siendo obligatoria.

**Alerta Binaria:** el catálogo `canales/alerta_binaria/temas_largos.json`
incluye también `doble-factor`, `gestores-contrasenas` y
`copias-seguridad-321`. Cada uno contiene 7 capítulos originales,
fuentes de CISA/INCIBE y un guion de unos 700 términos. Son temas preparados
para el generador privado, **no vídeos ya generados**.

**Los dos canales:** antes de cada subida privada se realiza
`auditoria_audiovisual.py`, que comprueba formato, duración, presencia de
narración, varios fotogramas separados y nivel de audio. Bloquea MP4 negros,
congelados o silenciosos y deja un informe JSON. No verifica el sentido de las
imágenes, los permisos comerciales ni las afirmaciones editoriales.

```bash
python -m unittest -v test_auditoria_audiovisual test_relevancia_escenas_dn50 test_documentales_alerta_ab50
```

No pulsar repetidamente el botón de lote ante un fallo posterior a una subida:
comprobar antes el historial y el canal de YouTube Studio.
