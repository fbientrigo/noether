# Alineamiento de Noether 1.1

El piloto respalda la utilidad de la entrevista para hacer explícitos los supuestos. Falta demostrar que mejore el resultado final de desarrollo o ahorre cuota.

## Qué se midió

Dos encargos de entrevista sin edición en Codex CLI sobre Windows. Se usaron sesiones efímeras, un límite de 110 palabras y el mismo encargo dentro de cada par. Una variante recibió las instrucciones de la skill y la otra recibió la indicación de trabajar sin skills. Se invirtió el orden en el segundo caso. La skill evolucionó entre casos, así que las filas son observaciones independientes de desarrollo, no réplicas de una versión congelada.

Un revisor independiente recibió cuatro respuestas sin etiquetas de tratamiento. Se neutralizó una referencia al nombre de la skill. Cada punto corresponde a un ejemplo antes/después, conflicto con consecuencias, límite protegido, decisión solicitada o comprobación discriminante. Véase la [rúbrica](evaluacion.md). La redacción puede revelar la variante.

| Caso | Sin skill | Con skill | Tokens sin / con | Segundos sin / con |
|---|---:|---:|---:|---:|
| Alarma, límite estricto y faltantes | 2/5 | 4/5 | 17.432 / 20.180 | 22,9 / 25,6 |
| Crecimiento, mediana absoluta frente a media relativa con ceros | 2/5 | 3/5 | 17.514 / 19.106 | 22,1 / 22,8 |

Los tokens incluyen el contexto del cliente. En ambas sesiones con skill aumentó el consumo. Ninguna respuesta recibió el punto por una prueba discriminante. En el segundo caso, la respuesta sin skill aportó una condición útil para interpretar porcentajes que la rúbrica no premió. Tras la evaluación se añadió una sola instrucción general para proponer un caso que produzca resultados distintos bajo ambas explicaciones.

## Lectura de las fuentes

- **Lauren Tan.** La entrevista pide reformular el encargo, exponer supuestos y mostrar un ejemplo antes de editar. La evaluación usa una rúbrica y una revisión sin etiquetas, como se discute en [Latent Space, minutos 17 y 25–27](https://www.youtube.com/watch?v=wyM8cSv85hk&t=1060s). Falta replicar con varios jueces de familias distintas y medir resultados finales.
- **Dex Horthy.** El contrato, el plan revisable y la separación de sesiones aplican la [compactación intencional del contexto](https://www.humanlayer.dev/blog/advanced-context-engineering). La auditoría aún puede incorporar un diff extenso. No se midió la ocupación de contexto durante una tarea larga ni el coste completo de coordinar varios agentes.
- **SkillOpt.** La [investigación de Microsoft](https://microsoft.github.io/SkillOpt/) ofrece una referencia para evaluar cambios con datos separados. En el episodio, Alessio Fanelli introduce SkillOpt. El piloto de Noether fue manual. No se ejecutó el optimizador ni se demostró una mejora generalizable.

## Límites operativos

El modo nocturno depende del asistente activo y de que cada orden pase por el control de presupuesto. El motor limita los intentos y el tiempo de las órdenes directas. Los modelos locales reciben solicitudes secuenciales. Para acreditar una revisión independiente hace falta otra sesión o persona. Ni el cambio de rol ni la mera existencia de un informe prueban independencia.

## Comprobación posterior en Windows

En sesiones nuevas con la versión instalada, se pidió una entrevista sobre reservas duplicadas, sin editar el proyecto. La guía deduplicaba por ID de solicitud y el código por correo. Codex (25,8 s), Claude Code (15,6 s) y agy (37,1 s) cargaron Noether lite y predijeron que dos ID distintos con un mismo correo producen dos reservas por ID frente a una por correo. Los tres señalaron cómo podría fallar el supuesto sobre reintentos. Git quedó limpio. Es un caso nuevo sin control emparejado, no una demostración de causalidad. No se ejecutaron builds remotos completos, modelos locales reales ni una noche entera.
