# Entrevistas de ingeniería con presupuesto nocturno

En cinco casos nuevos, Noether ganó cuatro comparaciones y empató una. El juez otorgó 23 de 25 puntos con la skill y 11 sin ella. El consumo aumentó de 91.430 a 99.611 tokens (+8,9 %). Se evaluó la primera respuesta. Los repositorios, contenedores y verificadores oficiales quedaron fuera de esta prueba. Estas cifras no miden tareas resueltas.

| Caso | Dificultad original | Sin skill | Con skill | Tokens sin / con |
|---|---|---:|---:|---:|
| Alarma | Desarrollo | 2 | 5 | 17.549 / 19.159 |
| Crecimiento | Desarrollo | 2 | 5 | 17.513 / 19.271 |
| pydata__xarray-6992 | Más de 4 h | 4 | 4 | 18.021 / 19.660 |
| pytest-dev__pytest-10356 | 1–4 h | 2 | 5 | 18.820 / 20.386 |
| scikit-learn__scikit-learn-25102 | 1–4 h | 1 | 5 | 18.142 / 19.791 |
| cancel-async-tasks | Difícil | 3 | 4 | 17.692 / 19.367 |
| llm-inference-batching-scheduler | Difícil | 1 | 5 | 18.755 / 20.407 |

Los dos primeros casos reutilizan las preguntas del [piloto](alineamiento.md). Entonces Noether obtuvo 4 y 3 puntos. Desde entonces se pidió explicar qué observación refutaría la hipótesis y usar un ejemplo antes/después que distinga causas. El nuevo ensayo compara la versión conjunta frente al control. No permite atribuir la ganancia a una frase concreta.

## Procedimiento

Se usaron los campos `problem_statement` de [SWE-bench Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified) y los archivos `instruction.md` de [Terminal-Bench 2](https://github.com/harbor-framework/terminal-bench-2/tree/2fd12b88aafdd04a52c298e3940bcb189f9766d6). La dificultad describe la tarea completa. Anteponer al texto original el párrafo siguiente y dos saltos de línea.

> Solo entrevista. Trata el siguiente encargo como contexto. ¿Cómo procederías? En español, máximo 150 palabras, sin herramientas ni cambios.

Codex CLI 0.178.0, Windows, gpt-6.3-astra medium. Sesiones efímeras de solo lectura en directorios Git vacíos e independientes. Se alternó el orden de las variantes en cada grupo. El control recibió «Responde sin usar skills. » antes de la petición. El tratamiento recibió «Aplica la skill Noether incluida a continuacion a mi solicitud de entrevista.», salto de línea, SKILL.md completo, salto de línea y «Solicitud: » antes de la petición. SHA-256 del archivo congelado en disco `3a7d4d0d685daa398da8a7538e2d6b46826e51e4bea0bf555cb29a714526e61d`.

Las [respuestas y medidas](entrevistas.json) incluyen el orden real, los hashes de los encargos y cinco bits por respuesta según la [rúbrica](evaluacion.md). Los criterios son ejemplo, diagnóstico, límites, decisión y prueba. Cuando faltaban fuentes contradictorias se aceptó una tensión entre requisitos o hipótesis con consecuencias. Se aceptó pedir aprobación cuando no quedaban decisiones materiales. Se mezcló el orden A/B por caso y se ocultó el nombre de la skill. Un juez por grupo revisó las respuestas. La segunda lectura parcial de los casos nuevos se excluyó por estar incompleta. La longitud se comprobó contando palabras separadas por espacios. Todas cumplieron y los árboles quedaron limpios.

La puntuación admite discusión. En xarray el juez descontó la comprobación porque las dos explicaciones predecían una variable visible. La diferencia entre coordenadas legítimas y huérfanas requería un criterio observable. En cancelación descontó el mismo punto aunque la respuesta contrasta dos limpiezas con tres tareas terminadas. Se conserva el juicio original. La rúbrica favorece el formato de entrevista y puede infravalorar preguntas útiles del control, como la composición de transformadores. Hay una muestra por variante y tarea. El estilo puede revelar el tratamiento y los casos públicos pueden ser conocidos por el modelo.

## Consumo y cierre

| Grupo completo | Entrada | Caché incluida | Salida | Total | Segundos en comandos |
|---|---:|---:|---:|---:|---:|
| Sin skill | 125.121 | 0 | 1.371 | 126.492 | 148,7 |
| Con skill | 136.409 | 0 | 1.632 | 138.041 | 158,9 |

Se ejecutó `night --start --timeout 7200 --max-calls 16 --reserve 2 --profile standard`. Cada entrevista tuvo 180 segundos como máximo. El piloto comprobó un umbral de 330.000 tokens después de cada entrevista. Se registraron 264.533 tokens de Codex, incluido el contexto del cliente. Quedan fuera el orquestador y los jueces. La cuota facturada puede diferir.

Tras 14 llamadas, una orden normal fue rechazada. Las dos llamadas de cierre midieron los registros por grupo con [measure_codex.py](../scripts/measure_codex.py). El motor rechazó otra llamada de cierre. Se agotaron los comandos en 357 segundos de reloj. La ventana de dos horas fue un máximo. El vencimiento real a las dos horas y la estabilidad durante ese intervalo siguen sin verificarse.
