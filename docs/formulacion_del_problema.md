# Formulación del Problema

**Asignatura:** Tópicos de Inteligencia Artificial · 2026  
**Modalidad:** Individual  
**Documento base:** [Guia_trabajo_final_TIA_2026_v1.docx.md](./Guia_trabajo_final_TIA_2026_v1.docx.md) · [project_notes.md](./project_notes.md)

---

## 1. Título Tentativo

**Supervisión y optimización del ajuste de controladores PID mediante Modelos de Lenguaje de Gran Escala (LLM): fundamentación, análisis crítico y validación en simulación**

---

## 2. Planteamiento del Problema y Motivación

El controlador Proporcional-Integral-Derivativo (PID) sigue siendo la estrategia de control en lazo cerrado más utilizada en sistemas industriales y procesos dinámicos debido a su simplicidad estructural, robustez y comprensibilidad física (Åström & Hägglund, 2006). Su ley de control combina la acción proporcional al error presente ($K_p$), la acción integral sobre el error acumulado ($K_i$) y la acción derivativa sobre la tasa de cambio del error ($K_d$):

$$u(t) = K_p \, e(t) + K_i \int_0^t e(\tau)\,d\tau + K_d \frac{de(t)}{dt}, \qquad e(t) = r(t) - y(t)$$

Sin embargo, el desempeño del lazo cerrado depende críticamente de la correcta sintonización de los parámetros $(K_p, K_i, K_d)$. Los métodos analíticos y heurísticos clásicos —como las reglas de Ziegler-Nichols en lazo abierto o cerrado y los criterios basados en índices integrales de error (IAE, ISE, ITAE)— presentan limitaciones prácticas bien documentadas: con frecuencia producen respuestas agresivas con alto sobreimpulso, requieren pruebas repetidas o modelos matemáticos precisos de la planta, y exigen criterio experto para equilibrar compromisos entre velocidad de respuesta, estabilidad y error en estado estacionario (Åström & Hägglund, 2006).

En paralelo, la literatura reciente (2024–2026) ha comenzado a explorar el uso de **Modelos de Lenguaje de Gran Escala (LLM)** y arquitecturas agénticas como herramientas de supervisión e ingeniería de control. Trabajos experimentales y marcos multi-agente muestran que un LLM, integrado en un lazo iterativo con herramientas de simulación y métricas cuantitativas, puede interpretar el comportamiento temporal de una planta, diagnosticar deficiencias (como oscilaciones excesivas o respuesta lenta) y proponer ajustes explicables sobre las ganancias del controlador (Arif & Rahim, 2025; Narimani & Emami, 2025; Guo et al., 2024). Al mismo tiempo, estudios empíricos advierten que los LLM carecen de garantías nativas de estabilidad, pueden exhibir no-determinismo entre ejecuciones, tienen dificultades en estimaciones numéricas exactas sin respaldo computacional y pueden sugerir ganancias excesivamente agresivas si no operan bajo restricciones de seguridad explícitas (Wen et al., 2026; Guo et al., 2024).

Por lo tanto, surge la necesidad de investigar de forma acotada, rigurosa y reproducible hasta qué punto un LLM puede actuar como **supervisor inteligente** del ajuste PID —no reemplazando al controlador clásico en el lazo de tiempo real, sino asistiendo el proceso iterativo de sintonización mediante la interpretación de métricas y la recomendación fundamentada de parámetros— y cuáles son sus ventajas y límites frente a un método de ajuste convencional.

---

## 3. Pregunta Central y Subpreguntas

### Pregunta central

> **¿En qué medida un modelo de lenguaje de gran escala (LLM) puede supervisar el proceso de ajuste de un controlador PID, identificando deficiencias en la respuesta temporal del sistema y proponiendo modificaciones en sus parámetros ($K_p$, $K_i$, $K_d$) para mejorar el desempeño del control frente a métodos convencionales?**

### Subpreguntas orientadoras

1. **Interpretación y razonamiento:** ¿Cómo traduce un LLM métricas cuantitativas de respuesta al escalón ($M_p$, $t_r$, $t_s$, $e_{ss}$, IAE, ITAE) en diagnósticos cualitativos y ajustes coherentes de $(K_p, K_i, K_d)$ mediante *prompt engineering* estructurado?
2. **Desempeño comparativo:** En un entorno de simulación controlado, ¿qué mejoras o compromisos alcanza la sintonización supervisada por LLM respecto a un método clásico de referencia (como Ziegler-Nichols)?
3. **Confiabilidad y límites:** ¿Qué riesgos operativos emergen (inestabilidad, variabilidad por no-determinismo, ganancias fuera de rango) y qué mecanismos de resguardo (*guardrails*) resultan indispensables para hacer viable la supervisión?

---

## 4. Objetivos

### Objetivo general

Analizar la capacidad, los aportes y las limitaciones de los Modelos de Lenguaje de Gran Escala (LLM) aplicados a la supervisión y optimización iterativa del ajuste de controladores PID, combinando una revisión crítica de la literatura reciente con una evaluación experimental acotada en simulación computacional en Python.

### Objetivos específicos

1. **Sintetizar el marco teórico y el estado del arte** sobre ajuste clásico de controladores PID (Åström & Hägglund, 2006) y enfoques recientes de supervisión/diseño de control basados en LLM (Wen et al., 2026; Arif & Rahim, 2025; Narimani & Emami, 2025; Guo et al., 2024).
2. **Implementar un entorno de simulación reproducible en Python** (`python-control`, `NumPy`, `SciPy`, `Matplotlib`) con plantas dinámicas de referencia y cálculo automatizado de métricas temporales e integrales.
3. **Diseñar e implementar un módulo supervisor basado en LLM** con *prompts* estructurados, historial iterativo de desempeño y restricciones de seguridad sobre el rango de ganancias y la estabilidad en lazo cerrado.
4. **Comparar cuantitativamente** el ajuste convencional (*baseline* de Ziegler-Nichols) frente a las recomendaciones iterativas del LLM en términos de desempeño transitorio, precisión en régimen permanente, convergencia y consistencia.
5. **Discutir críticamente la evidencia**, diferenciando explícitamente los resultados reportados en las fuentes bibliográficas de los obtenidos en la simulación propia, e identificando limitaciones y mejoras futuras.

---

## 5. Relación con la Materia (*Tópicos de Inteligencia Artificial · 2026*)

El trabajo integra directamente conceptos centrales de inteligencia artificial moderna con un problema clásico de ingeniería de control automático:

- **Técnicas de IA aplicadas:**
  - *Large Language Models (LLM)* aplicados a razonamiento técnico y toma de decisiones asistida.
  - *Prompt engineering* estructurado (contexto de planta, formato de salida estructurado, razonamiento paso a paso / *chain-of-thought* e historial iterativo en contexto).
  - *Arquitectura de supervisión en lazo cerrado (Agent-in-the-Loop)*: separación entre el cómputo numérico exacto (simulador) y el razonamiento heurístico/semántico (LLM), siguiendo el patrón documentado en *ControlAgent* (Guo et al., 2024) y en sistemas adaptativos de agentes duales (Arif & Rahim, 2025).
- **Dominio de aplicación (Control Automático):**
  - Control PID en lazo cerrado, respuesta al escalón de sistemas dinámicos lineales, estabilidad relativa y absoluta, y métricas estándar de desempeño temporal e integral.

---

## 6. Delimitación del Alcance y Metodología

De acuerdo con los lineamientos de la guía del trabajo final (duración máxima de un mes, foco en una aplicación y una o dos técnicas, y verificación rigurosa de fuentes), el alcance se delimita explícitamente de la siguiente manera:

1. **Aplicación única:** Sintonización supervisada de un controlador PID en simulación computacional para plantas dinámicas lineales de referencia (por ejemplo, sistemas de primer orden con retardo o segundo orden subamortiguado, análogos a procesos térmicos o de nivel de tanque). No se contempla implementación sobre hardware físico real.
2. **Técnicas acotadas (dos enfoques principales):**
   - **Referencia clásica (*baseline*):** Ajuste convencional mediante reglas de Ziegler-Nichols (curva de reacción / sensibilidad última).
   - **Enfoque de IA:** Supervisión iterativa mediante LLM usando *prompt engineering* estructurado con realimentación de métricas y validación numérica de estabilidad (sin *fine-tuning* ni entrenamiento de redes neuronales desde cero).
3. **Arquitectura de la prueba personal:**
   ```text
   [Planta G(s)] -> [Simulación PID] -> [Extracción de Métricas] -> [LLM Supervisor]
         ^                                                                  |
         +------- [Validación / Límites de Seguridad (Kp, Ki, Kd)] <--------+
   ```
4. **Criterios cuantitativos de evaluación:**
   - **Métricas transitorias y de régimen:** sobreimpulso porcentual ($M_p$), tiempo de subida ($t_r$), tiempo de establecimiento ($t_s$, banda del $\pm 2\%$) y error en estado estacionario ($e_{ss}$).
   - **Índices integrales de desempeño:** $\text{IAE} = \int_0^T |e(t)|\,dt$, $\text{ISE} = \int_0^T e(t)^2\,dt$ e $\text{ITAE} = \int_0^T t|e(t)|\,dt$.
   - **Métricas del proceso de supervisión:** número de iteraciones hasta cumplir especificaciones, tasa de propuestas estables y variabilidad entre ejecuciones.
5. **Integridad metodológica y uso de IA:**
   - En el análisis y en el videoinforme final se distinguirán explícitamente los resultados reportados por la literatura consultada (por ejemplo, la reducción del 55 % en error de seguimiento reportada por Narimani & Emami, 2025) de los resultados empíricos obtenidos en la simulación propia.
   - Se declarará de forma transparente el uso de herramientas de IA tanto en el desarrollo experimental como en la asistencia metodológica, verificando todas las afirmaciones técnicas y referencias bibliográficas.

---

## 7. Fuentes Centrales Seleccionadas

En cumplimiento de la guía (3 a 5 fuentes centrales con autoría identificable y al menos una publicación científica revisada por pares), se seleccionan las siguientes **5 fuentes centrales**:

1. **ÅSTRÖM, Karl J.; HÄGGLUND, Tore.** *Advanced PID Control*. Research Triangle Park, NC: ISA – The Instrumentation, Systems and Automation Society, 2006.  
   *Rol:* Marco teórico fundamental de controladores PID, métodos clásicos de sintonización (Ziegler-Nichols) y criterios de evaluación temporal e integral.

2. **WEN, He; ROBERTS, James; ZAIDI, Abdulhamid; McLEOD, Alister.** "An experiment of using a large language model to control a water tank system." *Computers & Chemical Engineering*, v. 211, 109656, 2026. DOI: https://doi.org/10.1016/j.compchemeng.2026.109656  
   *Rol:* Evidencia empírica en ingeniería de procesos sobre el uso directo de un LLM en un sistema de control de nivel, analizando viabilidad, interpretación de estados y riesgos operativos.

3. **ARIF, Tariq Mohammad; RAHIM, Md Adilur.** "Agentic AI for Real-Time Adaptive PID Control of a Servo Motor." *Actuators*, v. 14, n. 9, 459, 2025. DOI: https://doi.org/10.3390/act14090459  
   *Rol:* Referencia arquitectónica de supervisión mediante agentes (separación entre agente de monitoreo con métricas IAE/ISE y agente optimizador de $K_p, K_i, K_d$ bajo límites seguros).

4. **NARIMANI, Mohammad; EMAMI, Seyyed Ali.** "AgenticControl: An Automated Control Design Framework Using Large Language Models." *arXiv:2506.19160*, 2025.  
   *Rol:* Marco multi-agente estructurado mediante JSON con refinamiento iterativo tipo *actor-critic* y evaluación comparativa frente a sintonizadores clásicos/comerciales.

5. **GUO, Xingang; KEIVAN, Darioush; SYED, Usman; QIN, Lianhui; ZHANG, Huan; DULLERUD, Geir; SEILER, Peter; HU, Bin.** "ControlAgent: Automating Control System Design via Novel Integration of LLM Agents and Domain Expertise." *arXiv:2410.19811*, 2024.  
   *Rol:* Fundamenta la integración híbrida entre agentes LLM, historial de realimentación y un motor de cálculo numérico en Python para garantizar rigor matemático y verificación de estabilidad.

---

## 8. Plan de Trabajo Orientado a la Entrega Final

Dado el cronograma del curso (entrega de videoinforme y diapositivas hasta el viernes 11 de diciembre de 2026), el desarrollo se organiza en cuatro bloques compactos:

| Etapa | Actividades principales | Entregable / Salida |
| :--- | :--- | :--- |
| **1. Base teórica y diseño** | Consolidar síntesis de las 5 fuentes centrales y definir las plantas benchmark y métricas en Python. | `docs/formulacion_del_problema.md`, `docs/references.md` |
| **2. Simulación y *baseline*** | Implementar la planta (`src/pid/plant.py`), el controlador PID (`src/pid/controler.py`), cálculo de métricas y sintonización Ziegler-Nichols (`experiments/baseline_pid.py`), más pruebas unitarias (`tests/test_pid.py`). | Código base verificado y métricas *baseline* |
| **3. Supervisor LLM y pruebas** | Implementar diseño de *prompts* (`src/llm/prompts.py`) y supervisor con resguardos (`src/llm/supervisor.py`), ejecutar comparativas frente al *baseline* y registrar gráficos y resultados en `results/`. | Tablas comparativas y gráficos de respuesta temporal |
| **4. Síntesis y videoinforme** | Elaborar diapositivas en PDF (con bibliografía y atribución clara de fuentes vs. prueba propia), revisar código reproducible y grabar el videoinforme (15–20 min, máx. 30 min). | Diapositivas PDF, repositorio reproducible y videoinforme |
