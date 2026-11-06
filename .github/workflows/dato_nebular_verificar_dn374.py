name: Dato Nebular - Verificar DN37.4 sin publicar

on:
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: dato-nebular-verificar-dn374
  cancel-in-progress: false

jobs:
  verificar-auditoria:
    runs-on: ubuntu-24.04
    timeout-minutes: 10

    steps:
      - name: Descargar repositorio sin credenciales persistentes
        uses: actions/checkout@v4
        with:
          persist-credentials: false

      - name: Configurar Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Instalar lector de YAML
        run: python -m pip install --disable-pip-version-check 'PyYAML>=6,<7'

      - name: DN-37.4 - Verificar auditor y workflow sin publicar
        shell: bash
        run: |
          set -euo pipefail

          python - <<'PY'
          import ast
          import hashlib
          import json
          import shutil
          import subprocess
          import sys
          import tempfile
          import traceback
          from datetime import datetime, timezone
          from pathlib import Path

          import yaml

          raiz = Path.cwd()
          informe_ruta = raiz / 'informes_dn374' / 'diagnostico_dn374.json'
          informe_ruta.parent.mkdir(parents=True, exist_ok=True)

          informe = {
              'fase': 'DN-37.4',
              'canal': 'dato_nebular',
              'fecha_utc': datetime.now(timezone.utc).isoformat(),
              'estado': 'fallido',
              'comprobaciones': [],
              'qwen3_ejecutado': False,
              'videos_generados': 0,
              'publicaciones_realizadas': 0,
              'credenciales_youtube_utilizadas': False,
          }

          def comprobar(nombre, condicion):
              if not condicion:
                  raise AssertionError(nombre)
              informe['comprobaciones'].append(nombre)
              print('OK:', nombre, flush=True)

          def huella(archivo):
              return hashlib.sha256(archivo.read_bytes()).hexdigest()

          def ejecutar(ruta_script, canal='dato_nebular', autoprueba=False):
              comando = [sys.executable, str(ruta_script), '--canal', canal]
              if autoprueba:
                  comando.append('--autoprueba')
              return subprocess.run(
                  comando,
                  cwd=ruta_script.parent,
                  capture_output=True,
                  text=True,
                  timeout=15,
                  check=False,
              )

          def preparar_caso(base, nombre, fuente, tema=None, guion=None):
              carpeta = base / nombre
              carpeta.mkdir(parents=True)
              script = carpeta / 'auditar_guion_nebular_dn374.py'
              shutil.copy2(fuente, script)
              if tema is not None or guion is not None:
                  guiones = carpeta / 'guiones'
                  guiones.mkdir()
                  if tema is not None:
                      (guiones / 'tema_actual.txt').write_text(tema, encoding='utf-8')
                  if guion is not None:
                      (guiones / 'guion.txt').write_text(guion, encoding='utf-8')
              return carpeta, script

          try:
              auditor = raiz / 'auditar_guion_nebular_dn374.py'
              workflow = raiz / '.github/workflows/dato_nebular_publicar.yml'

              comprobar('Existe auditor DN-37.4', auditor.is_file())
              comprobar('Existe workflow principal', workflow.is_file())

              ast.parse(auditor.read_text(encoding='utf-8'), filename=str(auditor))
              comprobar('Auditor sin errores de sintaxis Python', True)

              datos = yaml.load(workflow.read_text(encoding='utf-8'), Loader=yaml.BaseLoader)
              comprobar('Workflow principal con YAML valido', isinstance(datos, dict))
              comprobar('Workflow mantiene ejecucion manual', 'workflow_dispatch' in datos.get('on', {}))

              pasos = datos['jobs']['generar-video']['steps']
              nombres = [p.get('name', '') for p in pasos]
              secuencia = [
                  'Generar guion con IA',
                  'DN-37.4 - Auditar guion sin bloquear publicacion',
                  'Generar titulo y miniatura',
                  'DN-37.3 - Optimizar titulo con respaldo seguro',
                  'Generar descripcion y hashtags',
                  'Publicar en YouTube e Instagram',
              ]
              comprobar('Estan presentes las etapas necesarias', all(n in nombres for n in secuencia))
              posiciones = [nombres.index(n) for n in secuencia]
              comprobar('Auditor situado entre guion y titulo', posiciones == sorted(posiciones))

              paso_auditor = pasos[nombres.index(secuencia[1])]
              comando = paso_auditor.get('run', '')
              comprobar(
                  'Auditoria invocada exclusivamente para Dato Nebular',
                  'python auditar_guion_nebular_dn374.py' in comando
                  and '--canal dato_nebular' in comando,
              )
              comprobar(
                  'El fallo editorial no interrumpe la generacion',
                  'if python auditar_guion_nebular_dn374.py' in comando
                  and 'else' in comando
                  and 'fi' in comando,
              )

              guardar = pasos[nombres.index('Guardar guion')]
              comprobar(
                  'El informe de auditoria se incluye en los artefactos',
                  'guiones/auditoria_guion_dn374.json' in guardar['with']['path'],
              )

              horarios = {
                  (x.get('cron'), x.get('timezone'))
                  for x in datos['on'].get('schedule', [])
              }
              previstos = {
                  ('23 6 * * 1,3,5,6', 'Europe/Madrid'),
                  ('23 11 * * 3,5', 'Europe/Madrid'),
              }
              comprobar('Calendario DN-36 de seis Shorts conservado', horarios == previstos)
              comprobar(
                  'Publicador habitual de Dato Nebular conservado',
                  'python publicar_redes.py' in pasos[nombres.index('Publicar en YouTube e Instagram')].get('run', '')
                  and '--canal dato_nebular' in pasos[nombres.index('Publicar en YouTube e Instagram')].get('run', ''),
              )

              with tempfile.TemporaryDirectory(prefix='dn374_prueba_') as tmp:
                  base = Path(tmp)
                  aislado, script = preparar_caso(base, 'autoprueba', auditor)
                  prueba = ejecutar(script, autoprueba=True)
                  comprobar('Autoprueba del auditor terminada correctamente', prueba.returncode == 0)
                  comprobar('Autoprueba sin crear guiones', not (aislado / 'guiones').exists())

                  tema = 'Por qué flotan los barcos'
                  bueno = (
                      '¿Por qué flotan los barcos? El agua ejerce un empuje hacia arriba '
                      'sobre la parte sumergida del casco. Si ese empuje equilibra el '
                      'peso total del barco, la embarcación puede mantenerse a flote '
                      'incluso cuando está construida con acero. La forma hueca del casco '
                      'permite desplazar una gran cantidad de agua sin que la densidad '
                      'media del conjunto sea demasiado alta. Por eso, no basta con saber '
                      'de qué material está hecho: también importa su forma.'
                  )
                  malo = (
                      'Hoy vamos a hablar de los barcos. Pero espera, lo importante viene '
                      'después. Todo esto es muy interesante. Y eso es todo.'
                  )

                  resultados = {}
                  for nombre, guion in [('bueno', bueno), ('malo', malo)]:
                      carpeta, script_caso = preparar_caso(base, nombre, auditor, tema, guion)
                      ruta_tema = carpeta / 'guiones/tema_actual.txt'
                      ruta_guion = carpeta / 'guiones/guion.txt'
                      huellas = (huella(ruta_tema), huella(ruta_guion))
                      ejecucion = ejecutar(script_caso)
                      comprobar(f'El auditor termina sin error: {nombre}', ejecucion.returncode == 0)
                      salida = carpeta / 'guiones/auditoria_guion_dn374.json'
                      comprobar(f'Genera informe JSON: {nombre}', salida.is_file())
                      resultado = json.loads(salida.read_text(encoding='utf-8'))
                      resultados[nombre] = resultado
                      comprobar(f'Informe identifica Dato Nebular: {nombre}', resultado.get('canal') == 'dato_nebular')
                      comprobar(f'Informe conserva el tema: {nombre}', resultado.get('tema') == tema)
                      comprobar(f'Puntuacion en rango 0-100: {nombre}', 0 <= resultado.get('valoracion_heuristica', -1) <= 100)
                      comprobar(f'Sin alterar el guion: {nombre}', huellas == (huella(ruta_tema), huella(ruta_guion)))
                      comprobar(f'Sin bloquear publicacion: {nombre}', resultado.get('publicacion_bloqueada') is False)
                      comprobar(f'Sin llamadas IA adicionales: {nombre}', resultado.get('llamadas_ia_adicionales') == 0)

                  comprobar(
                      'Un guion mejor valorado obtiene mayor puntuacion',
                      resultados['bueno']['valoracion_heuristica'] > resultados['malo']['valoracion_heuristica'],
                  )
                  codigos = {a.get('codigo') for a in resultados['malo']['avisos']}
                  comprobar('Detecta comienzo generico', 'gancho_generico' in codigos)
                  comprobar('Detecta suspense artificial', 'respuesta_retrasada' in codigos)
                  comprobar('Detecta cierre generico', 'cierre_generico' in codigos)
                  comprobar('Los avisos son orientativos', resultados['malo']['publicacion_bloqueada'] is False)

                  incompleto, script_incompleto = preparar_caso(
                      base, 'sin_guion', auditor, tema=tema, guion=None
                  )
                  prueba_fallo = ejecutar(script_incompleto)
                  comprobar('Falla si falta el guion', prueba_fallo.returncode != 0)
                  comprobar(
                      'No fabrica informe si falta el guion',
                      not (incompleto / 'guiones/auditoria_guion_dn374.json').exists(),
                  )

                  otro_canal = ejecutar(script, canal='alerta_binaria', autoprueba=True)
                  comprobar('Rechaza ejecutar auditoria para Alerta Binaria', otro_canal.returncode != 0)

              informe['ejemplo_guion_correcto'] = {
                  'nota': resultados['bueno']['valoracion_heuristica'],
                  'avisos': len(resultados['bueno']['avisos']),
              }
              informe['ejemplo_guion_deficiente'] = {
                  'nota': resultados['malo']['valoracion_heuristica'],
                  'avisos': [a['codigo'] for a in resultados['malo']['avisos']],
              }
              informe['estado'] = 'verificacion_segura_superada'

          except Exception as error:
              informe['error'] = str(error)
              traceback.print_exc()
              raise

          finally:
              informe_ruta.write_text(
                  json.dumps(informe, ensure_ascii=False, indent=2) + '\n',
                  encoding='utf-8',
              )
              print('Estado:', informe['estado'], 'Pruebas:', len(informe['comprobaciones']))
          PY

      - name: Mostrar resumen DN-37.4
        if: always()
        shell: bash
        run: |
          echo '## Dato Nebular — Verificacion DN-37.4' >> "$GITHUB_STEP_SUMMARY"
          echo 'Sin Qwen3, sin videos y sin publicaciones.' >> "$GITHUB_STEP_SUMMARY"
          if [ -f informes_dn374/diagnostico_dn374.json ]; then
            echo '```json' >> "$GITHUB_STEP_SUMMARY"
            cat informes_dn374/diagnostico_dn374.json >> "$GITHUB_STEP_SUMMARY"
            echo '```' >> "$GITHUB_STEP_SUMMARY"
          fi

      - name: Guardar diagnostico DN-37.4
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: dato-nebular-verificacion-dn374
          path: informes_dn374/diagnostico_dn374.json
          if-no-files-found: warn
          retention-days: 7
