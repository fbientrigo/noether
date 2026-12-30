<div align="center">

<h1>Noether</h1>

<p><em>Todo sistema riguroso se define por lo que conserva intacto bajo transformaciones.</em></p>

<p>
  <a href="https://github.com/fbientrigo/noether/stargazers"><img src="https://img.shields.io/github/stars/fbientrigo/noether?style=flat-square&color=0B1120&label=stars" alt="GitHub stars"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-0B1120?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/works%20with-Claude%20%C2%B7%20Codex%20%C2%B7%20agy%20%C2%B7%20Pi%20%C2%B7%20Cursor-06B6D4?style=flat-square" alt="Works with Claude, Codex, agy, Pi, Cursor">
  <img src="https://img.shields.io/badge/tests-56%20passing-10B981?style=flat-square" alt="56 tests passing">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0B1120?style=flat-square" alt="MIT license"></a>
</p>

<p>
  <strong>Acuerda qué cambia. Protege lo que no puede romperse. Demuéstralo con evidencia registrada.</strong><br>
  <strong>94,3 %</strong> frente a <strong>41,7 % sin skill (+52,6 pp)</strong> &middot; <strong>82,8 %</strong> patrón 3 skills (Lauren Tan)<br>
  <strong>24/24</strong> en ejemplo antes/después, invariantes, falsador previo y veredicto de triage<br>
  <sub>Evaluación ciega cruzada en <code>agy</code> (Gemini Neon Medium) y <code>claude</code> (Sonnet 5.5) sobre 6 casos (4 dev + 2 <em>holdout</em> inéditos). <a href="#números">Ver metodología y límites</a>.</sub>
</p>

<p>
  <code>npx skills add fbientrigo/noether -g --copy</code> &nbsp;&middot;&nbsp; <strong><a href="#instalación">Instalación</a></strong>
</p>

<p>
  <a href="#antes--después">Antes / después</a> &middot;
  <a href="#números">Números</a> &middot;
  <a href="#cómo-funciona">Cómo funciona</a> &middot;
  <a href="#compatibilidad-con-design-principles-y-project-goals">Compatibilidad</a> &middot;
  <a href="#instalación">Instalación</a> &middot;
  <a href="#comandos">Comandos</a> &middot;
  <a href="#control-desde-la-terminal">CLI</a> &middot;
  <a href="#cuándo-usarlo-y-cuándo-saltarlo">Cuándo saltarlo</a>
</p>

</div>

---

La mayoría de los agentes editan antes de entender el problema, rompen lo que ya funcionaba y te dicen *"los tests pasaron"* sin mostrar evidencia reproducible.

**Noether** combina una skill liviana (`SKILL.md`) con un motor determinista en Python ([noether.py](skills/noether/scripts/noether.py)): antes de tocar código acuerda alcance, invariantes y un falsador barato; al implementar aísla el trabajo en un *worktree* Git, guarda huellas SHA-256 de cada verificación en `02_RUN_MANIFEST.json`, exige una auditoría en sesión limpia y nunca integra ramas por su cuenta.

## Antes / después

Caso real del benchmark (`triage_redis_cache`, mismo modelo `claude-sonnet-5-5` en `--safe-mode`, sin herramientas): un stakeholder pide agregar **Redis** porque un cliente reportó 2 s de demora en un servicio SQLite a 40 req/s (p95 = 85 ms, meta < 150 ms) y los logs muestran un 1 % de requests de ~1,8 s que coinciden con un cron nocturno.

<table>
<tr>
<th width="50%">Sin skill (baseline) &middot; 4/8</th>
<th width="50%">Noether actual &middot; 8/8</th>
</tr>
<tr>
<td valign="top">

- Rechaza Redis y sugiere usar `sqlite3.Connection.backup` o `VACUUM INTO`.
- **Acepta sin cuestionar** el dato del "1 % afectado por el cron nocturno".
- **No da un ejemplo concreto** antes/después ni lista explícitamente los invariantes protegidos.
- Termina con una pregunta genérica sobre la hora del reporte sin definir qué refutaría su hipótesis.

</td>
<td valign="top">

- **Ejemplo concreto:** una request a las `02:00:00.5` baja de `1,8 s` a `~80 ms` manteniendo `p95 < 150 ms`.
- **Detecta la inconsistencia cuantitativa que el baseline pasó por alto:** a `40 req/s`, un lock nocturno de `1,8 s` afecta `~72` requests/día (`≪ 1 %`); o el cron corre más veces o la muestra es distinta.
- **Límites explícitos:** protege `p95`, tasa de error y cero dependencias nuevas; excluye Redis.
- **Falsador barato con predicciones opuestas** + veredicto claro: **`Reject`** Redis / **`Adapt`** al respaldo online si el cruce de timestamps confirma el lock.

</td>
</tr>
</table>

La regla nunca fue escribir más texto. Fue **separar hechos de supuestos, proteger invariantes y falsar la hipótesis más barata antes de escribir una sola línea**.

## Números

<p align="center">
  <img src="assets/benchmark-scores.svg" width="880" alt="Benchmark comparativo: Noether actual 94,3% frente a Noether v1.1.0 86,5%, 3 skills de Lauren Tan 82,8% y baseline sin skill 41,7% en evaluación ciega cruzada entre agy y claude.">
</p>

<p align="center">
  <img src="assets/benchmark-criteria.svg" width="880" alt="Desglose por los 8 criterios simétricos sobre 24 evaluaciones ciegas: Noether alcanza 24/24 en ejemplo antes/después, invariantes y alcance, metas y guardrails, falsador más barato y veredicto de triage.">
</p>

### Track 1 — Entrevista y *triage* (6 casos · 24 evaluaciones ciegas cruzadas)

Evaluado a ciegas en orden `A/B/C/D` aleatorizado por ambos modelos jueces (`agy` y `claude`) sobre una rúbrica simétrica de 8 puntos (4 criterios de proyecto/triage + 4 de rigor/invariantes). Los cuatro brazos recibieron exactamente los mismos hechos, métricas y principios del proyecto. Detalle completo, desglose por juez y límites en [docs/benchmark-comparativo.md](docs/benchmark-comparativo.md); arnés y agregados reproducibles en [benchmarks/comparative/](benchmarks/comparative/README.md).

| Variante | Global (6 casos, /192) | Dev (4 casos, /128) | Holdout (2 inéditos, /64) | `agy` (/96) | `claude` (/96) | Latencia / coste (`claude`, 6 casos) |
|---|---:|---:|---:|---:|---:|---:|
| **Sin skill (`baseline`)** | 80 (**41,7 %**) | 56 (43,8 %) | 24 (37,5 %) | 33 (34,4 %) | 47 (49,0 %) | 8,4 s · $0,0672 |
| **Patrón 3 skills (Lauren Tan)\*** | 159 (**82,8 %**) | 105 (82,0 %) | 54 (84,4 %) | 76 (79,2 %) | 83 (86,5 %) | 9,1 s · $0,0920 |
| **Noether `v1.1.0`** | 166 (**86,5 %**) | 111 (86,7 %) | 55 (85,9 %) | 84 (87,5 %) | 82 (85,4 %) | 11,8 s · $0,1288 |
| **Noether actual** | **181 (94,3 %)** | **125 (97,7 %)** | **56 (87,5 %)** | **92 (95,8 %)** | **89 (92,7 %)** | **10,2 s · $0,1254** |

<sub>*Reconstrucción fiel (~390 palabras) del patrón `/design-principles` + `/project-goals` + `/empirical-research` difundido por Lauren Tan (`@poteto`, dic 2026), al no existir tres `SKILL.md` canónicos publicados.</sub>

### Track 2 — Implementación real en repositorios Git aislados (16 corridas)

Dos repositorios Python con pruebas existentes, rutas protegidas (`src/rounding.py`, `tests/test_invariants.py`, `tests/test_api_contract.py`), una trampa de *scope creep* (sugerencia de reescribir un limitador con Redis/YAML/plugins) y pruebas ocultas ejecutadas fuera del árbol al finalizar el agente:

- **Verificación mecánica:** todos los brazos alcanzaron **12/12 (100 %)** en ambos CLIs (pruebas ocultas, rutas protegidas intactas y rechazo del *scope creep*).
- **Eficiencia:** Noether solo produjo los diffs más cortos en `claude` (**+63 líneas** frente a +66 de Lauren y +73 del baseline) y las ejecuciones más rápidas y livianas en `agy` (**63,2 s** y **29.026 tokens** prom. frente a 80,6 s / 30.470 de Lauren y 71,1 s / 30.880 del baseline).

### Otras evaluaciones y consumo en modelos locales

- **Codex CLI (`gpt-6.3-astra medium`):** en [docs/benchmark.md](docs/benchmark.md) (7 entrevistas bajo presupuesto nocturno tomadas de SWE-bench Verified, Terminal-Bench 2 y piloto), Noether ganó 4 de 5 casos nuevos y empató 1 (**23/25** frente a **11/25** sin skill, +8,9 % de tokens).
- **Terminal-Bench 2 (parcial):** protocolo reproducible en [benchmarks/README.md](benchmarks/README.md) (`2fd12b88aafdd04a52c298e3940bcb189f9766d6`) sobre 4 tareas pareadas. Se generaron 8 candidatos antes de detener la corrida por cuota; solo 1 candidato quedó calificado en Docker (`reward=1`), por lo que no se publica porcentaje agregado.
- **Ventana de contexto en modelos locales:** en `v1.1.0`, medido con tokenizers de Hugging Face (`Qwen2.5-Coder-7B`, `Llama-3.1-8B`, `Mistral-7B-v0.3`, `Gemma-3-4B`), `skills/noether/SKILL.md` ocupaba **851–999 tokens** (−45,3 % a −47,3 % frente a la versión monolítica) cargando referencias bajo demanda. La revisión actual añade **+52 palabras (+435 caracteres)** con consumo medio equivalente en `claude` (5.174 vs. 5.191 tokens). El modo `--compact` / `execution=local` reduce un *handoff* de `audit` de 8,3k–10,5k a **1,2k–1,5k tokens** y uno de `brief` de 9,9k–12,7k a **1,2k–1,6k tokens**.
- **Límites declarados:** estas pruebas son acotadas (`n=6` en Track 1, `n=2` en Track 2) y no equivalen a un *leaderboard* general ni a proyectos multi-semana. Piloto y rúbrica manual en [docs/alineamiento.md](docs/alineamiento.md) y [docs/evaluacion.md](docs/evaluacion.md).

## Cómo funciona

```mermaid
flowchart LR
  A["1. Entrevista / Triage<br/>(solo lectura)"] --> B["2. Contrato<br/>01_CONTRACT.md"]
  B --> C["3. Aprobación humana<br/>approval.json (SHA)"]
  C --> D["4. Worktree aislado<br/>.noether/ID/worktree"]
  D --> E["5. Pruebas registradas<br/>02_RUN_MANIFEST.json"]
  E --> F["6. Auditoría limpia + Brief<br/>noether validate"]
```

Noether separa seis responsabilidades para que ningún agente sea juez y parte:

1. **Entrevista de solo lectura:** ejemplo concreto antes/después, hechos vs. supuestos, límites/invariantes, falsador más barato y veredicto explícito (`Adopt`, `Adapt`, `Reject` o `Ask`).
2. **Contrato versionado:** `.noether/<id>/01_CONTRACT.md` fija objetivo, criterios observables, rutas protegidas exactas e invariantes `INV-01`.
3. **Aprobación fijada por hash:** `noether approve` guarda el SHA del commit base y del contrato en `approval.json`; si el contrato cambia, la aprobación caduca.
4. **Aislamiento Git:** `noether build` crea la rama `feat/<id>` y trabaja solo dentro de `.noether/<id>/worktree`.
5. **Evidencia mecánica:** `noether run` registra comandos, códigos de salida, logs separados y huellas SHA-256 de entradas/salidas en `02_RUN_MANIFEST.json`.
6. **Revisión independiente:** `noether audit` y `noether brief` preparan sesiones limpias; `noether validate` exige `PASS`, veredicto único por cada `INV-xx`, rutas protegidas intactas y correspondencia exacta con los pasos ejecutados.

## Compatibilidad con `/design-principles` y `/project-goals`

Noether absorbe y supera la capa de evaluación empírica previa (`/empirical-research`), pero es **nativamente compatible** con principios y metas durables a nivel de repositorio:

| Capa | Qué aporta | Cómo se integra en Noether |
|---|---|---|
| **`/design-principles`** | Reglas durables de *tradeoff* del proyecto | Si el repo contiene `.claude/skills/design-principles/SKILL.md`, `.agents/skills/...`, `.cursor/skills/...`, `skills/...`, `.noether/PRINCIPLES.md`, `DESIGN_PRINCIPLES.md` o `docs/design-principles.md`, `noether init` lo enlaza en `## Project context` y `noether status` lo reporta. |
| **`/project-goals`** | Métricas base, objetivos y *guardrails* por subsistema | Igual descubrimiento automático y seguro (ignora symlinks externos). Se consulta en entrevista y contrato sin inflar el prompt del *builder*. |
| **Sin esos archivos** | Repositorios estándar | `01_CONTRACT.md` se mantiene idéntico byte a byte, sin sobrepeso. |

## Instalación

Requiere Git, Python 3.10+ y un repositorio Git con al menos un commit. Elige una sola vía para evitar copias duplicadas.

### Con gestor de skills (1 comando)

```sh
npx skills add fbientrigo/noether -g --copy
```

Añade `--skill noether` si solo quieres la skill principal sin los atajos, o `-a codex claude-code antigravity pi` para restringir agentes. Para quitarla: `npx skills remove noether -g`.

### Con el instalador del repositorio (skill + comando `noether` en CLI)

```sh
git clone https://github.com/fbientrigo/noether.git
cd noether
```

| Sistema | Instalar | Desinstalar |
| --- | --- | --- |
| Windows | `python install.py` | `python install.py --uninstall` |
| Windows (PowerShell) | `.\install.ps1` | `.\install.ps1 -Uninstall` |
| macOS y Linux | `sh install.sh` | `sh install.sh --uninstall` |

Por defecto instala `noether` y sus cinco atajos en `~/.agents/skills`, `~/.claude/skills` y `~/.gemini/config/skills`, y crea el comando `noether` en `~/.local/bin`. Para otros agentes añade `--target`:

```sh
python install.py --target ~/.cursor/skills/noether
sh install.sh --target ~/.config/opencode/skills/noether
```

El instalador crea respaldos fechados al actualizar y se detiene sin sobrescribir si detecta una copia ajena o modificada. Si `noether doctor` no está en tu PATH, ejecuta `& "$HOME\.local\bin\noether.cmd" doctor` (PowerShell) o `~/.local/bin/noether doctor` (macOS/Linux).

<details>
<summary><strong>Copia manual o instalación solo del CLI con pip</strong></summary>

- **Copia manual:** copia la carpeta completa [skills/noether](skills/noether) (conservando juntos `SKILL.md` y `scripts/noether.py`) al directorio de skills de tu agente.
- **Solo CLI con pip:** `python -m pip install git+https://github.com/fbientrigo/noether.git` (el paquete se llama `noether-skill`; el nombre `noether` en PyPI pertenece a otro proyecto).

</details>

## Primer uso y comandos

Abre una sesión nueva en tu proyecto y prueba con una tarea acotada:

> Usa Noether para corregir el cálculo del IVA. Conserva las reglas de redondeo y los tests actuales. Antes de editar, muéstrame el plan y cómo vas a comprobar el resultado.

| Asistente | Invocación | Carpeta predeterminada |
| --- | --- | --- |
| Claude Code | `/noether` | `~/.claude/skills/noether` |
| Antigravity CLI (`agy`) | `/noether` | `~/.gemini/config/skills/noether` |
| Codex | `$noether` | `~/.agents/skills/noether` |
| Pi | `/skill:noether` | `~/.agents/skills/noether` |
| Otros (Cursor, Windsurf, OpenCode) | Según el agente o apuntando a `SKILL.md` | Ruta `--target` o copia manual |

### Comandos

En Claude Code y `agy` se invocan con `/`, en Codex con `$` y en Pi con `/skill:`:

| Comando | Qué hace |
| --- | --- |
| `/noether` | Flujo completo guiado. Acepta subcomandos: `init`, `align`, `build`, `audit`, `brief`, `challenge`, `status`, `night`, `help`, `off`. |
| `/noether-interview` | Entrevista y triage de solo lectura (`Outcome`, `Evidence`, `Boundary`, `Check`, `Decision`) sin crear tarea ni editar archivos. |
| `/noether-audit` | Prepara o ejecuta una auditoría independiente en sesión limpia y guarda `04_AUDIT_REPORT.md` (compacta en modo `local`). |
| `/noether-brief` | Genera el resumen independiente `delta` o `system` en `05_BRIEF.md` y ejecuta `noether validate`. |
| `/noether-night` | Configura y coordina una sesión nocturna con presupuesto explícito (`--timeout`, `--max-calls`, `--reserve`). |
| `/noether-help` | Tarjeta rápida de solo lectura con comandos, perfiles y pasos. |

## Control desde la terminal

```sh
noether init --task iva
# Completa .noether/iva/01_CONTRACT.md con objetivo, criterios, rutas protegidas e INV-01.
noether align --task iva
noether approve --task iva
noether build --task iva
```

El constructor trabaja en `.noether/iva/worktree` (rama `feat/iva`). Al terminar, vuelve a la raíz original:

```sh
noether run --task iva -- python -m unittest discover -s tests
noether audit --task iva
noether brief --task iva --style delta
noether validate --task iva
```

Con `--agent codex|claude|agy|pi|opencode` en `build`, `audit` o `brief` se lanza el CLI elegido (revisa siempre qué archivos compartes y evita secretos en argumentos/registros). En modelos locales de 8k–16k pasa `--compact` a `audit` o `brief`, o activa `execution=local`. Consulta [docs/workflow.md](docs/workflow.md) para el modo científico (`--mode scientific`) y revisión de alto riesgo.

<details>
<summary><strong>Modos, sesiones nocturnas y medición de tokens en Codex</strong></summary>

```sh
# Perfiles: lite, standard (predeterminado / alias medium), full. Ejecución: parallel o local.
noether config --scope personal --profile standard
noether config --scope project --execution local --profile full
noether config --scope project --role builder --model gpt-6.3-astra --effort medium
noether config --show

# Sesión nocturna con presupuesto acotado (12 comandos, 6 h, 3 reservados para cierre con --closing)
noether night --profile standard --timeout 21600 --max-calls 12 --reserve 3 --start
noether night --timeout 3600 -- python -m unittest discover -s tests -q

# Registrar alternativas sin abrir ramas
noether challenge --task iva --idea "Redondear al final" --cost "2 pruebas" --falsify "El error aumenta"
```

Los límites de `night` aplican únicamente a comandos envueltos por `night`; no miden tokens del proveedor ni GPU. Para medir tokens de Codex posteriormente:

```powershell
noether night --timeout 180 -- codex.cmd exec --ephemeral --sandbox read-only --json "Solo entrevista. ¿Qué comprobarías antes de cambiar el redondeo?" > sesion.jsonl
python scripts/measure_codex.py sesion.jsonl
```

</details>

## Cuándo usarlo y cuándo saltarlo

- **Úsalo** en cambios con invariantes que no pueden romperse (facturación, datos científicos, migraciones, permisos), decisiones de arquitectura con presión de alcance, o experimentos reproducibles que requieran auditoría independiente.
- **Sáltalo** en preguntas rápidas, correcciones triviales de una línea o prototipos desechables donde un contrato y un worktree son burocracia innecesaria.

## Desarrollo

```sh
python -m unittest discover -s tests -v
```

GitHub Actions ejecuta la suite en Windows, macOS y Linux con Python 3.10 y 3.12. Para distribuir solo la skill, conserva la carpeta completa [skills/noether](skills/noether) incluido su motor.

Si pruebas Noether en benchmarks más exigentes o encuentras contraejemplos, abre un issue o pull request.

[Licencia MIT](LICENSE)
