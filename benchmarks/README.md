# Benchmarks (Terminal-Bench 2)

> [!NOTE]
> Evaluación parcial interrumpida por el usuario. **No es un resultado oficial del leaderboard** y no incluye porcentaje agregado.

## Protocolo

- **Revisión oficial de Terminal-Bench 2:** `2fd12b88aafdd04a52c298e3940bcb189f9766d6` (checkout limpio).
- **Tareas pareadas:** `cancel-async-tasks`, `regex-log`, `distribution-search` y `constraints-scheduling`, comparando el brazo de control (`base`, sin skills) frente a Noether (`skill`, aplicando `skills/noether/SKILL.md` como builder) en orden alternado.
- **Generación:** `codex exec` en modo `read-only` con `gpt-6.3-astra` y `model_reasoning_effort="medium"`.
- **Seguridad:** es obligatorio **revisar manualmente** los scripts `.sh` generados antes de ejecutarlos. La verificación corre cada candidato de forma aislada en un contenedor **Docker desechable** (`--cpus 2`, `--memory 2g`, eliminado al salir).

## Reproducción

1. Generar los 8 candidatos pareados (el directorio de salida no debe existir previamente):

   ```bash
   python benchmarks/generate.py /ruta/a/terminal-bench-2 /ruta/a/salida
   ```

2. Revisar manualmente los archivos `<tarea>-<brazo>.sh` en el directorio de salida.

3. Ejecutar el verificador oficial sobre un candidato en Docker desechable (valida `ctrf.json` y `reward.txt=1`):

   ```bash
   ./benchmarks/verify.sh /ruta/a/terminal-bench-2 <tarea> /ruta/a/salida/<tarea>-<brazo>.sh
   ```

## Estado de la corrida registrada

- **Candidatos generados:** 8 con Codex Astra medium (`74453` tokens en control; `79501` tokens con Noether).
- **Interrupción:** prueba detenida por el usuario por consumo del límite de 5 horas.
- **Calificación:** solo `cancel-async-tasks` (control) confirmado con `reward=1`; los otros 7 candidatos quedaron sin calificar.
- **Sin porcentaje agregado:** no se calcula tasa de éxito global al faltar 7 verificaciones.

## Contribuir con corridas completas

Esta evaluación quedó acotada y sin completar. Si corres la verificación completa o pruebas Noether en benchmarks más exigentes (otros modelos, más tareas o flujos de extremo a extremo), abre un issue o pull request con el protocolo, los registros relevantes y los fallos que encuentres.
