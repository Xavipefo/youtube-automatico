# Integración comercial — diseño seguro (desactivado por defecto)

Aplicable a los canales gestionados por este repositorio. No cambia la generación ni la publicación existente.

## Contrato de integración
- Sin campaña aprobada, producir exactamente el contenido editorial normal.
- Leer configuración de campaña desde almacenamiento privado o variables protegidas. Nunca guardar contratos, datos personales, credenciales ni importes negociados en este repositorio público.
- Campos mínimos: campaign_id, channel, format, approved, valid_from, valid_until, approved_script, disclosure, landing_url, coupon (opcional), asset_rights_confirmed.
- Exigir aprobación humana, vigencia, coincidencia de canal y formato, derechos de uso y URL HTTPS autorizada antes de incorporar publicidad.
- Si falta un campo o falla una validación, detener el trabajo patrocinado; no sustituir el anuncio por texto inventado.
- Integrar únicamente el guion aprobado, sin atribuir experiencias personales inexistentes ni garantizar resultados.
- Mostrar y narrar identificación publicitaria clara; incluir declaración en descripción y activar indicador de promoción pagada en YouTube cuando corresponda. Para afiliación, identificar enlaces con comisión. En Shorts utilizar código o enlace de perfil autorizado.
- Guardar vídeo como privado para revisión previa; nunca publicar una campaña sin aprobación final.
- Registrar campaign_id, video_id, fecha, formato y resultados a 7/30 días en registro privado.
- Pruebas necesarias: campaña ausente, expirada, no aprobada, canal incorrecto, derechos ausentes, URL inválida, publicidad correctamente identificada, regresión editorial sin campaña.
- Integración de código pendiente de revisar los puntos reales de guion, renderizado y subida. Este documento no habilita campañas ni modifica workflows.
