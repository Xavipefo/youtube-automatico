# BV-123 — Calibración supervisada del reconocimiento visual

La prueba anterior de 11 imágenes fue exploratoria. Este evaluador separa la calibración del umbral de su evaluación independiente, exige etiquetas humanas y ejemplos pertinentes/no pertinentes, rechaza imágenes repetidas por píxeles y genera precisión, sensibilidad, especificidad y resultados por canal. No cambia los filtros de producción ni certifica licencias o hechos.

Preparar un manifiesto local JSON con `casos` (lista de objetos): grupo (calibracion/evaluacion), canal (dato_nebular/alerta_binaria/pixel_feroz), tema, fuente, revisor, archivo (ruta relativa al manifiesto), pertinente (booleano), positivas y negativas (etiquetas visuales en inglés). Incluir al menos 30 imágenes de evaluación diferentes por canal, con positivos y negativos de dificultad variada, y una muestra independiente para calibrar. Evitar fotos duplicadas o variantes casi idénticas en ambos conjuntos. No guardar fotos de víctimas, imágenes privadas ni datos personales en Git.

Cuando se autorice la prueba, ejecutar localmente `python -m unittest -v test_bv123_evaluacion` y después `python evaluar_vision_bv123.py --manifiesto muestra.json --salida informe.json` con las dependencias de BV-117. La revisión editorial del conjunto sigue siendo obligatoria. No se ha ejecutado ningún workflow ni se ha descargado ningún modelo al preparar la rama.
