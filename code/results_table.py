"""results_table.py: Table 5 of the paper, the difference-in-differences results, formatted like
the summary tables (title, table, notes), ready to copy into Google Docs.

Reads output/tables/did_results.csv (written by estimate.py) and writes
output/tables/results_table.html. Open it in a browser, select the table and its notes, copy,
and paste into Google Docs.

Run from the project folder after ./run.sh:   python3 code/results_table.py
"""
import pandas as pd

import config

r = pd.read_csv(config.TABLES / "did_results.csv")
stars = lambda p: "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""
t = pd.DataFrame({
    "Specification": r["spec"],
    "Estimate (β)": [f"{b:+.3f}{stars(p)}" for b, p in zip(r["coef"], r["p_wild"])],
    "Standard error": r["se"].map("({:.3f})".format),
    "p, clustered": r["p_cluster"].round(3),
    "p, wild bootstrap": r["p_wild"].round(3),
    "Universities": r["n_univ"],
    "University-cycles": r["N"],
})

main = r.iloc[0]
note = (f"Notes: Each row is a separate difference-in-differences regression of the outcome on "
        f"Post × Treatment with university and recruitment-cycle fixed effects, weighted by "
        f"matched high school visits (except (2), unweighted), recruitment cycles {config.FIRST_CYCLE}-{str(config.FIRST_CYCLE + 1)[-2:]} "
        f"to {config.LAST_CYCLE}-{str(config.LAST_CYCLE + 1)[-2:]}. Treatment = universities that "
        f"considered race in admissions before SFFA; control = universities under a state or "
        f"institutional ban. Main outcome: mean URM share of visited high schools divided by the "
        f"university's own pre-SFFA mean. Rows (3) use the share of matched visits to high schools "
        f"whose URM share exceeds 40, 50 or 60 percent instead; (8) also counts fairs hosted at a "
        f"single high school. Standard errors are clustered by university, except (11), clustered "
        f"by state ({int(r['n_states'].iloc[-1])} clusters). Wild bootstrap p-values use the wild "
        f"cluster bootstrap with Webb six-point weights. Stars follow the wild bootstrap p-value: "
        f"* p < 0.10, ** p < 0.05, *** p < 0.01. Main estimate's 95% confidence interval: "
        f"[{main['coef'] - 1.96 * main['se']:+.3f}, {main['coef'] + 1.96 * main['se']:+.3f}].")

style = ("body{font-family:Georgia,serif;max-width:1100px;margin:2em auto}"
         "table{border-collapse:collapse;margin:.5em 0;font-size:13px}"
         "th,td{padding:4px 8px;border-bottom:1px solid #ccc;text-align:right}"
         "th:first-child,td:first-child{text-align:left}th{border-bottom:2px solid #000}"
         "p.note{font-size:12px;color:#444;max-width:1000px}")
(config.TABLES / "results_table.html").write_text(
    f"<html><head><meta charset='utf-8'><style>{style}</style></head><body>"
    f"<h3>Table 5. Effect of SFFA on the URM share of visited high schools</h3>"
    f"{t.to_html(index=False)}<p class='note'>{note}</p></body></html>", encoding="utf-8")
print(t.to_string(index=False) + "\n\n" + note)
print("\nSaved output/tables/results_table.html")
