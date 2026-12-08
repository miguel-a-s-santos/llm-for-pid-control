| Planta | Método | Corridas | Tasa de éxito | Iter. hasta cumplir (media) | Iter. (desv.) | Llamadas | Rechazadas | Recortadas | Violación final | IAE final | IAE (desv.) | CV de Kp | Tokens | Latencia [s] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fopdt_thermal | Heurístico (reglas) | 1 | 0 | — | — | 10 | 0 | 0 | 0.625 | 7.43 | — | — | 0 | 0 |
| fopdt_thermal | LLM lmstudio:qwen/qwen3-4b-2507 | 3 | 0 | — | — | 10 | 4.67 | 0 | 5.24 | 5.49 | 0 | 0 | 3.44e+04 | 189 |
| sopdt_underdamped | Heurístico (reglas) | 1 | 0 | — | — | 10 | 0 | 0 | 0.545 | 2.91 | — | — | 0 | 0 |
| sopdt_underdamped | LLM lmstudio:qwen/qwen3-4b-2507 | 3 | 0 | — | — | 10 | 0 | 0 | 0.461 | 2.89 | 0.507 | 0.019 | 38080 | 181 |
| third_order_lag | Heurístico (reglas) | 1 | 1 | 6 | — | 6 | 0 | 0 | 0 | 1.86 | — | — | 0 | 0 |
| third_order_lag | LLM lmstudio:qwen/qwen3-4b-2507 | 3 | 0 | — | — | 10 | 0 | 0 | 1.14 | 2.1 | 0.356 | 0.193 | 40430 | 214 |
