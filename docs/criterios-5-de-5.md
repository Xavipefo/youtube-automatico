# Criterios de aceptación para los doce indicadores (BV-127)

No se confunde implementación con validación. Estas condiciones son propuestas
para revisión y se mantienen pendientes mientras falte evidencia de la revisión
exacta del código que vaya a producción.

| Indicador | Evidencia necesaria para 5/5 |
|---|---|
| Variedad de proveedores | Pruebas reales de al menos dos fuentes independientes aptas por canal, con licencias y recuperación ante indisponibilidad. En PF, materiales propios o permisos explícitos para cada juego. |
| Inteligencia de búsqueda | 30/30 temas nuevos por canal, sin sustitución silenciosa; también los fallos históricos. |
| Reconocimiento visual IA | Muestra independiente etiquetada por personas, al menos 30 imágenes por canal y representación de positivos y negativos; precisión y sensibilidad ≥ 95% como umbrales propuestos, no garantía estadística. |
| Correspondencia imagen-narración | Revisión de todas las escenas de los seis pilotos, no solo títulos/consultas. Ninguna imagen ajena al tema. |
| Banco visual | Recuperación de archivos y metadatos exactos; pruebas de caducidad, licencia y modificación; medir reutilización sin depender de un único caché. |
| Duplicados | Cero duplicados exactos en bancos; revisar similitudes perceptuales y repetición en el montaje. |
| Recursos propios | Revisar los esquemas y recreaciones en su formato final; etiquetas visibles, exactitud y ausencia de falsos gameplay. |
| Resistencia a fallos | Pruebas controladas de 429/503, falta de datos, corrupción y caída de cada proveedor; tasa sostenida de generación ≥ 98%. |
| Licencias | 100% de recursos con procedencia y permiso verificado; revisión de exclusiones y cambios de permiso. |
| Validación previa | 100% de fallos visuales comprobables detectados antes de TTS; no consumir la cola si falta cobertura. |
| Recuperación | Ningún segundo despacho o subida incierta; demostrar recuperación de lecturas, render interrumpido e historial. |
| Optimización | Comparar muestras equivalentes antes/después: segundos de búsqueda, inferencias, minutos de Actions, reuso de escenas. No atribuir ahorro a pruebas omitidas. |

Para todas las comprobaciones: mantener subida privada, historia GTA intacta,
minijuego desactivado y huecos Epic reservados. No ejecutar workflows ni
producción desde esta rama sin autorización. No se asigna un 5/5 por el hecho de
que exista un test o una función. Los tests de esta rama aún no se han ejecutado.
