# Etapa 4: análisis del supervisor LLM (Qwen3-4B-Instruct-2507, local)

Datos: `results/comparison/` (corrida completa en LM Studio, Windows). Análisis adicional
reproducible con `python experiments/analyze_llm_runs.py`, que escribe tablas y figuras en
`results/comparison/analisis_llm/`. **Todos los números vienen de nuestra simulación.**

Configuración evaluada: prompt `expert`, planta como caja negra, 3 corridas por planta,
10 iteraciones como máximo, punto de partida ZN en lazo cerrado, resguardos (Ms ≤ 3,
cambio ≤ 3× por iteración, ganancias ≤ 5 × ZN). Especificaciones: Mp ≤ 10 %,
ts ≤ 15 / 10 / 8 s, ess ≤ 0,02, Ms ≤ 2.

> **Ablaciones pendientes.** Esta corrida solo incluye `expert` + caja negra. Las variantes
> `minimal` y función de transferencia revelada no se ejecutaron, así que no hay resultados de
> ablación todavía (ver «Próximos pasos»).

## 1. Resultado nominal por método

Violación = suma de excesos relativos sobre los límites (0 = cumple). LLM: las 3 corridas.

| Planta | ZN | Tyreus-Luyben | Heurístico | LLM (corridas 1 / 2 / 3) | Óptimo numérico |
| --- | --- | --- | --- | --- | --- |
| Térmica | 5,24 | 0,17 | 0,63 | 5,24 / 5,24 / 5,24 | **0** (700 sim.) |
| 2.º orden | 0,69 | > 5 (no se establece) | 0,55 | 0,65 / 0,62 / **0,11** | **0** (644 sim.) |
| 3.er orden | 4,61 | 1,11 | **0** (6 iter.) | 1,94 / **0,19** / 1,31 | **0** (582 sim.) |

**Tasa de éxito del LLM: 0 de 9 corridas.** El heurístico cumple en 1 de 3 plantas, el óptimo
en 3 de 3, los métodos clásicos en ninguna.

Mejores corridas del LLM (casi cumplen):

| Planta | Corrida | Kp / Ki / Kd | Mp [%] | ts [s] | Ms | IAE | Falla en |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.º orden | 3 | 0,737 / 0,479 / 0,599 | 8,6 | 11,1 | 1,98 | 2,31 | ts (límite 10 s) |
| 3.er orden | 2 | 3,95 / 1,20 / 3,19 | 9,0 | 9,5 | 1,63 | 1,72 | ts (límite 8 s) |

En el 2.º orden, la corrida 3 es el mejor controlador que no es el óptimo: menor IAE (2,31)
que ZN (2,87) y el heurístico (2,91), y es la única que se movió hacia el óptimo (subió Kd de
0,44 a 0,60). En el 3.er orden, la corrida 2 bajaba Mp de forma monótona (33 → 9 %) y se quedó
sin iteraciones.

## 2. Comportamiento de la búsqueda (`comportamiento_busqueda.md`, `ganancias_por_iteracion.png`)

1. **Planta térmica: el LLM nunca mejora el punto de partida (3 de 3 corridas).** El problema
   de ZN aquí es un Ki demasiado alto (1,37; el óptimo usa 0,31 y el heurístico lo baja a 0,13).
   En sus 30 propuestas el LLM **nunca bajó Ki** (16 subidas, 14 sin cambio). Su diagnóstico
   lo dice explícitamente: «Ki is low … slightly increase Ki». Resultado: 14 de 30 propuestas
   (47 %) rechazadas por el resguardo de Ms > 3; la corrida 3 tuvo las 10 rechazadas y repitió
   la misma Kp = 3,67, Ki = 1,65 variando solo Kd. **Los resguardos funcionaron: ningún
   controlador inestable llegó a la planta.**
2. **2.º orden: oscilación en el espacio de ganancias.** Las corridas 1 y 2 alternan
   Kp ± 10 % y Ki ± 10 % casi en lazo (sube → Mp > 10 %, baja → ts > 15 s) casi sin tocar Kd, que es
   lo que hacía falta. Solo el 30 % de los pasos mejoran la violación. El heurístico cae en el
   mismo ciclo.
3. **3.er orden: dirección correcta al inicio, sin memoria después.** Las tres corridas
   empiezan bien (bajar Kp y Ki, subir Kd; la misma dirección que el heurístico), pero la corrida
   1 repite el mismo tipo de ajuste (bajar Kp y Ki ≈ 10 %, subir Kd ≈ 5 %) durante 9 iteraciones mientras el
   IAE empeora de 2,09 a 4,64: no usa el historial. La corrida 2 sí corrige y se acerca.
4. **Experimentos desperdiciados:** 4 propuestas repiten ganancias ya probadas (térmica
   corrida 1 aplica tres veces seguidas las mismas ganancias).

## 3. Variabilidad entre corridas

Con temperatura por defecto, las 3 corridas divergen mucho salvo en la térmica (donde las tres
se quedan en ZN): violación final 0,11–0,65 en el 2.º orden y 0,19–1,94 en el 3.er orden; IAE
final 2,31–3,28 y 1,72–2,43; CV de Kp entre corridas 0,02 y 0,19. Con 3 corridas, una sola
puede cambiar la conclusión, así que conviene reportar todas (figura `resultado_por_corrida.png`).

## 4. Robustez (`robustez_mapa.png`, cada corrida evaluada)

- Térmica: el LLM hereda la fragilidad de ZN (Mp 137 % con retardo +1 s; **inestable** con
  ganancia +30 % y retardo).
- 2.º y 3.er orden: los controladores del LLM son **estables en los 4 escenarios** y algo
  más robustos que el óptimo en el 3.er orden (el óptimo se vuelve inestable con ganancia +30 %
  y retardo), pero ninguno cumple fuera del nominal.
- El heurístico es el más robusto (estable siempre, Mp ≤ 26 %), al precio de ser lento.

## 5. Costo

≈ 38 000 tokens y ≈ 3,3 min por corrida de 10 iteraciones (≈ 19 s por llamada) en un modelo de
4B parámetros local, frente a 0 para el heurístico y 580–700 simulaciones para el óptimo.

## Mensaje para el video

1. Un LLM pequeño (4B) y local **no cumple las especificaciones en ninguna de 9 corridas**,
   pero en dos casos queda a un paso (falla solo ts por 1–1,5 s).
2. **Su error es de razonamiento de control, no de formato:** las respuestas son JSON válido
   y bien justificadas en apariencia, pero con diagnósticos equivocados (p. ej. «subir Ki» cuando
   el sobreimpulso lo causa un Ki alto).
3. **Los resguardos son imprescindibles:** bloquearon 14 propuestas que habrían dado Ms > 3.
4. Las reglas fijas ganan en el caso fácil; el óptimo numérico gana siempre pero con ~600
   ensayos; el LLM no supera al heurístico en esta configuración.

## Próximos pasos sugeridos (antes del 11/12)

- Ablaciones con el mismo modelo, en la máquina local:
  `python experiments/compare_methods.py --llm lmstudio --runs 3 --prompt-styles expert minimal --information black-box revealed --workers 1 --reuse-logs`
  (reaprovecha las corridas ya hechas; ≈ 27 corridas nuevas × 3,3 min ≈ 1,5 h).
- Opcional: una corrida con un modelo más grande (p. ej. Gemini) para separar «LLM» de «LLM
  de 4B».
