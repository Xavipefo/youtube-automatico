# Afiliacion comercial — fase 1 (publicidad bloqueada)

Nucleo offline compartido por los tres canales. No contiene enlaces reales, datos privados, credenciales ni recursos de marca. El registro privado vive en XAX333 Partnerships y no debe publicarse con su web. No se lee automaticamente de red ni de secretos.

- planificar: elegibilidad por canal, formato, etiquetas exactas, estado, autorizacion escrita vigente, contrato, integridad de activos, intervalo editorial y duplicados. El historial debe incluir TODOS los videos, ordenados y completos. Seleccion determinista por id; intervalo inicial propuesto de cinco videos.
- descripcion_borrador: vista previa local con aviso antes del enlace. No publicar. No hay descuentos si no se han autorizado y no siguen vigentes.
- barrera_subida: conserva descripcion organica; bloquea manifiesto comercial o marcadores y dominios de seguimiento conocidos. No es un detector universal de publicidad audiovisual.
- registrar_evento: registro local JSONL; no registra enlaces ni secretos. Todavia no se conecta a resultados reales de YouTube.

Pruebas offline: `python -m unittest -v test_afiliacion`. No requiere red, credenciales, FFmpeg ni workflow.

## Antes de activar
Confirmar por escrito YouTube, contenido original asistido por IA y uso de activos; registrar evidencia, caducidad y SHA256 de originales. No copiar ni modificar recursos sin permiso. No reutilizar contenido de marcas por IA, no generar testimonios ficticios. Verificar los textos y ofertas contra fuentes y contrato. Guardar enlaces y evidencia solo en almacenamiento privado; exportar exclusivamente los datos necesarios al entorno local autorizado.

Fase 2 pendiente: conectar planificador a plan editorial y registro persistente completo, renderizar segmentos, comprobar duraciones y pistas, revisar cada video y declaracion comercial en YouTube, verificar que enlaces y aviso coinciden, guardar video_id e inventario de retirada. No se ha habilitado ningun camino de subida comercial; la barrera es deliberadamente absoluta. Ningun cambio de workflow. No se debe eliminar la barrera hasta completar y validar fase 2.


## Herramientas operativas offline

`afiliacion_operativa.py preparar --help` explica los parametros para un borrador local privado; requiere confirmar el historial completo. Con interruptor desactivado no crea archivos. El paquete contiene un brief sin guion aprobado, una descripcion de vista previa y el manifiesto bloqueado por los publicadores. No ejecutar desde workflows de produccion. `afiliacion_operativa.py inventario-retirada --help` permite listar videos conocidos de una marca, sin modificar YouTube. Validacion: `python -m unittest -v test_afiliacion test_afiliacion_operativa`.
