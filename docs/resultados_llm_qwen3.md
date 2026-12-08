# Etapa 4: análisis del supervisor LLM (Qwen3-4B-Instruct-2507, local)

Datos: `results/comparison/` (corrida completa en LM Studio, Windows). Análisis adicional
reproducible con `python experiments/analyze_llm_runs.py`, que escribe tablas y figuras en
`results/comparison/analisis_llm/`. **Todos los números vienen de nuestra simulación.**

Configuración evaluada: prompt `expert`, planta como caja negra, 3 corridas por planta,
10 iteraciones como máximo, punto de partida ZN en lazo cerrado, resguardos (Ms ≤ 3,
cambio ≤ 3× por iteración, ganancias ≤ 5 × ZN). Especificaciones: Mp ≤ 10 %,
ts ≤ 15 / 10 / 8 s, ess ≤ 0,02, Ms ≤ 2.

Secciones 1 a 5: configuración de referencia (`expert` + caja negra). Sección 6: ablaciones
(`expert` / `minimal` × caja negra / función de transferencia revelada, 3 corridas cada una;
las corridas de referencia se reutilizaron sin cambios).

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

## 6. Ablaciones: estilo de prompt × información sobre la planta

Tabla completa: `analisis_llm/ablaciones.md`; figura: `analisis_llm/ablaciones.png`; tablas y
figuras de cada configuración en `analisis_llm/configuraciones/`.

| Configuración | Cumplen | Corridas que no mejoran ZN | % propuestas rechazadas | Mejor violación (térmica / 2.º / 3.er) | Tokens/corrida | Tiempo/corrida |
| --- | --- | --- | --- | --- | --- | --- |
| expert · caja negra (referencia) | 0/9 | 3/9 | 16 % | 5,24 / 0,11 / **0,19** | ≈ 38 000 | ≈ 3,3 min |
| expert · FT revelada | 0/9 | 3/9 | 13 % | 2,73 / **0,05** / 1,12 | ≈ 37 000 | ≈ 3,3 min |
| minimal · caja negra | 0/9 | 7/9 | 62 % | **1,36** / 0,69 / 2,15 | ≈ 26 000 | ≈ 2,5 min |
| minimal · FT revelada | 0/9 | 7/9 | 68 % | 5,24 / 0,37 / 2,03 | ≈ 26 000 | ≈ 2,5 min |

(«No mejoran ZN»: el mejor controlador de la corrida es el inicial. Violación 0,69 en el 2.º
orden y 4,61 en el 3.er orden = quedarse en ZN.)

1. **Ninguna configuración cumple: 0 de 36 corridas en total.**
2. **El prompt experto es lo que más importa.** Con `minimal`, 14 de 18 corridas terminan
   sin mejorar el punto de partida y entre el 62 y el 68 % de las propuestas se rechazan
   (Ms > 3 en 81 casos; 16 propuestas habrían **inestabilizado el lazo**; 20 piden cambios de
   más de 3×). Las propuestas `minimal` son además «redondas» (39–66 % con un solo decimal, frente a 0 % en `expert` · FT revelada; p. ej.
   Kp = 1, Ki = 0,6, Kd = 1): el modelo adivina en vez de ajustar. Ahorra ≈ 30 % de tokens,
   pero no sirve.
3. **Revelar la función de transferencia no ayuda de forma consistente.** Mejora la térmica
   con prompt experto (ahora baja Ki en el 27 % de las propuestas, antes nunca; violación
   mínima 5,24 → 2,73) y da **la corrida más cercana a cumplir de todo el experimento**
   (2.º orden, corrida 3: Kp 0,80, Ki 0,51, Kd 0,79 → Mp 5,7 %, ts 9,7 s, falla solo
   Ms = 2,10 > 2). Pero empeora el 3.er orden (0,19 → 1,12), y con `minimal` no cambia casi
   nada.
4. **Ejemplo de la falta de razonamiento sobre el compromiso:** en esa corrida casi exitosa,
   el modelo cumple Mp y ts en la iteración 4 y después sigue subiendo Kd (Ms 2,10 → 2,45),
   cuando lo que faltaba era bajar un poco la ganancia para reducir Ms.
5. **Robustez:** los resguardos impidieron que llegara a la planta cualquier propuesta inestable.
   Las inestabilidades del mapa de robustez vienen casi siempre de corridas que se quedaron en
   ZN, que es inestable con ganancia +30 % y retardo.

## Mensaje para el video

1. Un LLM pequeño (4B) y local **no cumple las especificaciones en ninguna de 9 corridas**,
   pero en dos casos queda a un paso (falla solo ts por 1–1,5 s).
2. **Su error es de razonamiento de control, no de formato:** las respuestas son JSON válido
   y bien justificadas en apariencia, pero con diagnósticos equivocados (p. ej. «subir Ki» cuando
   el sobreimpulso lo causa un Ki alto).
3. **Los resguardos son imprescindibles:** bloquearon 14 propuestas que habrían dado Ms > 3.
4. Las reglas fijas ganan en el caso fácil; el óptimo numérico gana siempre pero con ~600
   ensayos; el LLM no supera al heurístico en ninguna configuración.
5. Ablaciones: el prompt experto es indispensable (con `minimal` casi nunca mejora ZN);
   revelar el modelo de la planta ayuda en unos casos y perjudica en otros, así que el cuello
   de botella es el razonamiento del modelo de 4B y no la información disponible.

## Próximos pasos sugeridos (opcional)

- Una corrida con un modelo más grande (p. ej. Gemini o Claude, `--llm gemini` / `--llm anthropic`)
  para separar «LLM» de «LLM de 4B».
