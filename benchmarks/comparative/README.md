# Benchmark comparativo: Baseline vs. Patrón de 3 skills (Lauren Tan) vs. Noether

Protocolo reproducible para evaluar `skills/noether/SKILL.md` frente a un control sin skill (`base`) y una implementación fiel del patrón minimalista de tres skills de proyecto difundido por Lauren Tan (`@poteto`, dic 2026: `/design-principles`, `/project-goals`, `/empirical-research`).

## Qué incluye esta carpeta

- [run_benchmark.py](run_benchmark.py): ejecutor pareado para Track 1 (4 casos dev + 2 casos *holdout* inéditos) y evaluación ciega cruzada con `agy` y `claude` en orden aleatorizado.
- [results_summary.json](results_summary.json): agregados verificados de las corridas registradas (29 dic 2026) con `agy` (`gemini-4-neon-medium`) y `claude` (`claude-sonnet-5-5`).

## Reproducción

Requiere `agy` y/o `claude` autenticados en tu máquina. Los resultados se escriben fuera del árbol Git para no ensuciar el repositorio:

```sh
python benchmarks/comparative/run_benchmark.py --stage all --out /tmp/noether-comparative
```

Para correr solo uno de los CLIs:

```sh
python benchmarks/comparative/run_benchmark.py --stage all --clis claude --out /tmp/noether-claude
```

El informe completo con metodología, desglose por criterio, Track 2 en repositorios Git aislados y límites está en [docs/benchmark-comparativo.md](../../docs/benchmark-comparativo.md).
