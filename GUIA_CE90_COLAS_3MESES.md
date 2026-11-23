# CE-90 — Colas editoriales DN / AB, 24-11-2026 a 23-02-2027

Hay seis formatos entre los tres canales, cuatro aquí: `canales/{dato_nebular,alerta_binaria}/cola_shorts.json` y `cola_documentales.json`.

**Dato Nebular:** 16:30, 20:30, 23:30 diariamente; documentales miércoles 21:45 y domingo 18:30.
**Alerta Binaria:** 17:00, 21:30, 23:45 diariamente; documental jueves 19:30.

El calendario completo está en `calendario_editorial_3meses.json`. Es un plan de publicación MANUAL posterior a la revisión privada, no un programador público de vídeos.

Reglas: se elige la primera entrada disponible de la cola del formato, excluyendo historial y reservas activas. Solo tras subida privada confirmada se actualiza historial y se retira el ID de esa cola. Un error de render, audio, calidad o subida no consume el tema. Un Short no bloquea un documental del mismo concepto. Los catálogos originales permanecen.

El orden inicial se fundamenta en los datos de rendimiento de YouTube Studio del 23/11, privilegiando ciencia visual/sorprendente en DN y resolución de estafas, privacidad y protección de cuentas en AB. Se debe actualizar a medida que llegan nuevas métricas por vídeo. No se generan vídeos públicos ni se cambian automáticamente las cuotas de Actions.

Validar con `python -m unittest test_cola_editorial_3meses test_lotes_privados` o con `validar_colas_3meses.yml`. Solo si se aprueban QA, autoría y material con derechos se prepara publicación manual.
