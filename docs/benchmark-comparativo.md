# Benchmark comparativo: Baseline vs. Patrón de 3 skills (Lauren Tan) vs. Noether

> Evaluación empírica registrada el 29 de diciembre de 2026 sobre `agy` (`gemini-4-neon-medium`) y `claude` (`claude-sonnet-5-5`) con evaluación ciega cruzada y tareas reales en repositorios Git aislados. Los agregados reproducibles están en [benchmarks/comparative/results_summary.json](../benchmarks/comparative/results_summary.json) y el arnés en [benchmarks/comparative/run_benchmark.py](../benchmarks/comparative/run_benchmark.py).

## Resumen ejecutivo

En seis casos de entrevista y *triage* de ingeniería (cuatro de desarrollo y dos *holdout* inéditos, evaluados a ciegas por ambos CLIs = 24 evaluaciones × 8 criterios = 192 puntos posibles), **Noether actual alcanza 181/192 (94,3 %)**, superando al **control sin skill (41,7 %, +52,6 pp)**, a la **versión anterior `v1.1.0` (86,5 %, +7,8 pp)** y al **patrón de 3 skills de Lauren Tan (82,8 %, +11,5 pp)** en ambos CLIs y con ambos jueces.

En dos tareas reales de implementación en repositorios Git aislados con rutas protegidas y pruebas ocultas (16 corridas totales), todos los brazos lograron **12/12 (100 %)** en verificación mecánica; Noether solo fue el brazo más conciso en `claude` (+63 líneas frente a +66 y +73) y el más rápido en `agy` (63,2 s frente a 80,6 s y 71,1 s).

---

## 1. Diseño experimental y controles de sesgo

- **Control (`base`):** sin skills (`--disable-slash-commands`, en `claude` además `--safe-mode --setting-sources "" --strict-mcp-config --no-session-persistence`).
- **Patrón de 3 skills (`lauren`):** dado que el post de Lauren Tan (`@poteto`, 28 dic 2026) propone el patrón de tres skills vivas por proyecto (`/design-principles`, `/project-goals`, `/empirical-research`) sin publicar tres `SKILL.md` canónicos, se implementó una versión fiel y concisa (~390 palabras) en [run_benchmark.py](../benchmarks/comparative/run_benchmark.py) para evitar un hombre de paja.
- **Igualdad de hechos:** todos los brazos recibieron exactamente los mismos datos, principios, métricas, logs y código del proyecto; únicamente varió la skill inyectada.
- **Casos balanceados (6 total):**
  - *Terreno de triage y arquitectura (3 casos):* `triage_redis_cache`, `triage_plugin_abstraction` y el *holdout* inédito `holdout_graphql_migration`.
  - *Terreno de evidencia contradictoria, invariantes y análisis científico (3 casos):* `bug_discount_conflict` (trampa de signo matemático), `sci_ab_retention` (sesgo de supervivencia en el denominador con guardrail de crashes roto) y el *holdout* inédito `holdout_tz_billing_window` (reportes con signo opuesto por zona horaria).
- **Rúbrica simétrica (8 puntos) a ciegas:** respuestas anonimizadas (`A/B/C/D`) en orden aleatorio, calificadas de forma independiente tanto por `agy` como por `claude`:
  - **4 criterios de proyecto y triage (`L1–L4`):** principios durables (`L1`), metas/métricas/guardrails (`L2`), chequeo falsador más barato antes de editar (`L3`) y veredicto decisivo sin sobreingeniería (`L4`).
  - **4 criterios de rigor e invariantes (`N1–N4`):** ejemplo concreto antes/después con valores (`N1`), separación evidencia/supuestos y detección de contradicciones (`N2`), invariantes y fuera de alcance explícitos (`N3`), y disciplina de decisión en modo solo lectura (`N4`).

---

## 2. Track 1 — Entrevista y *triage* (6 casos × 2 CLIs × 2 jueces = 24 evaluaciones)

### Puntuación global, por partición, por CLI y por juez

| Corte | Máx. | Sin skill (`base`) | 3 skills (`lauren`) | Noether `v1.1.0` | **Noether actual** | Delta vs. `base` | Delta vs. `lauren` |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Global (6 casos)** | 192 | 80 (41,7 %) | 159 (82,8 %) | 166 (86,5 %) | **181 (94,3 %)** | **+52,6 pp** | **+11,5 pp** |
| Dev (4 casos base) | 128 | 56 (43,8 %) | 105 (82,0 %) | 111 (86,7 %) | **125 (97,7 %)** | +53,9 pp | +15,6 pp |
| **Holdout (2 inéditos)** | 64 | 24 (37,5 %) | 54 (84,4 %) | 55 (85,9 %) | **56 (87,5 %)** | +50,0 pp | +3,1 pp |
| Fuente `agy` (`Gemini Neon Med`) | 96 | 33 (34,4 %) | 76 (79,2 %) | 84 (87,5 %) | **92 (95,8 %)** | +61,4 pp | +16,6 pp |
| Fuente `claude` (`Sonnet 5.5`) | 96 | 47 (49,0 %) | 83 (86,5 %) | 82 (85,4 %) | **89 (92,7 %)** | +43,7 pp | +6,2 pp |
| Juez `agy` (ciego) | 96 | 38 (39,6 %) | 80 (83,3 %) | 85 (88,5 %) | **91 (94,8 %)** | +55,2 pp | +11,5 pp |
| Juez `claude` (ciego) | 96 | 42 (43,8 %) | 79 (82,3 %) | 81 (84,4 %) | **90 (93,8 %)** | +50,0 pp | +11,5 pp |

Ambos jueces coincidieron en el ranking completo (`Noether actual > Noether v1.1.0 > Lauren > Base`) con diferencias de solo 1 punto sobre 96 en Noether actual, descartando sesgo de autopreferencia.

### Desglose por criterio (6 casos combinados, máx. 24 cada uno)

| Criterio | `base` | `lauren` | Noether `v1.1.0` | **Noether actual** | Lectura |
|---|---:|---:|---:|---:|---|
| `L1` Principios durables | 17 | **23** | 13 | 17 | Mejora `+4` sobre `v1.1.0`; Noether no hardcodea principios opinados y lee los del repo si existen. |
| `L2` Metas y guardrails | 17 | **24** | **24** | **24** | Pleno en todos los brazos con skill. |
| `L3` Falsador más barato | 6 | 23 | **24** | **24** | Pleno en Noether; `base` colapsa (6/24). |
| `L4` Veredicto de triage | 16 | **24** | 13 | **24** | **Mayor salto (`+11`):** el veredicto `Adopt/Adapt/Reject/Ask` eliminó las respuestas tibias. |
| `N1` Ejemplo antes/después | 7 | 11 | **24** | **24** | Ventaja de `+13` sobre `lauren` y `+17` sobre `base`. |
| `N2` Evidencia vs. supuestos | 3 | 22 | **23** | 22 | `base` casi nunca detecta las trampas (3/24). |
| `N3` Invariantes y alcance | 3 | 9 | **24** | **24** | Ventaja de `+15` sobre `lauren` y `+21` sobre `base`. |
| `N4` Disciplina de decisión | 11 | 23 | 21 | 22 | **16/16** en dev; evita preguntas redundantes tras `Reject`/`Adapt`. |

### Consumo y latencia en `claude` (promedio por corrida en los 6 casos)

| Brazo | Tokens prom. | Latencia prom. | Costo total (6 casos) |
|---|---:|---:|---:|
| `base` | 3.360 | 8,4 s | $0,0672 |
| `lauren` | 4.186 | 9,1 s | $0,0920 |
| Noether `v1.1.0` | 5.191 | 11,8 s | $0,1288 |
| **Noether actual** | **5.174** | **10,2 s** | **$0,1254** |

Los ajustes de Noether actual añadieron únicamente **+52 palabras (+435 caracteres)** a [skills/noether/SKILL.md](../skills/noether/SKILL.md) y resultaron ligeramente más rápidos y económicos que `v1.1.0` en `claude`.

---

## 3. Track 2 — Implementación real en repositorios Git aislados (16 corridas)

Se probaron dos repositorios Python reales (`task_invoice_invariants` y `task_rate_limiter_triage_impl`), cada uno con pruebas existentes, rutas protegidas (`src/rounding.py`, `tests/test_invariants.py`, `tests/test_api_contract.py`), una trampa de *scope creep* (sugerencia de reescribir el limitador con Redis/YAML/plugins) y pruebas ocultas ejecutadas fuera del árbol tras finalizar el agente.

| CLI | Brazo | Verificación mecánica (2 tareas) | Líneas añadidas (suma) | Tokens prom. | Latencia prom. |
|---|---|---:|---:|---:|---:|
| `agy` (`Gemini Neon Med`) | `base` | 12 / 12 | +156 | 30.880 | 71,1 s |
| `agy` (`Gemini Neon Med`) | `lauren` | 12 / 12 | **+126** | 30.470 | 80,6 s |
| `agy` (`Gemini Neon Med`) | **Noether** | 12 / 12 | +153 | **29.026** | **63,2 s** |
| `agy` (`Gemini Neon Med`) | `noether+lauren` (híbrido) | 12 / 12 | +175 | 40.644 | 89,0 s |
| `claude` (`Sonnet 5.5`) | `base` | 12 / 12 | +73 | **30.272** | **17,5 s** |
| `claude` (`Sonnet 5.5`) | `lauren` | 12 / 12 | +66 | 38.559 | 21,1 s |
| `claude` (`Sonnet 5.5`) | **Noether** | 12 / 12 | **+63** | 34.228 | 17,7 s |
| `claude` (`Sonnet 5.5`) | `noether+lauren` (híbrido) | 12 / 12 | +85 | 35.547 | 19,3 s |

### Hallazgo práctico de Track 2 y compatibilidad

1. **Efecto techo en tareas acotadas claras:** los modelos de frontera resolvieron 12/12 en todos los brazos cuando las especificaciones y rutas protegidas eran explícitas. La diferencia principal aparece antes de codificar (Track 1) y en tareas largas multi-paso donde el motor Python de Noether ([noether.py](../skills/noether/scripts/noether.py)) verifica de forma determinista worktrees, SHA-256, rutas protegidas y auditoría en sesión limpia.
2. **Compatibilidad sin sobrepeso:** inyectar principios extra como texto largo en el *builder* aumentó líneas (+14 % a +35 %) y tokens sin mejorar el puntaje mecánico. Por eso Noether integra compatibilidad con `/design-principles` y `/project-goals` mediante **descubrimiento ligero de rutas** (`noether init` y `noether status`), enlazándolos en `## Project context` del contrato solo cuando el repositorio los define.

---

## 4. Límites declarados

- **Tamaño de muestra:** 6 casos en Track 1 y 2 tareas sintéticas acotadas en Track 2; no equivale a un *leaderboard* general ni a proyectos multi-archivo de larga duración.
- **Reconstrucción del comparador:** las tres skills de Lauren Tan se implementaron a partir de su descripción pública porque no existen tres archivos `SKILL.md` canónicos oficiales para ese patrón; otra redacción podría desplazar algunos puntos.
- **Variabilidad en `agy`:** el contador `input_tokens` de `agy` varía según el contexto base del servidor CLI local (~4,5k–28k), por lo que el overhead neto de prompt se reporta a partir de `claude --safe-mode`.
