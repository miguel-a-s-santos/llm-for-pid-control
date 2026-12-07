# Etapa 2: diseño del supervisor LLM

## Arquitectura

```text
[Planta G(s)] -> [Simulación PID] -> [Métricas y márgenes] -> [LLM supervisor]
      ^                                                            |
      +------ [Resguardos: límites, tasa de cambio, estabilidad] <-+
```

En cada iteración:

1. El simulador mide la respuesta del controlador actual: Mp, tr, ts, ess, IAE, ITAE, IAE ante perturbación, MG, MF y Ms.
2. El LLM recibe las especificaciones, los límites de seguridad y **todo el historial** de iteraciones, y responde con un JSON: diagnóstico, razonamiento, nuevas ganancias (Kp, Ki, Kd), efecto esperado y `done`.
3. Los resguardos revisan la propuesta antes de aplicarla:
   - cada ganancia queda dentro de [0, 5 × ganancia inicial];
   - ninguna ganancia cambia más de un factor 3 por iteración;
   - el lazo cerrado debe ser estable (polos con aproximación de Padé de orden 8);
   - se rechaza toda propuesta con Ms > 3.
4. Si la propuesta se rechaza, el controlador anterior sigue vigente y el motivo se devuelve al LLM en el siguiente mensaje.
5. El ciclo termina cuando se cumplen las especificaciones o se agota el número de iteraciones (10 por defecto). Se elige como mejor controlador el de menor violación relativa total y, a igualdad, menor IAE.

El LLM **nunca calcula métricas**: solo razona sobre los números que entrega el simulador. Es la separación entre cómputo numérico y razonamiento que proponen ControlAgent (Guo et al., 2024) y el sistema de agentes de Arif & Rahim (2025).

## Especificaciones

| Planta | Mp | ts (2 %) | ess | Ms |
| --- | --- | --- | --- | --- |
| `fopdt_thermal` | ≤ 10 % | ≤ 15 s | ≤ 0,02 | ≤ 2,0 |
| `sopdt_underdamped` | ≤ 10 % | ≤ 10 s | ≤ 0,02 | ≤ 2,0 |
| `third_order_lag` | ≤ 10 % | ≤ 8 s | ≤ 0,02 | ≤ 2,0 |

Ningún método clásico cumple todas a la vez. Las tres son alcanzables: una optimización numérica (Nelder-Mead) encontró ganancias que las cumplen con holgura (ts de 9,8 s, 5,9 s y 4,1 s).

## Variantes para los experimentos

- **Backends:** Claude (`anthropic`), OpenAI, Gemini y Ollama (`openai`, `gemini`, `ollama`), más un **sintonizador heurístico por reglas** (`heuristic`) sin LLM, que sirve como modo offline y como referencia de "sistema experto clásico".
- **Estilo de prompt:** `expert` (con conocimiento de sintonía PID y razonamiento paso a paso) frente a `minimal` (solo tarea, datos y formato).
- **Información de la planta:** caja negra (por defecto) frente a función de transferencia revelada (`--reveal-model`).
- **Repeticiones** (`--runs`) para medir la variabilidad entre ejecuciones.

## Resultado de la demostración offline (sintonizador heurístico, desde ZN-CL)

| Planta | Iteraciones hasta cumplir | Ganancias finales | Resultado |
| --- | --- | --- | --- |
| `fopdt_thermal` | 13 | Kp=2,58, Ki=0,197, Kd=4,03 | cumple |
| `sopdt_underdamped` | no cumple en 15 | Kp=0,635, Ki=0,348, Kd=0,436 | ts = 12,3 s > 10 s |
| `third_order_lag` | 6 | Kp=2,51, Ki=0,536, Kd=2,18 | cumple |

Las reglas fijas avanzan despacio y oscilan entre objetivos en conflicto (ts frente a Ms). La pregunta de la etapa 3 es si un LLM, que ve el historial completo, converge en menos iteraciones y con mejor resultado.
