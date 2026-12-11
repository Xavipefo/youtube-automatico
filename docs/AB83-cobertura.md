# AB-83 — Corrección de cobertura visual

Cambios preparados para revisión, sin ejecutar Actions. Los siete temas de la validación BV-114 que carecían de categoría tienen reglas explícitas. Se conservan las familias visuales y la validación de licencias existentes. Para amenazas relativas a imágenes íntimas, solo se usan dispositivos y mensajería neutra; el texto preventivo es ficticio, sin datos ni imágenes de víctimas.

Prueba posterior (no ejecutada al preparar la rama): `python -m unittest -v test_ab83_categorias test_ab81_categoria test_ab82_recreaciones test_ab80_preflight`.

Después, comprobar los siete temas con el preflight visual AB-80 y realizar una prueba de montaje privada. No consumir la cola ni reducir las cuatro imágenes exigidas si un tema no supera la cobertura.
