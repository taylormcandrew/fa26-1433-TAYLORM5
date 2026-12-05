# Paper

`paper.qmd` is the paper source; `references.bib` holds its references. `bash run.sh` (from the
project folder) builds `paper.pdf` after the analysis.

The paper contains no typed results. Every number, table and figure is read from the analysis
output when the PDF is built:

| In `paper.qmd` | Reads | Written by |
|---|---|---|
| `\stat{name}` | `output/stats/name.txt` | `code/paper_results.py` |
| `\tbl{name}{Title}` | `output/tables/name.tex` | `code/paper_results.py` |
| `\fig{name}{Title}` | `output/figures/name.pdf` | `code/summary_stats.py`, `code/estimate.py` |

To build only the paper from existing output: `cd paper && quarto render paper.qmd`.
