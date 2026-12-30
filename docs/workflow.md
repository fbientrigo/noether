# De la propuesta a la revisión

Noether separa seis responsabilidades. El asistente prepara el contrato, el motor coordina la tarea, el constructor trabaja en una copia aislada, Python registra los comandos, un auditor independiente evalúa la evidencia y otra sesión la resume. Los archivos permiten cambiar de asistente sin trasladar todo el chat.

## 1. Acuerda el alcance

Ejecuta `noether init --task iva` en la raíz del proyecto. Usa un identificador corto con letras ASCII, números, guiones o guiones bajos. Para un experimento usa `noether init --task ensayo --mode scientific`. La carpeta `.noether/` se excluye localmente mediante Git. No la publiques. Puede contener datos sensibles y registros completos.

Completa `01_CONTRACT.md` en la carpeta de la tarea. Conserva las líneas `Mode` y `Base SHA`, los encabezados del modelo y cualquier ruta detectada en `## Project context` (si tu repositorio incluye archivos o skills como `/design-principles`, `/project-goals`, `.noether/PRINCIPLES.md`, `.noether/GOALS.md`, `DESIGN_PRINCIPLES.md` o `PROJECT_GOALS.md`, `noether init` los enlaza automáticamente y `noether status` los lista). Ejemplo de las restricciones de un cambio.

```md
## Protected paths
- tests/test_redondeo.py

## Invariants
- INV-01 El total se redondea a dos decimales al final del cálculo.
```

Usa rutas relativas exactas, sin comodines. Sustituye los ejemplos de objetivo y aceptación por requisitos comprobables. En modo científico declara al menos una ruta protegida que exista en el commit inicial y un invariante con identificador único y descripción. El modo queda fijado al crear la tarea. Revisa la propuesta con `noether align --task iva`. Tras la aprobación humana, `noether approve --task iva` registra la huella del contrato y el commit base en `approval.json`. El programa confía en quien ejecuta el comando.

## 2. Implementa y comprueba

`noether build --task iva` crea la rama `feat/iva` desde el commit aprobado. El trabajo sucede en `.noether/iva/worktree`. Los cambios locales sin commit del proyecto original quedan fuera. Entrega la solicitud generada al constructor en esa carpeta o elige un asistente con `--agent`.

Desde la raíz original ejecuta, por ejemplo, `noether run --task iva -- python -m unittest discover -s tests`. El motor cambia al directorio de trabajo. Cada comando y cada agente externo dispone de 300 segundos por defecto. Para cambiar el límite, añade por ejemplo `--timeout 900` antes de `--` o junto a `--agent`. Un proceso que agota el tiempo devuelve 124 y conserva sus registros. Para un experimento que consume y produce archivos concretos, puedes ejecutar lo siguiente desde la raíz original de su proyecto.

```sh
noether run --task ensayo --input datos.csv --output resultados.csv -- python analizar.py
```

`02_RUN_MANIFEST.json` registra comandos, estado Git, huellas SHA-256, duración y resultados. Cada paso conserva su salida y sus errores por separado. Las huellas cubren archivos versionados y archivos nuevos que Git no ignora. Declara las entradas y salidas ignoradas que deban comprobarse. Noether guarda una huella compacta por estado y las rutas modificadas. Si el trabajo cambia entre comprobaciones, inicia una tarea nueva para repetirlas sobre la misma versión. Ejecuta un solo comando a la vez por tarea. En modo científico la copia de trabajo debe estar limpia al validar. Acuerda con el responsable cómo registrar los cambios antes de probar y dónde guardar los resultados generados. Noether no hace commits por ti.

## 3. Audita y resume

Antes de auditar, comprueba que las pruebas hayan dejado intacta la implementación. Declara con `--output` cada archivo generado que Git no ignora. Si un paso modifica un archivo versionado, Noether rechaza el paso aunque se declare esa ruta como salida.

Ejecuta `noether audit --task iva`. Si no elegiste agente, entrega la solicitud a un revisor independiente. Debe inspeccionar también los archivos nuevos que Git aún no incluye en el diff. Guarda la respuesta en `.noether/iva/04_AUDIT_REPORT.md`. El siguiente formato ilustra el caso de **un único paso satisfactorio**, y solo se usa si la evidencia lo respalda.

```text
INV-01: VERIFIED
STEP-01 ejecutó tests/test_redondeo.py y comprobó el caso límite.
PASS
```

Cada invariante requiere una sola línea de veredicto. Cita todos los pasos realmente ejecutados. Ante una violación o evidencia insuficiente registra el impedimento y termina con `FAIL_CLOSED`. Cada tarea admite una auditoría automática y dos reintentos. Los intentos fallidos también cuentan. Preparar una solicitud manual no consume intentos. Al iniciar una revisión nueva se archivan los informes que quedan desactualizados.

Ejecuta `noether brief --task iva --style delta` para explicar el cambio, o `--style system` para recorrer el sistema completo. Guarda el informe en `05_BRIEF.md` junto a la auditoría. Incluye el flujo, los costes de complejidad, los riesgos y una tabla con cada identificador de paso, comando, entradas, salidas y código de retorno.

## 4. Decide con la evidencia a la vista

Ejecuta `noether validate --task iva`. Si devuelve un error, revisa el diagnóstico. Un paso fallido permanece en el historial. Para repetir desde cero, conserva la evidencia y usa un identificador nuevo. Nunca edites el manifiesto para aprobar. Si devuelve éxito, revisa el cambio en el worktree antes de integrarlo.

Los archivos son locales y editables. Estas comprobaciones detectan inconsistencias del flujo normal. No autentican al revisor, no aíslan procesos hostiles y no demuestran la validez de una hipótesis científica.
