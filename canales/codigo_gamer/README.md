# Código Gamer — base independiente (v0.1)

Este directorio es el **punto de partida** para el futuro canal gaming. No depende de las credenciales de Dato Nebular ni de Alerta Binaria. Se ha preparado en una rama de desarrollo, sin tocar los workflows existentes.

## Qué funciona ya

- Dos temas editoriales con afirmaciones individualmente asociadas a fuentes oficiales.
- Validación de origen HTTPS y estado de confirmación, sin conectarse a APIs de noticias.
- Preparación local de un guion, una descripción con enlaces y un plan de escenas en JSON.
- Estado obligatorio de revisión humana y publicación automática desactivada.
- Workflow manual de GitHub Actions que produce un artefacto de revisión (no renderiza ni publica).

## Uso local

Desde la raíz del repositorio:

    python canales/codigo_gamer/preparar_contenido.py

O seleccionando un tema:

    python canales/codigo_gamer/preparar_contenido.py --tema gta6-jason-lucia

Se crean archivos en canales/codigo_gamer/salida/:
- guion.txt
- descripcion.txt
- plan.json

## Cuidados editoriales

- **Nunca** asumir que una fuente oficial respalda automáticamente todos los detalles: revisarla.
- Las fechas de verificación del JSON indican cuándo se comprobó el contenido, no que se vuelva a consultar automáticamente.
- No crear titulares ni citas inventadas ni usar vídeos de otros autores sin permisos.
- Antes de convertir un guion en vídeo, comprobar manualmente su actualidad.
- Las credenciales de YouTube del tercer canal deben crearse por separado.
- El lanzamiento de GTA VI está confirmado por Rockstar para el 19 de noviembre de 2026 (estado a 16 de noviembre de 2026).

## Siguientes módulos, en este orden

1. Selección automática de actualidad con comprobación de fuentes y detección de duplicados.
2. Narración con el motor Piper y revisión del texto antes de generar audio.
3. Motor de visuales originales más material licenciado/propio; Shorts y vídeos largos.
4. Validación de vídeo y subida **privada** con OAuth exclusivo del canal gaming.
5. Programación de publicaciones solo después de comprobar calidad, seguridad y resultados.

## Aislamiento y costes

Los workflows existentes siguen intactos. No se ha habilitado ninguna tarea programada nueva. El workflow de preparación usa workflow_dispatch, es decir, solo se ejecuta cuando se inicia manualmente.

GitHub ofrece runners estándar gratuitos para repositorios públicos, pero **este repositorio es privado**: no ejecutar aquí repetidamente si se busca preservar minutos. Se recomienda mover esta carpeta a un repositorio nuevo después de revisar que no se filtren secretos, datos personales ni materiales con restricciones de uso.

La versión v0.1 **no genera MP4 ni publica en YouTube**; es un núcleo editorial probado de forma separada para adaptar después los módulos multimedia ya existentes.
