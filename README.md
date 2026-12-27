# Noether

> Todo sistema riguroso se define por lo que conserva intacto bajo transformaciones.

Noether sirve para acordar qué puede cambiar en un proyecto, proteger lo que debe quedarse igual y comprobar el resultado con evidencia registrada. Cada tarea genera un contrato, guarda las pruebas ejecutadas y produce un informe que otro asistente puede revisar en una sesión limpia. Funciona con Codex, Claude Code, Antigravity CLI (agy), Pi y cualquier otro agente que lea archivos `SKILL.md` o ejecute comandos en terminal.

## Instalación

Necesitas Git, Python 3.10 o posterior y un repositorio Git con al menos un commit. Elige una sola vía de instalación para evitar copias duplicadas.

### Con gestor de skills (desde GitHub)

Si tienes Node.js, puedes instalar todas las skills de Noether y su motor integrado directamente desde GitHub:

```sh
npx skills add fbientrigo/noether -g --copy
```

Si prefieres instalar solo la skill principal sin los atajos adicionales, añade `--skill noether`. Puedes restringir la instalación a los asistentes que usas con `-a` (por ejemplo `-a codex claude-code antigravity pi`). Esta vía no añade el comando `noether` al PATH. Para desinstalar, ejecuta `npx skills remove noether -g` (y los atajos que hayas instalado).

### Con el instalador del repositorio (skill y comando CLI)

Clona el repositorio y ejecuta el instalador desde la raíz del proyecto:

```sh
git clone https://github.com/fbientrigo/noether.git
cd noether
```

| Sistema | Instalar | Desinstalar |
| --- | --- | --- |
| Windows | `python install.py` | `python install.py --uninstall` |
| Windows (PowerShell) | `.\install.ps1` | `.\install.ps1 -Uninstall` |
| macOS y Linux | `sh install.sh` | `sh install.sh --uninstall` |

Por defecto, el instalador copia `noether` y sus cinco atajos (`noether-interview`, `noether-audit`, `noether-brief`, `noether-night` y `noether-help`) en tres carpetas personales (`~/.agents/skills`, `~/.claude/skills` y `~/.gemini/config/skills`) y crea el comando `noether` en `~/.local/bin`.

Si usas otro agente (como Cursor, Windsurf, OpenCode o una carpeta propia), añade uno o más destinos con `--target` (si la ruta termina en `noether`, también instala los cinco atajos en la misma carpeta padre):

```sh
python install.py --target ~/.cursor/skills/noether
sh install.sh --target ~/.config/opencode/skills/noether
```

En PowerShell:

```powershell
.\install.ps1 -Target "$HOME\.cursor\skills\noether"
```

Para quitar también esos destinos al desinstalar, pasa los mismos `--target` (o `-Target`) junto con `--uninstall` (o `-Uninstall`).

El instalador trabaja dentro de tu perfil y no edita la configuración de los asistentes ni el PATH. Al actualizar guarda copias fechadas de la versión anterior, y si detecta una instalación ajena o modificada se detiene sin sobrescribir nada. Si `noether doctor` no aparece en tu terminal, ejecuta `& "$HOME\.local\bin\noether.cmd" doctor` en PowerShell o `~/.local/bin/noether doctor` en macOS y Linux.

### Copia manual para cualquier agente

Si prefieres no ejecutar scripts, copia la carpeta completa [skills/noether](skills/noether) (manteniendo juntos `SKILL.md` y `scripts/noether.py`) dentro del directorio de skills de tu agente, o apunta las instrucciones de tu agente al archivo `skills/noether/SKILL.md`.

### Solo el comando con pip

Si solo quieres la herramienta de terminal en un entorno virtual, instala el paquete directamente desde GitHub o desde tu copia local:

```sh
python -m pip install git+https://github.com/fbientrigo/noether.git
```

La distribución se llama `noether-skill`. El nombre `noether` en PyPI pertenece a otro proyecto.

## Primer uso

Abre una sesión nueva en tu proyecto y prueba con una tarea acotada:

> Usa Noether para corregir el cálculo del IVA. Conserva las reglas de redondeo y los tests actuales. Antes de editar, muéstrame el plan y cómo vas a comprobar el resultado.

| Asistente | Invocación explícita | Carpeta personal predeterminada |
| --- | --- | --- |
| Codex | `$noether` | `~/.agents/skills/noether` |
| Claude Code | `/noether` | `~/.claude/skills/noether` |
| Antigravity CLI | `/noether` | `~/.gemini/config/skills/noether` |
| Pi | `/skill:noether` | `~/.agents/skills/noether` |
| Otros agentes | Según la convención del agente o apuntando a `SKILL.md` | Ruta indicada con `--target` o copia manual |

## Slash commands disponibles

En Claude Code y Antigravity CLI se invocan con `/`, en Codex con `$` (por ejemplo `$noether-audit`) y en Pi con `/skill:` (por ejemplo `/skill:noether-audit`).

| Comando | Qué hace |
| --- | --- |
| `/noether` | Flujo completo guiado. También acepta subcomandos como argumento: `init`, `align`, `build`, `audit`, `brief`, `challenge`, `status`, `night`, `help` y `off`. |
| `/noether-interview` | Entrevista de solo lectura (resultado, evidencia, límites, comprobación y decisión) sin crear tarea ni tocar archivos. |
| `/noether-audit` | Prepara o ejecuta una auditoría independiente en sesión limpia y guarda `04_AUDIT_REPORT.md` (compacta en modo `local`). |
| `/noether-brief` | Genera el resumen independiente `delta` o `system` en `05_BRIEF.md` y ejecuta `noether validate`. |
| `/noether-night` | Configura y coordina una sesión nocturna con presupuesto explícito (`--timeout`, `--max-calls` y `--reserve`). |
| `/noether-help` | Muestra una tarjeta rápida de solo lectura con los comandos, perfiles y pasos del flujo. |

## Control desde la terminal

Ejecuta los pasos desde la raíz de tu proyecto. Ejemplo para un proyecto Python con tests en `tests/`:

```sh
noether init --task iva
# Completa .noether/iva/01_CONTRACT.md con objetivo, criterios y rutas protegidas.
noether align --task iva
# Solo después de revisar y aceptar el contrato
noether approve --task iva
noether build --task iva
```

El constructor recibe la tarea en `.noether/iva/worktree`, una copia aislada en la rama `feat/iva`. Sin agente seleccionado se genera un archivo de instrucciones para continuar a mano en esa carpeta. Al terminar la implementación, vuelve a la raíz original:

```sh
noether run --task iva -- python -m unittest discover -s tests
noether audit --task iva
# Entrega la solicitud a un auditor independiente y guarda 04_AUDIT_REPORT.md.
noether brief --task iva --style delta
# Guarda el resumen en 05_BRIEF.md dentro de la carpeta de la tarea.
noether validate --task iva
```

Con `--agent codex`, `claude`, `agy`, `pi` u `opencode` en `build`, `audit` o `brief` se lanza el CLI elegido. Eso puede consumir cuota y enviar archivos del proyecto al proveedor configurado. Revisa qué archivos compartes y evita incluir secretos en argumentos o registros. Los permisos varían según cada CLI, y un worktree de Git no impide que un proceso acceda al resto del equipo.

Si trabajas con un modelo local de ventana corta (8k o 16k), pasa `--compact` a `audit` o `brief` para generar paquetes reducidos con `git diff --stat`, resumen del manifiesto y rutas a los archivos en vez de volcar el diff completo. Con `execution=local` este formato compacto se activa solo.

Consulta la [guía de trabajo](docs/workflow.md) para el modo científico y la revisión. El resultado siempre requiere revisión humana: Noether no integra ramas ni publica cambios por su cuenta.

## Modos y ejecuciones nocturnas

`$noether` (o `/noether` en Claude Code y agy) abre una entrada guiada. Los perfiles son `lite`, `standard` (predeterminado, con alias `medium`) y `full`. El modo `local` pide trabajo secuencial cuando el asistente lo soporta.

El siguiente ejemplo activa el trabajo local. Para volver a permitir delegación, ejecuta `noether config --scope project --execution parallel`.

```sh
noether config --scope personal --profile standard
noether config --scope project --execution local --profile full
noether config --scope project --role builder --model gpt-6.3-astra --effort medium
noether config --show
```

Una ejecución nocturna requiere autorización previa. Este ejemplo permite doce comandos durante seis horas y reserva tres para el cierre con `--closing`:

```sh
noether night --profile standard --timeout 21600 --max-calls 12 --reserve 3 --start
noether night --timeout 3600 -- python -m unittest discover -s tests -q
```

Usa `$noether night standard` en Codex o `/noether night standard` en Claude Code para que el asistente coordine la sesión. El límite aplica solo a las órdenes directas que pasan por `night`. No mide tokens del proveedor ni uso de GPU; para esas cotas necesitas controles del proveedor o de la máquina. Ningún perfil rebaja el estándar de evidencia.

Los límites se guardan por proyecto. El chat y los procesos descendientes requieren controles externos. Usa `NOETHER_PROFILE` y `NOETHER_EXECUTION` para sobrescribir la sesión actual. El modelo del orquestador se elige en el asistente, y los roles `builder`, `reviewer` y `brief` se aplican al usar `--agent codex`. Consulta el estado con `noether status --task iva` y registra alternativas sin abrir ramas con `noether challenge --task iva --idea "Redondear al final" --cost "2 pruebas" --falsify "El error aumenta"`.

## Benchmarks y límites

Las evaluaciones incluidas en este repositorio son acotadas. Sirven para mostrar qué se midió hasta ahora y dónde están los huecos, sin pretender validez general ni equivalencia con un leaderboard oficial.

En [docs/benchmark.md](docs/benchmark.md) se documentan siete entrevistas de ingeniería bajo presupuesto nocturno en Codex CLI (`gpt-6.3-astra medium`), tomadas de SWE-bench Verified y Terminal-Bench 2 junto con dos casos del piloto. En los cinco casos nuevos, Noether ganó cuatro comparaciones y empató una (23 de 25 puntos frente a 11 de 25 sin skill), con un aumento de consumo de 91.430 a 99.611 tokens (+8,9 %). Esta prueba mide únicamente la primera respuesta de entrevista y no evalúa repositorios reales ni tareas resueltas.

En [benchmarks/README.md](benchmarks/README.md) está el protocolo reproducible para Terminal-Bench 2 (revisión `2fd12b88aafdd04a52c298e3940bcb189f9766d6`) con [benchmarks/generate.py](benchmarks/generate.py) y [benchmarks/verify.sh](benchmarks/verify.sh) sobre cuatro tareas pareadas (`cancel-async-tasks`, `regex-log`, `distribution-search` y `constraints-scheduling`). La corrida registrada generó 8 candidatos (74.453 tokens en control y 79.501 con Noether) y se interrumpió al alcanzar el límite de 5 horas. Solo `cancel-async-tasks` (control) quedó verificado en Docker con `reward=1`; los otros 7 candidatos siguen sin calificar, por lo que no se publica ningún porcentaje agregado.

También puedes revisar los [resultados del piloto y sus límites](docs/alineamiento.md) y la [rúbrica de evaluación](docs/evaluacion.md) para pruebas a ciegas con tareas nuevas.

### Consumo de contexto en modelos locales

Medido con los tokenizers de Hugging Face (`Qwen2.5-Coder-7B`, `Llama-3.1-8B`, `Mistral-7B-v0.3` y `Gemma-3-4B`), `skills/noether/SKILL.md` ocupa entre 851 y 999 tokens (45,3 % a 47,3 % menos que la versión monolítica de 1.611 a 1.825 tokens) al cargar los detalles de modo científico, `night` y flags avanzados bajo demanda desde `skills/noether/references/`. Los paquetes compactos (`--compact` o modo `local`) reducen un handoff real de `audit` de entre 8.284 y 10.526 tokens a entre 1.161 y 1.496 tokens, y uno de `brief` de entre 9.942 y 12.702 tokens a entre 1.201 y 1.552 tokens. En una prueba A/B a ciegas con `Gemini Neon (Medium)` sobre tres entrevistas (`alarm`, `growth` y reservas duplicadas), la versión compacta obtuvo 14/15 puntos frente a 15/15 de la original.

Si usas Noether en tu día a día, te invito a correr benchmarks más rigurosos (con otros modelos, más tareas o verificaciones de extremo a extremo) y compartir resultados, contraejemplos o bugs en un issue o pull request para detectar fallos y mejorarlo.

## Medir tokens en Codex

Desde la raíz de este repositorio, guarda la salida estándar de cada sesión. En PowerShell 7 puedes ejecutar esto con un presupuesto nocturno activo:

```powershell
noether night --timeout 180 -- codex.cmd exec --ephemeral --sandbox read-only --json "Solo entrevista. ¿Qué comprobarías antes de cambiar el redondeo?" > sesion.jsonl
python scripts/measure_codex.py sesion.jsonl
```

El lector acepta varios archivos JSONL UTF-8 separados por espacios y suma la entrada y la salida de cada turno completado (la caché ya viene incluida en la entrada). La medida es posterior a la ejecución y cubre solo las sesiones registradas. Cuida los archivos generados porque pueden contener código o datos del proyecto.

## Desarrollo

Ejecuta las pruebas unitarias desde la raíz:

```sh
python -m unittest discover -s tests -v
```

GitHub Actions ejecuta esta suite en Windows, macOS y Linux con Python 3.10 y 3.12. Para distribuir solo la skill, conserva la carpeta completa [skills/noether](skills/noether) incluido su motor. La cola distribuida, los experimentos automáticos al agotar el tiempo y la comparación ciega A/B automatizada quedan fuera de esta versión.

[Licencia MIT](LICENSE)
