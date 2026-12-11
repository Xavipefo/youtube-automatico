# BV-125 — Recuperación sin duplicar subidas

Los GET de estado de GitHub pueden reintentarse ante 5xx o JSON incompleto, hasta tres intentos. El POST que inicia una producción no es idempotente: una respuesta 500 puede esconder una solicitud aceptada. Se busca su identificador durante una ventana acotada. Si no aparece, se detiene el lote y se conserva la incertidumbre; no se repite automáticamente el POST ni la subida. Revisar historial de YouTube antes de crear otra solicitud. Las lecturas 403/429 no se reintentan por este mecanismo.

Pruebas preparadas, no ejecutadas: python -m unittest -v test_bv125_despacho test_dn111_despacho test_lotes_privados. Ningún workflow se modifica ni se inicia al preparar la rama.
