# Noether

> Todo sistema riguroso se define por lo que conserva intacto bajo transformaciones.

Noether ayuda a **acordar qué puede cambiar, proteger lo que debe conservarse y comprobar el resultado**. Funciona con Codex, Claude Code, Antigravity CLI (agy) y Pi. Cada tarea deja un contrato, las pruebas ejecutadas y un informe que otro asistente puede revisar en una sesión nueva.

## Empieza aquí

Necesitas Git, Python 3.10 o posterior y un proyecto Git con al menos un commit. Basta con tener uno de los asistentes. Descarga el código, descomprime el ZIP y abre una terminal en la carpeta que contiene `install.py`.

| Sistema | Instalar la skill y el comando | Desinstalar |
| --- | --- | --- |
| Windows | `python install.py` | `python install.py --uninstall` |
| macOS y Linux | `sh install.sh` | `sh install.sh --uninstall` |

También puedes usar `.\install.ps1` y `.\install.ps1 -Uninstall` en PowerShell. El instalador trabaja en tu perfil. No edita la configuración de los asistentes ni el PATH. Si `noether doctor` no se encuentra, usa `& "$HOME\.local\bin\noether.cmd" doctor` en PowerShell o `~/.local/bin/noether doctor` en macOS y Linux.

Abre una **sesión nueva** en tu proyecto y prueba con una tarea pequeña.

> Usa Noether para corregir el cálculo del IVA. Conserva las reglas de redondeo y los tests actuales. Antes de editar, muéstrame el plan y cómo vas a comprobar el resultado.

| Asistente | Invocación explícita | Carpeta personal |
| --- | --- | --- |
| Codex | `$noether` | `~/.agents/skills/noether` |
| Claude Code | `/noether` | `~/.claude/skills/noether` |
| Antigravity CLI | `/noether` | `~/.gemini/config/skills/noether` |
| Pi | `/skill:noether` | `~/.agents/skills/noether` |

La instalación completa copia la skill en las tres carpetas. Al actualizar, conserva copias fechadas de las versiones anteriores. Si encuentra una instalación ajena o modificada, se detiene. Para evitar duplicados, elige una sola vía de instalación.

## Si ya usas un gestor de skills

Con Node.js puedes instalar solo la skill y su motor integrado desde la carpeta descomprimida.

```sh
npx skills add . -g --skill noether -a codex claude-code antigravity pi --copy
```

Para instalarla desde GitHub sustituye el punto por `PROPIETARIO/noether` una vez publicado el repositorio. Puedes limitar la lista a los asistentes que utilizas. Esta vía no añade un comando al PATH. Para desinstalar usa el mismo gestor, con `npx skills remove noether -g`.

## Control desde la terminal

Si prefieres solo el comando, ejecuta `python -m pip install .` en un entorno virtual desde el código fuente. La distribución se llama `noether-skill`. El nombre `noether` en PyPI pertenece a otro proyecto.

Ejecuta los pasos desde la raíz de tu proyecto. Ejemplo para un proyecto Python con tests en `tests/`.

```sh
noether init --task iva
# Completa .noether/iva/01_CONTRACT.md con objetivo, criterios y rutas protegidas.
noether align --task iva
# Solo después de revisar y aceptar el contrato
noether approve --task iva
noether build --task iva
```

El constructor recibe la tarea en `.noether/iva/worktree`, una copia de trabajo aislada en la rama `feat/iva`. Sin agente seleccionado se genera un archivo de instrucciones para continuar manualmente en esa carpeta. Cuando termine la implementación, vuelve a la raíz original.

```sh
noether run --task iva -- python -m unittest discover -s tests
noether audit --task iva
# Entrega la solicitud a un auditor independiente y guarda 04_AUDIT_REPORT.md.
noether brief --task iva --style delta
# Guarda el resumen en 05_BRIEF.md dentro de la carpeta de la tarea.
noether validate --task iva
```

Con `--agent codex`, `claude`, `agy`, `pi` u `opencode` en `build`, `audit` o `brief` se solicita la ejecución del CLI elegido. Puede usar cuota y enviar contenido del proyecto al proveedor configurado. Revisa los archivos antes de compartirlos. Evita incluir secretos en argumentos y registros. Los permisos de cada CLI varían. El aislamiento de Git no impide que un proceso acceda al resto del equipo.

Consulta la [guía de trabajo](docs/workflow.md) para el modo científico y la revisión. El resultado requiere revisión humana. Noether no integra ramas ni publica cambios por su cuenta.

## Modos y ejecuciones nocturnas

`$noether` (o `/noether` en Claude Code y agy) ofrece una entrada guiada. Los modos son `lite`, `standard` (predeterminado) y `full`. El alias `medium` equivale a `standard`. `local` solicita trabajo secuencial cuando el asistente lo permite.

Elige una intensidad y una forma de ejecución. El siguiente ejemplo activa el trabajo local. Para volver a permitir delegación, usa `noether config --scope project --execution parallel`.

```sh
noether config --scope personal --profile standard
noether config --scope project --execution local --profile full
noether config --scope project --role builder --model gpt-6.3-astra --effort medium
noether config --show
```

Una ejecución nocturna necesita autorización. Este ejemplo permite doce órdenes durante seis horas.

```sh
noether night --profile standard --timeout 21600 --max-calls 12 --reserve 3 --start
noether night --timeout 3600 -- python -m unittest discover -s tests -q
```

Usa `$noether night standard` en Codex o `/noether night standard` en Claude Code. El asistente coordina la sesión. El ejemplo reserva tres comandos para el cierre con `--closing`. El límite solo se aplica a las órdenes que pasan por `night`. No observa tokens del proveedor ni uso de GPU. Para esas cotas se necesitan controles del proveedor o de la máquina. Los perfiles no rebajan el estándar de evidencia.

Los límites se guardan por proyecto y cubren solo procesos directos. El chat y los procesos descendientes requieren controles externos. Usa `NOETHER_PROFILE` y `NOETHER_EXECUTION` para la sesión. El modelo del orquestador se elige en el asistente. Los roles builder, reviewer y brief se aplican al usar `--agent codex`. Consulta `noether status --task iva` y registra alternativas sin abrir ramas con `noether challenge --task iva --idea "Redondear al final" --cost "2 pruebas" --falsify "El error aumenta"`.

## Medir tokens en Codex

Desde la raíz de este repositorio, guarda solo la salida estándar de cada sesión. En PowerShell 7 puedes usar estas órdenes con un presupuesto nocturno ya iniciado.

```powershell
noether night --timeout 180 -- codex.cmd exec --ephemeral --sandbox read-only --json "Solo entrevista. ¿Qué comprobarías antes de cambiar el redondeo?" > sesion.jsonl
python scripts/measure_codex.py sesion.jsonl
```

El lector acepta varios archivos JSONL UTF-8 separados por espacios. Suma la entrada y la salida de cada turno completado. La caché ya está incluida en la entrada. La medida es posterior a la ejecución y cubre solo las sesiones registradas. Protege los registros porque pueden contener datos del proyecto. Consulta la [comparación de siete entrevistas](docs/benchmark.md).

## Desarrollo y publicación

Ejecuta `python -m unittest discover -s tests -v` desde este directorio. GitHub Actions tiene configurada una matriz para Windows, macOS y Linux. Para distribuir la skill, conserva la carpeta completa [skills/noether](skills/noether), incluido el motor. Para distribuir los instaladores, publica el repositorio completo. La cola distribuida, los experimentos automáticos al agotar el tiempo y la comparación ciega A/B quedan fuera de esta primera entrega.

Para probar cómo cambia la conversación, sigue la [guía de evaluación de la skill](docs/evaluacion.md). Incluye una comparación a ciegas con una tarea nueva.

Consulta los [resultados del piloto y sus límites](docs/alineamiento.md) y la [presentación editable](Noether.pptx).

[Licencia MIT](LICENSE)
