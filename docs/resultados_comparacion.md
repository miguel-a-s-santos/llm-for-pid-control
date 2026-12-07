# Etapa 3: comparación de métodos (versión offline)

Reproducir con `python experiments/compare_methods.py`. Tablas completas y figuras en `results/comparison/`.

> **Estado:** esta versión compara los métodos clásicos, el sintonizador heurístico por reglas y el óptimo numérico. Las filas del LLM se agregan con la misma orden, sin cambiar código, cuando haya una clave de API, por ejemplo `--llm gemini:<modelo> --runs 5 --prompt-styles expert minimal`. **Todos los números de esta página vienen de la simulación propia**, no de la literatura.

## Diseño experimental

| Elemento | Detalle |
| --- | --- |
| Plantas | Térmica con retardo, segundo orden subamortiguado con retardo, tercer orden (s+1)⁻³ |
| Especificaciones | Mp ≤ 10 %, ts ≤ 15 / 10 / 8 s, ess ≤ 0,02, Ms ≤ 2 |
| Punto de partida de los supervisores | Ziegler-Nichols en lazo cerrado |
| Presupuesto | 10 iteraciones (ensayos en lazo cerrado) por corrida |
| Resguardos | Ganancias en [0, 5 × ZN], cambio ≤ 3× por iteración, lazo estable, Ms ≤ 3 |
| Repeticiones LLM | `--runs` (3 por defecto) para medir la variabilidad |
| Ablaciones LLM | Prompt `expert` frente a `minimal`; planta caja negra frente a función de transferencia revelada |
| Referencia de mejor caso | Nelder-Mead con 3 puntos de partida (580 a 700 simulaciones) |
| Robustez | Ganancia +30 %, retardo adicional, ambos; ruido de medición σ = 0,01 |

## Resultados nominales

| Planta | Método | Mp [%] | ts [s] | IAE | Ms | Cumple | Ensayos |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Térmica | ZN lazo cerrado | 56,6 | 19,0 | 5,49 | 2,61 | no | 1 |
| Térmica | Tyreus-Luyben | 0 | 13,7 | 4,23 | 2,33 | no | 1 |
| Térmica | Heurístico | 0,04 | 24,4 | 7,43 | 1,80 | no | 11 |
| Térmica | Óptimo numérico | 4,9 | 9,2 | 3,37 | 2,00 | sí | 700 |
| 2.º orden | ZN lazo cerrado | 2,4 | 15,9 | 2,87 | 2,19 | no | 1 |
| 2.º orden | ZN curva de reacción | 67,9 | ∞ | 15,3 | 20,4 | no | 1 |
| 2.º orden | Heurístico | 0 | 15,5 | 2,91 | 1,86 | no | 11 |
| 2.º orden | Óptimo numérico | 5,1 | 5,8 | 1,94 | 2,00 | sí | 644 |
| 3.er orden | ZN lazo cerrado | 52,8 | 9,7 | 2,22 | 2,24 | no | 1 |
| 3.er orden | Tyreus-Luyben | 0,9 | 16,9 | 2,18 | 1,57 | no | 1 |
| 3.er orden | Heurístico | 0 | 5,8 | 1,86 | 1,40 | sí | 7 |
| 3.er orden | Óptimo numérico | 3,4 | 4,1 | 1,19 | 2,00 | sí | 582 |

## Hallazgos hasta ahora

1. **Ningún método clásico cumple las especificaciones en ninguna planta.** ZN es rápido pero con 53 a 68 % de sobreimpulso; Tyreus-Luyben es robusto pero lento.
2. **Las reglas fijas solo funcionan en el caso fácil.** El heurístico cumple en el tercer orden en 6 iteraciones, pero en las plantas con retardo queda atrapado entre objetivos que compiten (bajar Mp y Ms lo vuelve lento) y agota las 10 iteraciones.
3. **El óptimo numérico cumple en las tres plantas, pero necesita entre 580 y 700 simulaciones**, algo inviable como ensayos en una planta real. Es la cota de lo alcanzable, no un competidor justo.
4. **El óptimo es frágil:** queda justo en Ms = 2 y, con ganancia +30 % y retardo extra, el tercer orden se vuelve inestable. El heurístico, más conservador, sigue estable en todos los escenarios. Hay un compromiso entre desempeño nominal y robustez que conviene discutir en el video.
5. **La pregunta abierta para el LLM:** ¿llega a cumplir las especificaciones en pocas iteraciones (≤ 10) donde las reglas fijas fallan, y con qué robustez y qué variabilidad entre corridas?

## Métricas que se reportan para el LLM (tabla 2 de `resultados.md`)

Tasa de éxito, iteraciones hasta cumplir (media y desviación), llamadas, propuestas rechazadas o recortadas por los resguardos, violación final, IAE final (media y desviación), coeficiente de variación de Kp entre corridas, tokens y latencia.
