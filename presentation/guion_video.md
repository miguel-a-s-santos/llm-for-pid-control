# Guion del videoinforme (≈ 19 min)

**Diapositivas:** `presentation/slides.pdf` (33 diapositivas). **Ritmo de referencia:** unas 130 palabras por minuto. Los tiempos acumulados están entre corchetes; si vas atrasado, las diapositivas marcadas como *(acortable)* se pueden decir en una sola frase.

Convención para el discurso: cada vez que cambies de **literatura** a **resultado propio**, dilo en voz alta («esto lo reportan los autores» / «esto lo medí yo»). La guía de la materia lo pide de forma explícita.

---

## Bloque 1 · Problema y pregunta (≈ 2 min 30 s)

### Diapositiva 1 · Título [0:00 – 0:20]
> Hola, soy Miguel Santos. En este trabajo final de Tópicos de Inteligencia Artificial estudio si un modelo de lenguaje puede supervisar el ajuste de un controlador PID, y lo comparo en simulación con Ziegler-Nichols, con un sintonizador por reglas y con un óptimo numérico.

### Diapositiva 2 · Recorrido [0:20 – 0:45]
> Primero presento el problema y la pregunta; después los conceptos y lo que dice la literatura; luego mi prueba propia y sus resultados; y cierro con la discusión. Para que quede claro qué es de quién, cada diapositiva tiene una etiqueta: azul es literatura, naranja es un resultado mío y verde es una decisión de diseño de mi prueba.

### Diapositiva 3 · Problema y motivación [0:45 – 1:45]
> El PID es el controlador más usado en la industria, pero su desempeño depende de tres ganancias. Las reglas clásicas, como Ziegler-Nichols, se aplican con un solo ensayo, pero dan respuestas agresivas, y el ajuste fino lo termina haciendo un experto por prueba y error.
> Los modelos de lenguaje leen números y texto, y pueden justificar decisiones. Entonces la pregunta natural es si pueden hacer ese ajuste fino como lo haría un ingeniero: mirar la respuesta, diagnosticar y proponer nuevas ganancias.
> Es importante aclarar la idea: el LLM no controla la planta en tiempo real. Supervisa el proceso de sintonía, y lo hace detrás de resguardos de seguridad. Y algo que me interesaba en particular: casi toda la evidencia publicada usa modelos grandes en la nube. Yo quería ver qué pasa con un modelo pequeño que corre en una computadora personal.

### Diapositiva 4 · Pregunta central [1:45 – 2:30]
> La pregunta central es: ¿en qué medida un LLM puede supervisar el ajuste de un PID, identificar deficiencias en la respuesta y proponer ganancias que mejoren el desempeño frente a métodos convencionales?
> La dividí en tres: interpretación, es decir, si traduce métricas en diagnósticos correctos; desempeño, si cumple especificaciones donde las reglas no y con cuántos ensayos; y confiabilidad, qué tan variable es y qué resguardos necesita.

---

## Bloque 2 · Conceptos y antecedentes (≈ 5 min)

### Diapositiva 5 · Parte 1 [2:30 – 2:35]
> Empiezo con los conceptos necesarios.

### Diapositiva 6 · PID en lazo cerrado [2:35 – 3:15]
> El PID calcula la acción de control sumando tres términos sobre el error: uno proporcional al error actual, uno proporcional a su integral y uno proporcional a su derivada. Subir Kp hace al sistema más rápido pero con más sobreimpulso; Ki elimina el error en régimen pero en exceso produce oscilaciones; y Kd agrega amortiguamiento, aunque amplifica el ruido. Ajustar es encontrar un equilibrio entre estos efectos, que además interactúan entre sí.

### Diapositiva 7 · Métricas y especificaciones [3:15 – 4:05]
> Para decidir si un ajuste es bueno uso las métricas clásicas de la respuesta al escalón: sobreimpulso, tiempo de subida, tiempo de establecimiento y error en régimen, más el IAE, que integra el error. Para la robustez uso la sensibilidad máxima Ms; Åström y Hägglund recomiendan valores entre 1,4 y 2.
> A la derecha están las especificaciones que elegí: sobreimpulso de 10 % como máximo, un tiempo de establecimiento distinto para cada planta, y Ms menor o igual a 2. Lo difícil es justamente pedir velocidad y robustez al mismo tiempo, porque compiten.

### Diapositiva 8 · Sintonía clásica [4:05 – 4:50]
> Los métodos clásicos son fórmulas de un solo ensayo. Ziegler-Nichols en lazo cerrado lleva el lazo al límite de estabilidad, mide la ganancia y el período últimos, y aplica una tabla. Tyreus-Luyben usa los mismos datos con una tabla más conservadora.
> Según Åström y Hägglund, el criterio de Ziegler-Nichols de decaimiento de un cuarto produce lazos poco amortiguados y poco robustos. Y ninguna de estas reglas permite pedir especificaciones concretas. Ahí es donde un supervisor iterativo puede aportar.

### Diapositiva 9 · Antecedentes con LLM [4:50 – 5:50]
> Revisé cuatro trabajos recientes. ControlAgent, de Guo y colegas, usa agentes LLM que diseñan el controlador mientras un agente en Python hace todos los cálculos; lo evalúan en un banco de 500 tareas. AgenticControl, de Narimani y Emami, usa seis agentes con roles de actor, crítico y juez, y lo prueban en péndulos y en un motor. Arif y Rahim llevan la idea a hardware real: un servomotor con un agente que monitorea y otro que propone ganancias en un rango seguro. Y Wen y colegas experimentan con un LLM controlando un tanque de agua.
> El patrón común es que el LLM razona y el simulador calcula. Ese es el patrón que adopté.

### Diapositiva 10 · Qué reportan [5:50 – 6:50]
> Estos son resultados de los autores, no míos. En ControlAgent, un LLM solo, sin herramientas ni iteración, acierta muy poco: entre 0,4 y 19 % según la clase de planta. Con el cálculo externo y la realimentación, ControlAgent llega a entre 82 y 100 %, por encima del sintonizador de MATLAB.
> En AgenticControl, el PID diseñado por los agentes reduce el error frente a PIDTuner en el péndulo invertido, aunque en el motor no alcanza todas las metas y los resultados cambian según el LLM usado. Y Arif y Rahim reportan que los errores bajan en el servomotor real, pero que las ganancias varían entre corridas y que, sin un prompt guía, el agente a veces abandona el ajuste.

### Diapositiva 11 · Riesgos *(acortable)* [6:50 – 7:30]
> La misma literatura advierte riesgos: un LLM no garantiza estabilidad, no es determinista, no es confiable haciendo cuentas, y los resultados dependen mucho del modelo. De ahí salen mis decisiones de diseño: el simulador mide todo, hay resguardos antes de aplicar cualquier propuesta, repito cada experimento, comparo con referencias fuertes y no solo con Ziegler-Nichols, y pruebo un modelo pequeño y local.

---

## Bloque 3 · Prueba propia (≈ 3 min)

### Diapositiva 12 · Parte 2 [7:30 – 7:35]
> A partir de acá, todo lo que muestro lo obtuve yo, con el código del repositorio.

### Diapositiva 13 · Plantas [7:35 – 8:05]
> Usé tres plantas típicas: un proceso térmico lento con retardo; un sistema de segundo orden poco amortiguado, que oscila; y el sistema de tercer orden, un clásico de la literatura PID. Cada ensayo simula un escalón de referencia y una perturbación de carga, y calcula quince métricas.

### Diapositiva 14 · Arquitectura [8:05 – 8:55]
> En cada iteración el simulador ensaya el controlador actual y calcula las métricas. El LLM recibe las especificaciones, los límites y todo el historial de ensayos, y responde con un JSON que contiene su diagnóstico, su razonamiento y las nuevas ganancias. Antes de aplicarlas pasan por resguardos: rango de ganancias, cambio máximo por iteración, estabilidad del lazo y Ms menor que 3. Si la propuesta se rechaza, el motivo vuelve al LLM en la siguiente iteración. Hay un máximo de 10 iteraciones.

### Diapositiva 15 · Prompt *(acortable)* [8:55 – 9:25]
> Este es un extracto del prompt. Le doy el rol de ingeniero de control, una base de conocimiento de sintonía sacada de Åström y Hägglund, y le pido razonar paso a paso. La planta es una caja negra: el modelo no ve la función de transferencia, solo las métricas, como pasaría en una planta real.

### Diapositiva 16 · Diseño experimental [9:25 – 10:15]
> Comparé cinco formas de ajustar. Las tres reglas clásicas, con un ensayo. Un sintonizador heurístico por reglas, sin LLM, que usa el mismo lazo y los mismos resguardos: es mi referencia de "sistema experto". El LLM, que es Qwen3 de 4 mil millones de parámetros, corriendo localmente con LM Studio, con tres corridas por planta. Y un óptimo numérico con Nelder-Mead, que usa cientos de simulaciones y sirve como cota de lo alcanzable, no como competidor justo.
> Todos los supervisores parten de Ziegler-Nichols, tienen el mismo presupuesto de 10 ensayos, y al final pruebo la robustez de cada controlador con errores de modelo.

---

## Bloque 4 · Resultados (≈ 5 min 15 s)

### Diapositiva 17 · Línea base [10:15 – 10:45]
> Primero, la línea base. Ningún método clásico cumple las especificaciones en ninguna planta. Ziegler-Nichols da entre 53 y 68 % de sobreimpulso, como anticipa la literatura; Tyreus-Luyben es robusto pero lento.

### Diapositiva 18 · Tabla general [10:45 – 11:25]
> Esta tabla resume el resultado nominal. Las filas naranjas son el LLM, en su corrida mediana. En las tres plantas, el único que cumple siempre es el óptimo numérico, pero necesita entre 580 y 700 simulaciones. El sintonizador por reglas cumple en el tercer orden con 7 ensayos. El LLM no cumple en ninguna; en la planta térmica su mejor controlador sigue siendo el de Ziegler-Nichols.

### Diapositiva 19 · 0 de 9 [11:25 – 12:05]
> En números: el LLM cumplió en cero de nueve corridas. Las reglas cumplieron en una de tres plantas, y el óptimo en las tres.
> Pero hay matices. Este gráfico muestra cada corrida por separado: dos corridas quedaron muy cerca. En el segundo orden, una llegó a 8,6 % de sobreimpulso y 11,1 segundos, contra un límite de 10. En el tercer orden, otra quedó en 9 % y 9,5 segundos, contra 8. O sea, a un paso.

### Diapositiva 20 · Plano Mp–ts [12:05 – 12:40]
> Acá se ve el camino de cada corrida. La zona verde es la que cumple. En la térmica, el LLM se aleja de la zona. En el segundo orden, gira alrededor del punto de partida. En el tercer orden da un buen primer paso, y después una de las corridas se desplaza hacia la derecha, volviéndose más lenta en cada iteración.

### Diapositiva 21 · Respuesta temporal *(acortable)* [12:40 – 13:05]
> En la respuesta temporal del tercer orden, el LLM bajó el sobreimpulso de Ziegler-Nichols del 53 al 23 %. Mejora, pero no alcanza el 10 % pedido. Las reglas y el óptimo sí entran en la banda antes de 8 segundos.

### Diapositiva 22 · Ganancias por iteración [13:05 – 13:50]
> Esta figura explica por qué. En la planta térmica, el problema de Ziegler-Nichols es un Ki demasiado alto: el óptimo usa cuatro veces menos. En treinta propuestas el LLM nunca bajó Ki, y casi la mitad de sus propuestas fueron rechazadas por los resguardos, las cruces rojas. En el segundo orden sube y baja Kp y Ki un 10 % en ciclo, sin tocar Kd, que era lo que faltaba. Y en el tercer orden, una corrida repite el mismo ajuste nueve veces mientras el error empeora.

### Diapositiva 23 · Razonamiento [13:50 – 14:30]
> Lo interesante es que el error no es de formato. Todas las respuestas fueron JSON válido y con justificaciones que suenan bien. Cuando acierta, el diagnóstico es de manual: "el problema es el sobreimpulso, bajo Kp y Ki y subo Kd". Pero en la térmica dice "Ki es bajo, lo subo", cuando Ki es cuatro veces mayor que el óptimo. Es un diagnóstico convincente y falso. Además, la variabilidad entre corridas iguales es alta, y cada corrida tardó unos tres minutos.

### Diapositiva 24 · Ablaciones [14:30 – 15:15]
> También probé si el problema era el prompt o la falta de información. Crucé dos estilos de prompt, el experto y uno mínimo, con dos niveles de información: planta como caja negra o con la función de transferencia revelada. En total, 36 corridas, y ninguna cumple.
> Lo que más pesa es el prompt experto: con el mínimo, 14 de 18 corridas no mejoran el punto de partida, se rechazan dos de cada tres propuestas, y 16 habrían inestabilizado el lazo si no estuvieran los resguardos. Además propone valores redondos, como Kp igual a 1: está adivinando.
> Revelar la función de transferencia no ayuda de forma consistente. Mejora la térmica y da la corrida más cercana de todo el experimento, que falla solo por Ms de 2,10. Pero ahí, en vez de bajar un poco la ganancia, sigue subiendo Kd y Ms empeora. Empeora el tercer orden. Mi lectura: el cuello de botella es el razonamiento del modelo, no la información que recibe.

### Diapositiva 25 · Robustez [15:15 – 15:55]
> Por último, la robustez. El óptimo numérico es el mejor en nominal pero queda justo en el límite de Ms, y con ganancia más 30 % y retardo extra, el tercer orden se vuelve inestable. El LLM hereda la fragilidad de Ziegler-Nichols en la térmica, pero en las otras dos plantas es estable en todos los escenarios. Las reglas son las más robustas, a costa de ser lentas. Cumplir en nominal no alcanza.

---

## Bloque 5 · Discusión y cierre (≈ 3 min)

### Diapositiva 26 · Parte 3 [15:55 – 16:00]
> Paso a la discusión.

### Diapositiva 27 · Literatura frente a resultado propio [16:00 – 16:50]
> Los trabajos publicados muestran éxitos con modelos grandes, con herramientas de cálculo y con realimentación estructurada. Mis resultados, con un modelo de 4 mil millones de parámetros, muestran 0 de 9 en la configuración principal y 0 de 36 contando las ablaciones.
> No creo que esto contradiga la literatura: muestra su condición. Lo que funciona es la combinación de un modelo grande, cálculo externo y realimentación. Con el mismo esquema, un modelo pequeño recita bien el conocimiento de manual, pero no lo aplica de forma confiable ni busca bien cuando las especificaciones están en conflicto.

### Diapositiva 28 · Respuesta a la pregunta [16:50 – 17:35]
> Respondo entonces la pregunta. Interpretación: parcialmente; acierta en el tercer orden y se equivoca de forma sistemática en la térmica. Desempeño: mejora a Ziegler-Nichols y queda cerca en dos corridas, pero no cumple, y no supera a un sintonizador por reglas simple. Confiabilidad: alta variabilidad, y los resguardos fueron indispensables: bloquearon todas las propuestas peligrosas, incluidas 16 que habrían inestabilizado el lazo.
> En resumen: como intérprete y explicador, sí; como optimizador autónomo, un LLM pequeño no alcanza.

### Diapositiva 29 · Limitaciones [17:35 – 18:10]
> Este trabajo tiene límites claros. Probé un solo modelo, con tres corridas por configuración y solo dos estilos de prompt. Todo es simulación lineal. Las especificaciones las elegí yo, y el "óptimo" es un óptimo local. Y los números de la literatura usan otros bancos de prueba, así que no son directamente comparables con los míos.

### Diapositiva 30 · Conclusiones y mejoras [18:10 – 18:50]
> Mis conclusiones: Ziegler-Nichols confirma lo que dice la literatura; un LLM pequeño da justificaciones convincentes pero no siempre correctas, y darle más información no lo arregla; un sistema de reglas simple es una referencia más exigente que Ziegler-Nichols, y cualquier trabajo con LLM debería compararse contra él; y desempeño y robustez compiten.
> Como mejoras, propongo repetir con modelos grandes, un esquema híbrido donde el LLM elige el objetivo y un optimizador hace la búsqueda numérica, e incluir la robustez dentro de la especificación.

### Diapositiva 31 · Uso de IA y reproducibilidad [18:50 – 19:15]
> Sobre el uso de IA: el LLM supervisor es el objeto de estudio, y además usé un asistente de IA como apoyo para programar, analizar y preparar las diapositivas. Verifiqué las referencias en sus fuentes y todos mis números salen de los archivos de resultados del repositorio, donde también están las instrucciones para reproducirlo.

### Diapositivas 32–33 · Bibliografía y cierre [19:15 – 19:30]
> Acá está la bibliografía. Muchas gracias.

---

## Notas para la grabación

- **Duración total estimada:** ≈ 19 min 30 s. Si las diapositivas *(acortable)* se dicen en una frase, baja a ≈ 17 min 45 s.
- **Antes de grabar:** revisar la diapositiva 9 (fila de Wen et al., 2026). Solo pude confirmar título, autores y revista; no pude leer el texto completo, así que la descripción se limita a lo que dice el título. Si tienes acceso al artículo, conviene agregar una frase sobre su hallazgo principal.
- **Diapositiva 10:** el resumen de AgenticControl dice 55 % de reducción frente a PIDTuner; la tabla del artículo da ≈ 41 % en el péndulo. Por eso la diapositiva menciona los dos números.
