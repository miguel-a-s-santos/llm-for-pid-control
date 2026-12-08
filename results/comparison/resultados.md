# Resultados de la comparación

## 1. Desempeño nominal del controlador final

| Planta | Método | Kp | Ki | Kd | Mp [%] | tr [s] | ts [s] | IAE | IAE pert. | Ms | MF [°] | σ(u) por ruido | Cumple | Ensayos |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fopdt_thermal | ZN lazo cerrado | 5.1 | 1.37 | 4.75 | 56.6 | 1.37 | 19 | 5.49 | 0.897 | 2.61 | 39.6 | 0.524 | no | 1 |
| fopdt_thermal | ZN curva de reacción | 6.01 | 1.5 | 6.01 | 65 | 1.2 | 19.7 | 5.35 | 0.793 | 4.08 | 39.2 | 0.621 | no | 1 |
| fopdt_thermal | Tyreus-Luyben | 3.86 | 0.236 | 4.57 | 0 | 5.92 | 13.7 | 4.23 | 4.22 | 2.33 | 75.4 | 0.402 | no | 1 |
| fopdt_thermal | Heurístico (reglas) | 1.95 | 0.135 | 4.03 | 0.0409 | 12.6 | 24.4 | 7.43 | 7.4 | 1.8 | 97.8 | 0.208 | no | 11 |
<<<<<<< HEAD
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 | 5.1 | 1.37 | 4.75 | 56.6 | 1.37 | 19 | 5.49 | 0.897 | 2.61 | 39.6 | 0.524 | no | 6 |
=======
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | 5.1 | 1.37 | 4.75 | 56.6 | 1.37 | 19 | 5.49 | 0.897 | 2.61 | 39.6 | 0.524 | no | 6 |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | 5.35 | 1.2 | 4.86 | 51.2 | 1.36 | 13.1 | 5.02 | 0.899 | 2.84 | 42.7 | 0.549 | no | 7 |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | 5.1 | 1.37 | 4.75 | 56.6 | 1.37 | 19 | 5.49 | 0.897 | 2.61 | 39.6 | 0.524 | no | 3 |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | 5.1 | 1.37 | 4.75 | 56.6 | 1.37 | 19 | 5.49 | 0.897 | 2.61 | 39.6 | 0.524 | no | 2 |
>>>>>>> origin/main
| fopdt_thermal | Óptimo numérico | 4.22 | 0.308 | 3.19 | 4.85 | 2.03 | 9.24 | 3.37 | 3.24 | 2 | 63.4 | 0.426 | sí | 700 |
| sopdt_underdamped | ZN lazo cerrado | 0.783 | 0.352 | 0.436 | 2.39 | 1.5 | 15.9 | 2.87 | 2.84 | 2.19 | 39.3 | 0.0767 | no | 1 |
| sopdt_underdamped | ZN curva de reacción | 1.9 | 1.02 | 0.893 | 67.9 | 0.72 | ∞ | 15.3 | 7.61 | 20.4 | 3.08 | 0.183 | no | 1 |
| sopdt_underdamped | Tyreus-Luyben | 0.594 | 0.0606 | 0.419 | 0 | 45.8 | ∞ | 15 | 14.9 | 1.64 | 65.9 | 0.0595 | no | 1 |
| sopdt_underdamped | Heurístico (reglas) | 0.65 | 0.343 | 0.436 | 0 | 1.77 | 15.5 | 2.91 | 2.91 | 1.86 | 52.9 | 0.0648 | no | 11 |
<<<<<<< HEAD
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 | 0.727 | 0.326 | 0.436 | 0 | 1.67 | 16.1 | 3.06 | 3.07 | 2.01 | 45.2 | 0.0717 | no | 11 |
=======
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | 0.727 | 0.326 | 0.436 | 0 | 1.67 | 16.1 | 3.06 | 3.07 | 2.01 | 45.2 | 0.0717 | no | 11 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | 0.783 | 0.352 | 0.436 | 2.39 | 1.5 | 15.9 | 2.87 | 2.84 | 2.19 | 39.3 | 0.0767 | no | 11 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | 0.783 | 0.352 | 0.436 | 2.39 | 1.5 | 15.9 | 2.87 | 2.84 | 2.19 | 39.3 | 0.0767 | no | 5 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | 0.783 | 0.352 | 0.436 | 2.39 | 1.5 | 15.9 | 2.87 | 2.84 | 2.19 | 39.3 | 0.0767 | no | 3 |
>>>>>>> origin/main
| sopdt_underdamped | Óptimo numérico | 0.628 | 0.554 | 0.868 | 5.1 | 1.54 | 5.84 | 1.94 | 1.82 | 2 | 49.1 | 0.0658 | sí | 644 |
| third_order_lag | ZN lazo cerrado | 4.8 | 2.65 | 2.18 | 52.8 | 0.935 | 9.68 | 2.22 | 0.46 | 2.24 | 29.4 | 0.46 | no | 1 |
| third_order_lag | ZN curva de reacción | 5.5 | 3.42 | 2.22 | 65.2 | 0.847 | 13.3 | 2.77 | 0.48 | 2.92 | 21.5 | 0.519 | no | 1 |
| third_order_lag | Tyreus-Luyben | 3.64 | 0.456 | 2.09 | 0.885 | 1.48 | 16.9 | 2.18 | 2.17 | 1.57 | 53.5 | 0.359 | no | 1 |
| third_order_lag | Heurístico (reglas) | 2.51 | 0.536 | 2.18 | 0 | 2.22 | 5.81 | 1.86 | 1.87 | 1.4 | 70.9 | 0.256 | sí | 7 |
<<<<<<< HEAD
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 | 3.66 | 2.02 | 3.61 | 23.1 | 1.24 | 7.63 | 2.14 | 0.585 | 1.65 | 52.2 | 0.378 | no | 11 |
=======
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | 3.66 | 2.02 | 3.61 | 23.1 | 1.24 | 7.63 | 2.14 | 0.585 | 1.65 | 52.2 | 0.378 | no | 11 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | 3.36 | 1.85 | 2.61 | 30.4 | 1.22 | 6.85 | 2.09 | 0.606 | 1.56 | 51.7 | 0.341 | no | 11 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | 4.8 | 2.65 | 2.18 | 52.8 | 0.935 | 9.68 | 2.22 | 0.46 | 2.24 | 29.4 | 0.46 | no | 7 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | 4.8 | 2.65 | 2.18 | 52.8 | 0.935 | 9.68 | 2.22 | 0.46 | 2.24 | 29.4 | 0.46 | no | 8 |
>>>>>>> origin/main
| third_order_lag | Óptimo numérico | 6.36 | 0.886 | 4.53 | 3.41 | 1.08 | 4.11 | 1.19 | 1.12 | 2 | 37.1 | 0.64 | sí | 582 |


## 2. Estadísticas de supervisión

| Planta | Método | Corridas | Tasa de éxito | Iter. hasta cumplir (media) | Iter. (desv.) | Llamadas | Rechazadas | Recortadas | Violación final | IAE final | IAE (desv.) | CV de Kp | Tokens | Latencia [s] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fopdt_thermal | Heurístico (reglas) | 1 | 0 | — | — | 10 | 0 | 0 | 0.625 | 7.43 | — | — | 0 | 0 |
<<<<<<< HEAD
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 | 3 | 0 | — | — | 10 | 4.67 | 0 | 5.24 | 5.49 | 0 | 0 | 3.44e+04 | 189 |
| sopdt_underdamped | Heurístico (reglas) | 1 | 0 | — | — | 10 | 0 | 0 | 0.545 | 2.91 | — | — | 0 | 0 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 | 3 | 0 | — | — | 10 | 0 | 0 | 0.461 | 2.89 | 0.507 | 0.019 | 38080 | 181 |
| third_order_lag | Heurístico (reglas) | 1 | 1 | 6 | — | 6 | 0 | 0 | 0 | 1.86 | — | — | 0 | 0 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 | 3 | 0 | — | — | 10 | 0 | 0 | 1.14 | 2.1 | 0.356 | 0.193 | 40430 | 214 |
=======
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | 3 | 0 | — | — | 10 | 4.67 | 0 | 5.24 | 5.49 | 0 | 0 | 3.44e+04 | 189 |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | 3 | 0 | — | — | 10 | 3.67 | 0 | 4.17 | 5.54 | 0.543 | 0.27 | 3.71e+04 | 202 |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | 3 | 0 | — | — | 10 | 8.33 | 0.333 | 3.94 | 5.47 | 0.046 | 0.322 | 24633 | 149 |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | 3 | 0 | — | — | 10 | 8.67 | 0 | 5.24 | 5.49 | 0 | 0 | 2.38e+04 | 150 |
| sopdt_underdamped | Heurístico (reglas) | 1 | 0 | — | — | 10 | 0 | 0 | 0.545 | 2.91 | — | — | 0 | 0 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | 3 | 0 | — | — | 10 | 0 | 0 | 0.461 | 2.89 | 0.507 | 0.019 | 38080 | 181 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | 3 | 0 | — | — | 10 | 0.333 | 0 | 0.473 | 2.6 | 0.477 | 0.0121 | 37547 | 189 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | 3 | 0 | — | — | 10 | 6 | 0 | 0.686 | 2.87 | 0 | 0 | 2.45e+04 | 141 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | 3 | 0 | — | — | 10 | 8.33 | 0 | 0.58 | 2.55 | 0.554 | 0.146 | 2.41e+04 | 142 |
| third_order_lag | Heurístico (reglas) | 1 | 1 | 6 | — | 6 | 0 | 0 | 0 | 1.86 | — | — | 0 | 0 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | 3 | 0 | — | — | 10 | 0 | 0 | 1.14 | 2.1 | 0.356 | 0.193 | 40430 | 214 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | 3 | 0 | — | — | 10 | 0 | 0 | 1.8 | 2.38 | 0.255 | 0.214 | 37674 | 192 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | 3 | 0 | — | — | 10 | 4.33 | 0 | 3.79 | 2.22 | 0.00191 | 0.102 | 28691 | 158 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | 3 | 0 | — | — | 10 | 3.33 | 0 | 3.75 | 2.17 | 0.0882 | 0.0803 | 3e+04 | 158 |
>>>>>>> origin/main


## 3. Robustez ante errores de modelado

| Planta | Método | Escenario | Estable | Mp [%] | ts [s] | IAE | Cumple |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fopdt_thermal | ZN lazo cerrado | Nominal | sí | 56.6 | 19 | 5.49 | no |
| fopdt_thermal | ZN lazo cerrado | Ganancia +30 % | sí | 82.9 | 25.2 | 6 | no |
| fopdt_thermal | ZN lazo cerrado | Retardo +1 s | sí | 137 | 70.1 | 20.3 | no |
| fopdt_thermal | ZN lazo cerrado | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| fopdt_thermal | ZN curva de reacción | Nominal | sí | 65 | 19.7 | 5.35 | no |
| fopdt_thermal | ZN curva de reacción | Ganancia +30 % | sí | 97.9 | ∞ | 31.4 | no |
| fopdt_thermal | ZN curva de reacción | Retardo +1 s | sí | 153 | ∞ | 59.2 | no |
| fopdt_thermal | ZN curva de reacción | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| fopdt_thermal | Tyreus-Luyben | Nominal | sí | 0 | 13.7 | 4.23 | no |
| fopdt_thermal | Tyreus-Luyben | Ganancia +30 % | sí | 9.28 | 20.1 | 3.96 | no |
| fopdt_thermal | Tyreus-Luyben | Retardo +1 s | sí | 22.9 | 21.4 | 5.79 | no |
| fopdt_thermal | Tyreus-Luyben | Ganancia +30 % y retardo | sí | 51.7 | 68.6 | 11.4 | no |
| fopdt_thermal | Heurístico (reglas) | Nominal | sí | 0.0409 | 24.4 | 7.43 | no |
| fopdt_thermal | Heurístico (reglas) | Ganancia +30 % | sí | 0.893 | 17.5 | 6.14 | no |
| fopdt_thermal | Heurístico (reglas) | Retardo +1 s | sí | 0.231 | 21.3 | 7.53 | no |
| fopdt_thermal | Heurístico (reglas) | Ganancia +30 % y retardo | sí | 2.11 | 22.3 | 6.39 | no |
<<<<<<< HEAD
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 | Nominal | sí | 56.6 | 19 | 5.49 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 | Ganancia +30 % | sí | 82.9 | 25.2 | 6 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 | Retardo +1 s | sí | 137 | 70.1 | 20.3 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
=======
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Nominal | sí | 56.6 | 19 | 5.49 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Ganancia +30 % | sí | 82.9 | 25.2 | 6 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Retardo +1 s | sí | 137 | 70.1 | 20.3 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Nominal | sí | 51.2 | 13.1 | 5.02 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Ganancia +30 % | sí | 78.7 | 33.2 | 6.74 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Retardo +1 s | sí | 126 | 75 | 18.8 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Nominal | sí | 56.6 | 19 | 5.49 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Ganancia +30 % | sí | 82.9 | 25.2 | 6 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Retardo +1 s | sí | 137 | 70.1 | 20.3 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Nominal | sí | 56.6 | 19 | 5.49 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Ganancia +30 % | sí | 82.9 | 25.2 | 6 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Retardo +1 s | sí | 137 | 70.1 | 20.3 | no |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
>>>>>>> origin/main
| fopdt_thermal | Óptimo numérico | Nominal | sí | 4.85 | 9.24 | 3.37 | sí |
| fopdt_thermal | Óptimo numérico | Ganancia +30 % | sí | 24.4 | 12.2 | 3.82 | no |
| fopdt_thermal | Óptimo numérico | Retardo +1 s | sí | 43.2 | 28.4 | 6.83 | no |
| fopdt_thermal | Óptimo numérico | Ganancia +30 % y retardo | sí | 74.9 | 77.2 | 14.4 | no |
| sopdt_underdamped | ZN lazo cerrado | Nominal | sí | 2.39 | 15.9 | 2.87 | no |
| sopdt_underdamped | ZN lazo cerrado | Ganancia +30 % | sí | 16 | 14.7 | 2.8 | no |
| sopdt_underdamped | ZN lazo cerrado | Retardo +0.25 s | sí | 16.8 | 30.6 | 4.52 | no |
| sopdt_underdamped | ZN lazo cerrado | Ganancia +30 % y retardo | sí | 38.9 | ∞ | 8.92 | no |
| sopdt_underdamped | ZN curva de reacción | Nominal | sí | 67.9 | ∞ | 15.3 | no |
| sopdt_underdamped | ZN curva de reacción | Ganancia +30 % | no | — | ∞ | ∞ | no |
| sopdt_underdamped | ZN curva de reacción | Retardo +0.25 s | no | — | ∞ | ∞ | no |
| sopdt_underdamped | ZN curva de reacción | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| sopdt_underdamped | Tyreus-Luyben | Nominal | sí | 0 | ∞ | 15 | no |
| sopdt_underdamped | Tyreus-Luyben | Ganancia +30 % | sí | 0 | ∞ | 11.9 | no |
| sopdt_underdamped | Tyreus-Luyben | Retardo +0.25 s | sí | 0 | ∞ | 15 | no |
| sopdt_underdamped | Tyreus-Luyben | Ganancia +30 % y retardo | sí | 0 | ∞ | 11.9 | no |
| sopdt_underdamped | Heurístico (reglas) | Nominal | sí | 0 | 15.5 | 2.91 | no |
| sopdt_underdamped | Heurístico (reglas) | Ganancia +30 % | sí | 9.23 | 14.5 | 2.49 | no |
| sopdt_underdamped | Heurístico (reglas) | Retardo +0.25 s | sí | 8.42 | 21.4 | 3.52 | no |
| sopdt_underdamped | Heurístico (reglas) | Ganancia +30 % y retardo | sí | 26.1 | 31.5 | 4.57 | no |
<<<<<<< HEAD
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 | Nominal | sí | 0 | 16.1 | 3.06 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 | Ganancia +30 % | sí | 10.3 | 14.8 | 2.64 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 | Retardo +0.25 s | sí | 10.5 | 25.7 | 3.92 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 | Ganancia +30 % y retardo | sí | 28.5 | 44.5 | 5.97 | no |
=======
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Nominal | sí | 0 | 16.1 | 3.06 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Ganancia +30 % | sí | 10.3 | 14.8 | 2.64 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Retardo +0.25 s | sí | 10.5 | 25.7 | 3.92 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Ganancia +30 % y retardo | sí | 28.5 | 44.5 | 5.97 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Nominal | sí | 2.39 | 15.9 | 2.87 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Ganancia +30 % | sí | 16 | 14.7 | 2.8 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Retardo +0.25 s | sí | 16.8 | 30.6 | 4.52 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Ganancia +30 % y retardo | sí | 38.9 | ∞ | 8.92 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Nominal | sí | 2.39 | 15.9 | 2.87 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Ganancia +30 % | sí | 16 | 14.7 | 2.8 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Retardo +0.25 s | sí | 16.8 | 30.6 | 4.52 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Ganancia +30 % y retardo | sí | 38.9 | ∞ | 8.92 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Nominal | sí | 2.39 | 15.9 | 2.87 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Ganancia +30 % | sí | 16 | 14.7 | 2.8 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Retardo +0.25 s | sí | 16.8 | 30.6 | 4.52 | no |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Ganancia +30 % y retardo | sí | 38.9 | ∞ | 8.92 | no |
>>>>>>> origin/main
| sopdt_underdamped | Óptimo numérico | Nominal | sí | 5.1 | 5.84 | 1.94 | sí |
| sopdt_underdamped | Óptimo numérico | Ganancia +30 % | sí | 12.7 | 7.14 | 1.87 | no |
| sopdt_underdamped | Óptimo numérico | Retardo +0.25 s | sí | 20.2 | 14.3 | 2.76 | no |
| sopdt_underdamped | Óptimo numérico | Ganancia +30 % y retardo | sí | 35.9 | 31.9 | 4.17 | no |
| third_order_lag | ZN lazo cerrado | Nominal | sí | 52.8 | 9.68 | 2.22 | no |
| third_order_lag | ZN lazo cerrado | Ganancia +30 % | sí | 56.5 | 10.2 | 2.13 | no |
| third_order_lag | ZN lazo cerrado | Retardo +0.3 s | sí | 99.2 | ∞ | 11.5 | no |
| third_order_lag | ZN lazo cerrado | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| third_order_lag | ZN curva de reacción | Nominal | sí | 65.2 | 13.3 | 2.77 | no |
| third_order_lag | ZN curva de reacción | Ganancia +30 % | sí | 69 | 14.8 | 2.76 | no |
| third_order_lag | ZN curva de reacción | Retardo +0.3 s | no | — | ∞ | ∞ | no |
| third_order_lag | ZN curva de reacción | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| third_order_lag | Tyreus-Luyben | Nominal | sí | 0.885 | 16.9 | 2.18 | no |
| third_order_lag | Tyreus-Luyben | Ganancia +30 % | sí | 6.13 | 12.2 | 1.76 | no |
| third_order_lag | Tyreus-Luyben | Retardo +0.3 s | sí | 20.7 | 17.8 | 2.66 | no |
| third_order_lag | Tyreus-Luyben | Ganancia +30 % y retardo | sí | 33.5 | 19.8 | 3.04 | no |
| third_order_lag | Heurístico (reglas) | Nominal | sí | 0 | 5.81 | 1.86 | sí |
| third_order_lag | Heurístico (reglas) | Ganancia +30 % | sí | 1.67 | 4.33 | 1.64 | sí |
| third_order_lag | Heurístico (reglas) | Retardo +0.3 s | sí | 3.73 | 6.16 | 1.98 | no |
| third_order_lag | Heurístico (reglas) | Ganancia +30 % y retardo | sí | 12.4 | 10.8 | 2.01 | no |
<<<<<<< HEAD
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 | Nominal | sí | 23.1 | 7.63 | 2.14 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 | Ganancia +30 % | sí | 21.1 | 7.4 | 1.98 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 | Retardo +0.3 s | sí | 46.5 | 12.1 | 2.66 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 | Ganancia +30 % y retardo | sí | 54.8 | 28.1 | 3.71 | no |
=======
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Nominal | sí | 23.1 | 7.63 | 2.14 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Ganancia +30 % | sí | 21.1 | 7.4 | 1.98 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Retardo +0.3 s | sí | 46.5 | 12.1 | 2.66 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [caja negra] | Ganancia +30 % y retardo | sí | 54.8 | 28.1 | 3.71 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Nominal | sí | 30.4 | 6.85 | 2.09 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Ganancia +30 % | sí | 31.3 | 6.69 | 1.93 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Retardo +0.3 s | sí | 56.2 | 10.3 | 2.67 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [expert] [modelo] | Ganancia +30 % y retardo | sí | 65.9 | 16.1 | 3.11 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Nominal | sí | 52.8 | 9.68 | 2.22 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Ganancia +30 % | sí | 56.5 | 10.2 | 2.13 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Retardo +0.3 s | sí | 99.2 | ∞ | 11.5 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [caja negra] | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Nominal | sí | 52.8 | 9.68 | 2.22 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Ganancia +30 % | sí | 56.5 | 10.2 | 2.13 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Retardo +0.3 s | sí | 99.2 | ∞ | 11.5 | no |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 [minimal] [modelo] | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
>>>>>>> origin/main
| third_order_lag | Óptimo numérico | Nominal | sí | 3.41 | 4.11 | 1.19 | sí |
| third_order_lag | Óptimo numérico | Ganancia +30 % | sí | 5.05 | 6.82 | 1.19 | no |
| third_order_lag | Óptimo numérico | Retardo +0.3 s | sí | 45.9 | ∞ | 10.3 | no |
| third_order_lag | Óptimo numérico | Ganancia +30 % y retardo | no | — | ∞ | ∞ | no |
