# Registro versionado de cuarentena

Cada archivo `<sha256>.json` representa un bloqueo por contenido. No contiene imágenes ni vídeos. Los bloqueos son acumulativos; no borrar ni sustituir registros sin revisión autorizada. Este directorio es la base versionada, no acredita que los hallazgos de runners se hayan sincronizado. Antes de producción se requiere persistencia de hallazgos, control de concurrencia y lectura de la última revisión.
