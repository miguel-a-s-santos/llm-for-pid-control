# Presentation

| File | Contents |
| --- | --- |
| `slides.tex` | Beamer source (Madrid theme, 16:9, Spanish) |
| `references.bib` | Bibliography (BibTeX, `plainnat` style) |
| `slides.pdf` | Compiled slides (31 pages) |
| `guion_video.md` | Video script with what to say on each slide and timings (about 19 min) |
| `figs/` | Figures used in the slides, copied from `results/` |

Each slide title carries a tag: **LITERATURA** (results reported by the sources), **RESULTADO PROPIO**
(our own simulation) or **MÉTODO** (design decisions), as the course guidelines require.

## Building the PDF

Requires a TeX distribution with Beamer, `natbib`, `booktabs`, `tabularx`, TikZ and Spanish `babel`
(TeX Live: `texlive-latex-recommended texlive-latex-extra texlive-lang-spanish`; MiKTeX installs
missing packages on demand).

```bash
cd presentation
latexmk -pdf slides.tex          # or: pdflatex slides; bibtex slides; pdflatex slides; pdflatex slides
```

To update a figure after re-running an experiment, copy it from `results/comparison/` or
`results/comparison/analisis_llm/` into `figs/` with the same name and rebuild.
