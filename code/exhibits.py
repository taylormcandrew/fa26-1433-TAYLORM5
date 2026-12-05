"""exhibits.py: every table and figure of the paper, numbered in the order the paper cites
them, each in the same format: a bold title above ("Table 1. ..."), the table or figure, and
"Notes: ..." underneath.

    Table 1   Sample by university                    (summary_stats.py)
    Table 2   URM composition before vs after, by group (summary_stats.py)
    Figure 1  Matched visits by university            (summary_stats.py)
    Figure 2  Pre-SFFA baseline by university         (summary_stats.py)
    Figure 3  URM share of visited schools, before vs after (summary_stats.py)
    Table 3   Public calendars vs records requests    (validate_calendar.py)
    Figure 4  Event study                             (estimate.py)
    Table 4   Difference-in-differences results       (estimate.py)

It only reads what those scripts saved, so run them first (see the run order below). Writes:
  output/exhibits/exhibits.html    all eight, in order. Open in a browser; copy a table (title
                                   to notes) and paste into Google Docs.
  output/exhibits/figure_1.png ... the figures under the names the paper uses: insert each in
                                   Google Docs (Insert > Image > Upload) and paste its title
                                   above and notes below from exhibits.html.

Run from the project folder:
    ./run.sh
    python3 code/summary_stats.py
    python3 validation/compare_cu_map.py
    python3 code/validate_calendar.py
    python3 code/exhibits.py
"""
import base64
import shutil

import pandas as pd

import config

OUT = config.OUTPUT / "exhibits"
VAL = config.ROOT / "validation" / "output"
first, last, post = config.FIRST_CYCLE, config.LAST_CYCLE, config.FIRST_POST_CYCLE
lab = lambda c: f"{c}–{str(c + 1)[-2:]}"                        # 2021 -> "2021–22"
SPAN = f"recruitment cycles {lab(first)} to {lab(last)} (August–July)"
URM = ("URM share = share of a school's students who are Black, Hispanic, American Indian/"
       "Alaska Native, or Native Hawaiian/Pacific Islander (NCES Common Core of Data and Private "
       "School Survey)")
exhibits = []                                                    # (kind, number, title, body, notes)


def table(number, title, df, notes):
    exhibits.append(("Table", number, title, df.to_html(index=False, na_rep="", border=0), notes))


def figure(number, title, png, notes):
    shutil.copy(config.FIGURES / png, OUT / f"figure_{number}.png")   # name used in the paper
    data = base64.b64encode((config.FIGURES / png).read_bytes()).decode()
    exhibits.append(("Figure", number, title, f"<img src='data:image/png;base64,{data}'>", notes))


OUT.mkdir(parents=True, exist_ok=True)

# ---- Table 1 and Table 2 (from summary_stats.py) ------------------------------------------
t1 = pd.read_csv(config.TABLES / "table1_sample.csv")
table(1, "Sample by university", t1,
      f"Universities with matched high school visits both before and after SFFA, {SPAN}, "
      f"labeled by start year (2021 = 2021–22). School visits exclude fairs, regional and virtual "
      f"events. Matched = linked to a high school in NCES data. {URM}; averaged over matched "
      f"visits. After / before = the main outcome after SFFA (each university's pre-SFFA value is 1).")

t2 = pd.read_csv(config.TABLES / "table2_by_group.csv").fillna("")
t2 = t2.rename(columns={t2.columns[0]: ""})                       # the label column has no header
change = lambda i: float(t2.iloc[i, 3])
dd = change(1) - change(5)                                       # main outcome: treatment - control
table(2, "URM composition of visited high schools, before and after SFFA", t2,
      f"Matched school visits, {SPAN}; before SFFA = {lab(first)} and {lab(post - 1)}. The main "
      f"outcome divides each visited school's URM share by the visiting university's pre-SFFA mean, "
      f"so it is 1 before SFFA by construction. Raw difference in differences in the main outcome: "
      f"{dd:+.3f}. Visit-weighted averages that do not account for which universities are observed "
      f"in each cycle; the regression does, through university and cycle fixed effects.")

# ---- Figures 1-3 (from summary_stats.py) --------------------------------------------------
figure(1, "Matched high school visits by university", "visits_by_university.png",
       f"Bars show each university's matched high school visits before SFFA ({lab(first)} and "
       f"{lab(post - 1)}, light) and after ({lab(post)} to {lab(last)}, dark); blue = treatment, "
       f"orange = control. * = data from an archived public calendar; all others from records "
       f"requests. Log scale.")
figure(2, "Pre-SFFA baseline by university", "hist_urm_baseline.png",
       f"Each university's mean URM share of the high schools it visited before SFFA, the "
       f"denominator of the main outcome; blue = treatment, orange = control. {URM}.")
figure(3, "URM share of visited high schools, before and after SFFA", "hist_urm_visits.png",
       f"Distribution of the URM share of each matched visit's high school, by group, before SFFA "
       f"(grey) and after (dark). Bars are shares of the group's matched visits in each period, so "
       f"periods with different numbers of cycles are comparable. Dashed lines mark period means.")

# ---- Table 3 (from validate_calendar.py) ---------------------------------------------------
t3 = pd.read_csv(VAL / "table4_calendar_validation.csv", dtype=str).fillna("")
mt = pd.read_csv(config.TABLES / "calendar_validation_montana_state.csv")
by_cycle = "; ".join(f"{r.cycle}: {r.recall:.0%}" for r in mt[mt["cycle"] != "All"].itertuples())
allrow = mt[mt["cycle"] == "All"].iloc[0]
table(3, "Public calendars vs. records requests", t3,
      f"Records = school visits in the university's records request; calendar = the events the "
      f"university advertised in archived copies of its public calendar. CU Boulder (before SFFA): "
      f"calendar map pins are linked to the nearest NCES high school within 1 km, and records are "
      f"restricted to the months the saved copies cover. Montana State: posted trip itineraries "
      f"({int(allrow['calendar_visits'])} school visits); records are restricted to the days and "
      f"states those itineraries cover, and both sources are matched to NCES schools by the same "
      f"procedure. The calendar lists {allrow['recall']:.0%} of these recorded visits (same school, "
      f"same day; {by_cycle}). Confidence intervals: difference in means ± 1.96 standard errors; the "
      f"two sources share many schools, so the intervals are approximate.")

# ---- Figure 4 and Table 4 (from estimate.py) -----------------------------------------------
figure(4, "Event study: difference between treatment and control universities by recruitment cycle",
       "event_study_cycle.png",
       f"Coefficients on cycle × treatment interactions from a regression with university and cycle "
       f"fixed effects, weighted by matched visits; {lab(config.EVENT_STUDY_REF_CYCLE)} is the "
       f"reference cycle. Outcome: URM share of visited high schools relative to the university's "
       f"pre-SFFA mean. Bars are 95% confidence intervals clustered by university. The dashed line "
       f"marks the SFFA decision (June 2023).")

r = pd.read_csv(config.TABLES / "did_results.csv")
stars = lambda p: "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""
t4 = pd.DataFrame({"Specification": r["spec"],
                   "Estimate (β)": [f"{b:+.3f}{stars(p)}" for b, p in zip(r["coef"], r["p_wild"])],
                   "Standard error": r["se"].map("({:.3f})".format),
                   "p, clustered": r["p_cluster"].round(3), "p, wild bootstrap": r["p_wild"].round(3),
                   "Universities": r["n_univ"], "University-cycles": r["N"]})
main = r.iloc[0]
table(4, "Effect of SFFA on the URM share of visited high schools", t4,
      f"Each row is a separate difference-in-differences regression of the outcome on Post × "
      f"Treatment with university and recruitment-cycle fixed effects, weighted by matched high "
      f"school visits (except (2), unweighted), {SPAN}. Treatment = universities that considered "
      f"race in admissions before SFFA; control = universities under a state or institutional ban. "
      f"Main outcome: mean URM share of visited high schools divided by the university's own "
      f"pre-SFFA mean. Rows (3) use the share of matched visits to high schools whose URM share "
      f"exceeds 40, 50 or 60 percent instead; (8) also counts fairs hosted at a single high school. "
      f"Standard errors are clustered by university, except (11), clustered by state "
      f"({int(r['n_states'].iloc[-1])} clusters). Wild bootstrap p-values use the wild cluster "
      f"bootstrap with Webb six-point weights; stars follow them: * p < 0.10, ** p < 0.05, "
      f"*** p < 0.01. Main estimate's 95% confidence interval: [{main['coef'] - 1.96 * main['se']:+.3f}, "
      f"{main['coef'] + 1.96 * main['se']:+.3f}].")

# ---- One page, the same format for every exhibit, in the paper's order ---------------------
order = ["Table 1", "Table 2", "Figure 1", "Figure 2", "Figure 3", "Table 3", "Figure 4", "Table 4"]
exhibits.sort(key=lambda e: order.index(f"{e[0]} {e[1]}"))
style = ("body{font-family:Georgia,'Times New Roman',serif;max-width:1000px;margin:2em auto;color:#1f2328}"
         "section{margin-bottom:3em}h3{font-size:15px;margin:0 0 .5em}"
         "table{border-collapse:collapse;font-size:12px;width:100%}"
         "th,td{padding:3px 8px;text-align:right;border-bottom:1px solid #ccc}"
         "th{border-top:2px solid #000;border-bottom:1px solid #000}"
         "tr:last-child td{border-bottom:2px solid #000}"
         "th:first-child,td:first-child{text-align:left}img{max-width:100%;width:720px}"
         "p.note{font-size:11px;color:#444;margin:.5em 0 0}")
body = "".join(f"<section><h3>{k} {n}. {title}</h3>{content}<p class='note'>Notes: {notes}</p></section>"
               for k, n, title, content, notes in exhibits)
(OUT / "exhibits.html").write_text(
    f"<html><head><meta charset='utf-8'><title>Exhibits</title><style>{style}</style></head>"
    f"<body>{body}</body></html>", encoding="utf-8")
for k, n, title, _, _ in exhibits:
    print(f"{k} {n}. {title}")
print(f"\nSaved {(OUT / 'exhibits.html').relative_to(config.ROOT)} and figure_1.png to figure_4.png")
