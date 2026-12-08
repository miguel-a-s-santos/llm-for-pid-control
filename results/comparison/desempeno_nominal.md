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
