"""validate_calendar.py: how well an advertised calendar stands in for a university's records.

Montana State is in the sample through its records request, and Professor Cohen's package also
has the trip itineraries it posted online (328 dated events, 2021-2025). Comparing the two shows
how far the 9 calendar-only universities can be trusted.

The calendar covers only the trips that were posted (one counselor, a few days, one region),
so the comparison is made only on the days AND in the states that the calendar covers:
a recorded visit outside every posted trip says nothing about the calendar.

The calendar's events go through the same cleaning (standardize.py) and school matching
(build_panel.py) as the records. Then, for school visits in that window, it reports by cycle:

  records_visits     visits in the records
  calendar_visits    visits on the calendar
  recall             share of record visits that are also on the calendar (same school, same day)
  urm_records        mean URM share of the matched schools in the records
  urm_calendar       the same, from the calendar
  y50_records/_calendar   share of matched visits to schools over 50% URM

For the paper, recall need not be high: what matters is that urm_calendar is close to
urm_records, i.e. the visits a calendar misses are not systematically higher- or lower-URM.

It also writes Table 3 of the paper: Montana State's comparison in the same form as CU
Boulder's (validation/compare_cu_map.py), with both universities in one table.

Run from the project folder after ./run.sh and validation/compare_cu_map.py:
    python3 code/validate_calendar.py
Writes output/tables/calendar_validation_montana_state.csv (by cycle) and
       validation/output/table4_calendar_validation.csv and .html (both universities)
"""
import pandas as pd

import build_panel
import config
from standardize import standardize_one

UNIV, UNITID = "montana_state", "180461"           # our id, and its id in the package
PACKAGE_EVENTS = config.RAW / "college-recruitment-data" / "data" / "events.csv"
OUT = config.TABLES / f"calendar_validation_{UNIV}.csv"

# 1. The calendar's events, in the columns standardize.py reads (as scraper/export.py does)
ev = pd.read_csv(PACKAGE_EVENTS, dtype=str).fillna("")
ev = ev[(ev["unitid"] == UNITID) & (ev["first_year_candidate"] == "1")]   # not virtual
cal_file = config.INTERMEDIATE / f"{UNIV}_calendar.csv"
pd.DataFrame({"date": ev["event_date"], "title": ev["title"],
              "city": ev["destination_city"], "state": ev["destination_state"],
              "event_type": ev["event_type"].map({"school_visit": "School Visit",
                                                  "college_fair": "College Fair"}).fillna("")}
             ).to_csv(cal_file, index=False)

# 2. Clean and match it exactly like the records
config.VISITS_DIR = config.INTERMEDIATE                       # read the file written above
config.UNMATCHED = config.OUTPUT / f"calendar_unmatched_{UNIV}.csv"   # keep the main list intact
cal = standardize_one(UNIV, {"file": cal_file.name, "date": "date", "date_format": "%Y-%m-%d",
                             "title": "title", "city": "city", "state": "state",
                             "event_type": "event_type"})
cal = build_panel.add_timing(cal)
cal["eligible"] = cal["category"].isin(config.ELIGIBLE_CATEGORIES)
cal["eligible_alt"] = cal["category"].isin(config.ALT_ELIGIBLE_CATEGORIES)
cal = build_panel.match_schools(cal, pd.read_csv(config.UNIVERSITIES))
cal = cal[cal["eligible"]].copy()

rec = pd.read_csv(config.VISITS_CLEAN, dtype={"nces_id": str}, low_memory=False)
rec = rec[(rec["univ_id"] == UNIV) & rec["eligible"]].copy()
for d in (cal, rec):
    d["day"] = pd.to_datetime(d["date"]).dt.date.astype(str)

# 3. Keep only the days and states that a posted trip covers
window = set(zip(cal["day"], cal["state"]))
rec = rec[[w in window for w in zip(rec["day"], rec["state"])]]

# A visit is "the same" if it is on the same day at the same school (by NCES id when
# matched, otherwise by the cleaned school name)
def key(d):
    school = d["nces_id"].fillna("name:" + d["school_name"].fillna("").str.lower()
                                 .str.replace(r"\W", "", regex=True))
    return d["day"] + "|" + school


rec["found"] = key(rec).isin(set(key(cal)))
T = config.URM_THRESHOLD
rows = []
for c in sorted(set(cal["cycle"]) | set(rec["cycle"])):
    r, k = rec[rec["cycle"] == c], cal[cal["cycle"] == c]
    rm, km = r["urm_share"].dropna(), k["urm_share"].dropna()
    rows.append({"cycle": f"{c}-{str(c + 1)[-2:]}", "records_visits": len(r),
                 "calendar_visits": len(k), "recall": r["found"].mean(),
                 "urm_records": rm.mean(), "urm_calendar": km.mean(),
                 "y50_records": (rm > T).mean(), "y50_calendar": (km > T).mean()})
out = pd.DataFrame(rows)
r_all, k_all = rec["urm_share"].dropna(), cal["urm_share"].dropna()
out.loc[len(out)] = {"cycle": "All", "records_visits": len(rec), "calendar_visits": len(cal),
                     "recall": rec["found"].mean(), "urm_records": r_all.mean(),
                     "urm_calendar": k_all.mean(), "y50_records": (r_all > T).mean(),
                     "y50_calendar": (k_all > T).mean()}
out.to_csv(OUT, index=False)
print(f"\n{UNIV}: records vs advertised calendar, on the days and in the states the calendar covers")
print(out.round(3).to_string(index=False))
print(f"\nCalendar visits not in the records: {(~key(cal).isin(set(key(rec)))).sum()} of {len(cal)}")
print(f"Saved {OUT.relative_to(config.ROOT)}")

# ---- Table 3: Montana State in the same form as CU Boulder's map comparison ----------------
VAL = config.ROOT / "validation" / "output"


def row(univ, label, urm, n_all):
    urm = urm.dropna()
    return {"University": univ, "Source": label, "Observations": n_all,
            "Linked to a high school": len(urm), "Mean URM share": round(urm.mean(), 3),
            "Median URM share": round(urm.median(), 3), "Share to >50% URM": round((urm > T).mean(), 3)}


def gap(a, b, f=lambda x: x):
    """Difference in means (b - a) with a 95% confidence interval: mean +/- 1.96 x SE
    (same formula as compare_cu_map.py)."""
    a, b = f(a.dropna()).astype(float), f(b.dropna()).astype(float)
    d = b.mean() - a.mean()
    se = (a.var() / len(a) + b.var() / len(b)) ** 0.5
    return f"{d:+.3f} [{d - 1.96 * se:+.3f}, {d + 1.96 * se:+.3f}]"


ms = "Montana State"
mt = pd.DataFrame([row(ms, "Records request: school visits", rec["urm_share"], len(rec)),
                   row(ms, "Public calendar: posted trip itineraries", cal["urm_share"], len(cal)),
                   {"University": ms, "Source": "Difference (calendar minus records), 95% CI",
                    "Mean URM share": gap(rec["urm_share"], cal["urm_share"]),
                    "Share to >50% URM": gap(rec["urm_share"], cal["urm_share"], lambda x: x > T)}])
cu_file = VAL / "validation_cu_map.csv"                         # made by compare_cu_map.py
cu = pd.read_csv(cu_file, dtype=str).fillna("") if cu_file.exists() else pd.DataFrame()
if len(cu):
    cu.insert(0, "University", "CU Boulder")
    cu["Source"] = cu["Source"].str.replace("event pins", "event map pins")
table = pd.concat([cu, mt.astype(str).replace("nan", "")], ignore_index=True)
for c in ["Observations", "Linked to a high school"]:            # 613.0 -> 613
    table[c] = table[c].str.replace(r"\.0$", "", regex=True)

recall = {c: rec.loc[rec["cycle"] == c, "found"].mean() for c in sorted(rec["cycle"].unique())}
note = ("Notes: Records = school visits in the university's records request; calendar = the events "
        "the university advertised in archived copies of its public calendar. CU Boulder (before "
        "SFFA): calendar map pins are linked to the nearest NCES "
        "high school within 1 km, and records are restricted to the months the saved copies cover. "
        f"Montana State: posted itineraries from Professor Cohen's data package, {len(cal)} school "
        f"visits in cycles {', '.join(f'{c}-{str(c + 1)[-2:]}' for c in sorted(cal['cycle'].unique()))}; "
        "records are restricted to the days and states those itineraries cover, and both sources "
        "are matched to NCES schools by the same procedure. The calendar lists "
        f"{rec['found'].mean():.0%} of these recorded visits (same school, same day; "
        + ", ".join(f"{c}-{str(c + 1)[-2:]}: {x:.0%}" for c, x in recall.items())
        + f"), and {(~key(cal).isin(set(key(rec)))).sum()} of its {len(cal)} visits are not in the "
        "records. Confidence intervals: difference in means +/- 1.96 standard errors; the two "
        "sources share many schools, so they are not independent samples and the intervals are "
        "approximate.")
VAL.mkdir(parents=True, exist_ok=True)
table.to_csv(VAL / "table4_calendar_validation.csv", index=False)
style = ("body{font-family:Georgia,serif;max-width:1100px;margin:2em auto}"
         "table{border-collapse:collapse;font-size:14px}th,td{padding:4px 10px;"
         "border-bottom:1px solid #ccc;text-align:right}th:nth-child(-n+2),td:nth-child(-n+2)"
         "{text-align:left}th{border-bottom:2px solid #000}p{font-size:12px;color:#444}")
(VAL / "table4_calendar_validation.html").write_text(
    f"<html><head><meta charset='utf-8'><style>{style}</style></head><body>"
    f"<h3>Table 3. Public calendars vs. records requests</h3>"
    f"{table.to_html(index=False, na_rep='')}<p>{note}</p></body></html>", encoding="utf-8")
print("\nTable 3\n" + table.to_string(index=False) + "\n\n" + note)
if not len(cu):
    print("(CU Boulder rows missing: run python3 validation/compare_cu_map.py first)")
print("Saved validation/output/table4_calendar_validation.csv and .html")
