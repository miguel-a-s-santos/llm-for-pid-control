# Presentación (etapa 4)

- `slides.pdf`: diapositivas finales (33, 16:9).
- `slides.html` + `style.css`: fuente de las diapositivas. Las figuras están en `figs/` (copiadas de `results/`).
- `guion_video.md`: guion del videoinforme con tiempos por diapositiva (≈ 19 min).

Regenerar el PDF (requiere Node y Playwright con Chromium):

```
node presentation/render.js
```

Todos los números de las diapositivas marcadas «Resultado propio» vienen de `results/comparison/`
(corrida con Qwen3-4B-Instruct-2507 en LM Studio) y de su análisis en `docs/resultados_llm_qwen3.md`.
