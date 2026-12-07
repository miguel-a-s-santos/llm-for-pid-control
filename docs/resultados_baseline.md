# Resultados de la etapa 1: línea base clásica

Reproducir con `python experiments/baseline_pid.py` (tablas y figuras en `results/baseline/`).

## Datos de sintonización

| Planta | Ku | Tu [s] | Curva de reacción (K, L, T) |
| --- | --- | --- | --- |
| `fopdt_thermal` | 8.50 | 7.44 | 1.00, 2.00, 10.0 |
| `sopdt_underdamped` | 1.31 | 4.45 | 1.00, 0.94, 1.49 |
| `third_order_lag` | 8.00 | 3.63 | 1.00, 0.81, 3.70 |

## Métricas (escalón unitario de referencia y perturbación de carga unitaria)

| Planta | Método | Kp | Ki | Kd | Mp [%] | tr [s] | ts [s] | ess | IAE | ITAE | IAE pert. | MG | MF [°] | Ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fopdt_thermal | ZN-CL | 5.10 | 1.37 | 4.75 | 56.6 | 1.37 | 19.0 | 0 | 5.49 | 24.7 | 0.90 | 1.63 | 39.6 | 2.61 |
| fopdt_thermal | ZN-OL | 6.01 | 1.50 | 6.01 | 65.0 | 1.20 | 19.7 | 0 | 5.35 | 24.8 | 0.79 | 1.33 | 39.2 | 4.08 |
| fopdt_thermal | TL | 3.86 | 0.236 | 4.57 | 0 | 5.92 | 13.7 | 0 | 4.23 | 17.0 | 4.22 | 1.76 | 75.4 | 2.33 |
| sopdt_underdamped | ZN-CL | 0.783 | 0.352 | 0.436 | 2.4 | 1.50 | 15.9 | 0 | 2.87 | 10.3 | 2.84 | 3.12 | 39.3 | 2.19 |
| sopdt_underdamped | ZN-OL | 1.90 | 1.02 | 0.893 | 67.9 | 0.72 | ∞ | 0.029 | 15.3 | 333 | 7.61 | 1.13 | 3.1 | 20.4 |
| sopdt_underdamped | TL | 0.594 | 0.061 | 0.419 | 0 | 45.8 | ∞ | 0.063 | 15.0 | 280 | 14.9 | 4.04 | 65.9 | 1.64 |
| third_order_lag | ZN-CL | 4.80 | 2.65 | 2.18 | 52.8 | 0.94 | 9.7 | 0 | 2.22 | 5.2 | 0.46 | 9.05 | 29.4 | 2.24 |
| third_order_lag | ZN-OL | 5.50 | 3.42 | 2.22 | 65.2 | 0.85 | 13.3 | 0 | 2.77 | 9.2 | 0.48 | 7.18 | 21.5 | 2.92 |
| third_order_lag | TL | 3.64 | 0.456 | 2.09 | 0.9 | 1.48 | 16.9 | 0.002 | 2.18 | 10.5 | 2.17 | 11.6 | 53.5 | 1.57 |

MG = margen de ganancia (absoluto), MF = margen de fase, Ms = sensibilidad máxima. Todos los lazos son estables (polos con Padé de orden 8).

## Observaciones para la discusión

1. **Ziegler-Nichols es agresivo**, como reporta la literatura (Åström & Hägglund, 2006): sobreimpulsos de 53 a 68 % y Ms > 2 en casi todos los casos. Rechaza bien las perturbaciones, pero con poca robustez.
2. **La curva de reacción falla en la planta subamortiguada:** el modelo de primer orden con retardo no representa la dinámica oscilatoria, y el lazo queda casi en el límite de estabilidad (MF ≈ 3°, Ms ≈ 20) y no se establece en 60 s.
3. **Tyreus-Luyben es robusto pero lento:** elimina el sobreimpulso, pero en la planta subamortiguada tarda más de 45 s en subir y la perturbación se rechaza 5 veces peor que con ZN.
4. Ningún método clásico ofrece un buen compromiso en las tres plantas. Ese es el espacio que debe explorar el supervisor LLM en la etapa 2: partir de ZN y ajustar de forma iterativa hacia especificaciones (por ejemplo Mp < 10 %, ts mínimo, Ms < 2).
