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
