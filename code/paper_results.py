r"""paper_results.py: every number and table the paper quotes, saved where the paper reads them.

The paper (paper/paper.qmd) never contains typed results. It reads:
  \stat{name}   output/stats/<name>.txt     one formatted number per file
  \tbl{name}    output/tables/<name>.tex    a LaTeX tabular (title and notes are in the paper)
  \fig{name}    output/figures/<name>.pdf   saved by the script that draws the figure

Everything here is read from files the analysis already saved, so run.sh runs this after
estimate.py, summary_stats.py and the validation scripts:
  output/tables/did_results.csv, table1_sample.csv, table2_by_group.csv, event_study_cycle.csv,
  calendar_validation_montana_state.csv; validation/output/table4_calendar_validation.csv;
  data/derived/visits_clean.csv (for the share of exact school matches)
"""
import re

import pandas as pd

import config

STATS = config.OUTPUT / "stats"
VAL = config.ROOT / "validation" / "output"
STATS.mkdir(parents=True, exist_ok=True)
WORDS = {0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
         7: "seven", 8: "eight", 9: "nine", 10: "ten"}


def stat(name, value):
    """Save one number as text; the paper inserts it with \\stat{name}."""
    (STATS / f"{name}.txt").write_text(str(value))


def tex(text):
    """Escape the characters LaTeX treats as commands."""
    return str(text).replace("\\", r"\textbackslash{}").replace("&", r"\&").replace(
        "%", r"\%").replace("_", r"\_").replace("#", r"\#").replace("$", r"\$").replace(
        ">", r"\textgreater{}").replace("<", r"\textless{}")


def tabular(df, name, align):
    """Save a DataFrame as a booktabs tabular, scaled to the text width if it is wide."""
    head = " & ".join(tex(c) for c in df.columns) + r" \\"
    body = "\n".join(" & ".join(tex(v) for v in row) + r" \\" for row in df.astype(str).values)
    table = (f"\\begin{{tabular}}{{{align}}}\n\\toprule\n{head}\n\\midrule\n{body}\n"
             f"\\bottomrule\n\\end{{tabular}}")
    if len(df.columns) > 6:                                   # wide tables: shrink to fit
        table = f"\\resizebox{{\\textwidth}}{{!}}{{%\n{table}}}"
    (config.TABLES / f"{name}.tex").write_text(table + "\n")


def decimals(df, cols=None, d=3):
    """Write decimal cells with d decimals (0.24 -> "0.240"); leave counts and text alone."""
    df = df.copy()
    for c in cols or df.columns:
        df[c] = [f"{float(v):.{d}f}" if re.fullmatch(r"[+-]?\d*\.\d+", str(v)) else v
                 for v in df[c]]
    return df


pct = lambda x, d=1: f"{100 * x:.{d}f}"                       # 0.0319 -> "3.2"
signed = lambda x, d=3: f"{x:+.{d}f}"                         # 0.009 -> "+0.009"

# ---- Sample (Table 1, from summary_stats.py) ----------------------------------------------
t1 = pd.read_csv(config.TABLES / "table1_sample.csv")
records = t1["Source"].eq("Records request")
stat("n-univ", len(t1))
stat("n-treated", int(t1["Group"].eq("Treatment").sum()))
stat("n-control", int(t1["Group"].eq("Control").sum()))
stat("n-records-univ", int(records.sum()))
stat("n-calendar-univ", int((~records).sum()))
n_visits, n_matched = t1["School visits"].sum(), t1["Matched"].sum()
stat("n-visits", f"{n_visits:,}")
stat("n-matched", f"{n_matched:,}")
stat("match-rate-pct", pct(n_matched / n_visits))
stat("unmatched-pct", pct(1 - n_matched / n_visits, 0))
stat("records-matched-share-pct", pct(t1.loc[records, "Matched"].sum() / n_matched, 0))
stat("max-matched-n", f"{t1['Matched'].max():,}")
stat("min-matched-n", f"{t1['Matched'].min():,}")
stat("max-match-rate-pct", pct(t1["Match rate"].max(), 0))
stat("min-match-rate-pct", pct(t1["Match rate"].min(), 0))
stat("min-baseline", f"{t1['URM share before'].min():.2f}")
stat("max-baseline", f"{t1['URM share before'].max():.2f}")
t1_out = decimals(decimals(t1, ["Match rate"], 2),
                  ["URM share before", "URM share after", "After / before"])
tabular(t1_out, "table1-sample", "lllllrrrrrr")

# Share of matched visits found by exact matching (rules 1-3 in the paper: an NCES ID in the
# record, or an exact standardized name within ZIP, city/state, or state)
v = pd.read_csv(config.VISITS_CLEAN, usecols=["univ_id", "eligible", "matched", "match_method"],
                dtype={"match_method": str}, low_memory=False)
names = config.load_universities().set_index("name")["univ_id"]
in_sample = v["univ_id"].isin(names.reindex(t1["University"]).dropna())
m = v[in_sample & v["eligible"].astype(bool) & v["matched"].astype(bool)]
exact = m["match_method"].isin(["nces_id_in_file", "name_zip", "name_city_state", "name_state"])
stat("exact-match-pct", pct(exact.mean(), 0))

# ---- Before vs after by group (Table 2) -----------------------------------------------------
t2 = pd.read_csv(config.TABLES / "table2_by_group.csv", dtype=str).fillna("")
t2 = t2.rename(columns={t2.columns[0]: ""})
val = lambda row, col: float(t2.iloc[row][col])
stat("treat-urm-before", t2.iloc[2]["Before SFFA"])
stat("treat-urm-after", t2.iloc[2]["After SFFA"])
stat("control-urm-before", t2.iloc[6]["Before SFFA"])
stat("control-urm-after", t2.iloc[6]["After SFFA"])
stat("treat-index-after-pct", f"{100 * val(1, 'After SFFA'):.3g}")       # 0.997 -> "99.7"
stat("control-index-after-pct", f"{100 * val(5, 'After SFFA'):.3g}")     # 1.020 -> "102"
stat("raw-did", signed(val(1, "Change") - val(5, "Change")))
tabular(decimals(t2), "table2-by-group", "lrrr")

# ---- Calendar validation (Table 3) ----------------------------------------------------------
mt = pd.read_csv(config.TABLES / "calendar_validation_montana_state.csv")
allrow = mt[mt["cycle"] == "All"].iloc[0]
stat("msu-recall-pct", pct(allrow["recall"], 0))
stat("msu-calendar-visits", int(allrow["calendar_visits"]))
stat("msu-recall-by-cycle", "; ".join(f"{r.cycle}: {pct(r.recall, 0)}\\%"
                                      for r in mt[mt["cycle"] != "All"].itertuples()))
t3 = pd.read_csv(VAL / "table4_calendar_validation.csv", dtype=str).fillna("")
t3[["Observations", "Linked to a high school"]] = t3[["Observations", "Linked to a high school"]].apply(
    lambda c: c.str.replace(r"\.0$", "", regex=True))
tabular(decimals(t3), "table3-validation", "llrrrrr")

# ---- Event study (Figure 4) -----------------------------------------------------------------
es = pd.read_csv(config.TABLES / "event_study_cycle.csv")
stat("es-pre-coef", f"{es.loc[es['period'] < config.EVENT_STUDY_REF_CYCLE, 'coef'].iloc[0]:.2f}")

# ---- Difference-in-differences (Table 4) ----------------------------------------------------
r = pd.read_csv(config.TABLES / "did_results.csv")
row = lambda label: r[r["spec"].str.contains(label, regex=False)].iloc[0]
main = row("(1) Main")
lo, hi = main["coef"] - 1.96 * main["se"], main["coef"] + 1.96 * main["se"]
stat("main-coef", f"{main['coef']:.3f}")
stat("main-pct", pct(abs(main["coef"])))                     # reported as a decline
stat("main-se", f"{main['se']:.3f}")
stat("main-p-cluster", f"{main['p_cluster']:.3f}")
stat("main-p-wild", f"{main['p_wild']:.3f}")
stat("main-ci-low", signed(lo))
stat("main-ci-high", signed(hi))
stat("main-ci-low-pct", f"{100 * lo:+.1f}".replace("+", ""))
stat("main-ci-high-pct", f"{100 * hi:+.1f}")
stat("n-state-clusters", int(row("Clustered by state")["n_states"]))

# Counts across all specifications (the three threshold rows of (3) count separately)
sig = r["p_wild"] < 0.10
stat("n-specs", len(r))
stat("n-specs-negative", int((r["coef"] < 0).sum()))
stat("n-specs-sig10", int(sig.sum()))
stat("n-specs-sig10-word", WORDS.get(int(sig.sum()), int(sig.sum())))

for t in [40, 50, 60]:
    stat(f"y{t}-pp", f"{100 * row(f'URM > {t}%')['coef']:.1f}")
stat("y60-pp-abs", f"{100 * abs(row('URM > 60%')['coef']):.1f}")
stat("y60-p-wild", f"{row('URM > 60%')['p_wild']:.3f}")
stat("drop2023-coef", f"{row('Drop 2023-24')['coef']:.3f}")
stat("drop2023-p-wild", f"{row('Drop 2023-24')['p_wild']:.3f}")
stat("complete-pct", pct(abs(row('Complete records')['coef'])))
stat("complete-p-wild", f"{row('Complete records')['p_wild']:.3f}")
stat("fairs-coef", f"{row('school-hosted fairs')['coef']:.3f}")
stat("fairs-p-cluster", f"{row('school-hosted fairs')['p_cluster']:.3f}")
stat("unweighted-coef", f"{row('(2) Unweighted')['coef']:.3f}")
stat("unweighted-p-cluster", f"{row('(2) Unweighted')['p_cluster']:.3f}")

stars = lambda p: "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""
t4 = pd.DataFrame({"Specification": r["spec"],
                   "Estimate": [f"{b:+.3f}{stars(p)}" for b, p in zip(r["coef"], r["p_wild"])],
                   "SE": r["se"].map("({:.3f})".format),
                   "p, clustered": r["p_cluster"].map("{:.3f}".format),
                   "p, wild bootstrap": r["p_wild"].map("{:.3f}".format),
                   "Universities": r["n_univ"], "University-cycles": r["N"]})
tabular(t4, "table4-did", "lrrrrrr")

print(f"Saved {len(list(STATS.glob('*.txt')))} numbers to output/stats/ and 4 tables to "
      "output/tables/table*.tex")
