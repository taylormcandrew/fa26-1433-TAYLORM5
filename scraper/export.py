"""export.py: hand the event data to the regression code, for every university at once.

Three sources of advertised recruiting events are combined:
  1. our own scraper:            scraper/output/events.csv   (made by harvest.py)
  2. Professor Cohen's package:  data/raw/college-recruitment-data/data/events.csv
  3. extra_sites.py (five non-Slate schedules): scraper/output/extra_events.csv
A university found in both gets the events of both, with identical events (same date and
same title) kept once.

Then:
  * Only universities with events both before SFFA (2021-22 or 2022-23 cycle) and after it
    (2023-24 to 2025-26) are exported: the others can't help a before/after comparison.
  * One file per university is written to data/derived/visits/<univ>_scraped.csv
    (code/config.py picks these up automatically); old files of universities that no
    longer qualify are deleted. Nothing in data/raw is changed.
  * Every exported university must already have a row in data/raw/universities.csv
    (a hand-built input). If one is missing, the script stops and prints the row to add.
    Treatment vs control is decided in code/config.py, not here.

Runs offline from saved files (no downloads), so run.sh calls it on every run.
"""
import re
import sys
from pathlib import Path

import pandas as pd

SCRAPER = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRAPER.parent / "code"))         # share the regression's settings
import config                                            # noqa: E402

RAW = SCRAPER.parent / "data" / "raw"
VISITS = config.PREPPED_VISITS                           # where the regression looks for files
PACKAGE = RAW / "college-recruitment-data"               # Professor Cohen's data package
INCLUDE_ONLINE = False   # virtual visits don't send a recruiter to the school: left out
# Our calendars give no event type. A title that is a school's name ("Centennial High
# School") is a school visit; standardize.py still recognizes fairs from their titles first.
SCHOOL = re.compile(r"high school|\bhs\b|\bhigh\b|academy|school|prep\b|preparatory|"
                    r"collegiate|secondary", re.I)

# The control-group rules (BAN_STATES, INSTITUTION_BANS) live in code/config.py.
# Package colleges whose collected pages cover different territories in different years, so
# their before/after counts aren't comparable (see SAMPLE_NOTES.md in the package).
EXCLUDE = {"ipeds_180461": "Montana State: regional itineraries differ across years",
           "ipeds_196024": "SUNY Delhi: pre and post schedules cover different staff/regions",
           "cu_boulder": "CU Boulder comes from the records request, never from scraping",
           "cincinnati": "Cincinnati comes from the records request (uc_cincinnati)",
           "ucdavis": "UC Davis comes from the records request (uc_davis)"}
# Package ids of universities our own scraper also covers -> our ids, so they are merged.
SAME_UNIVERSITY = {"ipeds_139959": "uga", "ipeds_110635": "berkeley", "ipeds_142285": "uidaho",
                   "ipeds_170976": "umich", "ipeds_199193": "ncsu", "ipeds_201885": "cincinnati"}

STATES = {"Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
          "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC",
          "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL",
          "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
          "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI",
          "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
          "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
          "New Mexico": "NM", "New York": "NY", "North Carolina": "NC", "North Dakota": "ND",
          "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
          "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN",
          "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
          "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY"}


def city_state(location, group):
    """'Roswell, GA' -> 'Roswell, GA'. If the location is only a venue name, use the state
    from the group heading ('United States—Georgia' -> ', GA'); the school is then matched
    by name within that state."""
    m = re.search(r"^(.*?), ([A-Z]{2})\b", str(location))
    if m:
        return f"{m.group(1)}, {m.group(2)}"
    state = next((abbr for name, abbr in STATES.items() if str(group).endswith(name)), "")
    return f", {state}" if state else ""


def scraped_events():
    """Our scraper's events, in the export format."""
    ev = pd.read_csv(SCRAPER / "output" / "events.csv", dtype=str).fillna("")
    if not INCLUDE_ONLINE:
        ev = ev[ev["group"] != "Online"]
    return pd.DataFrame({
        "univ_id": ev["univ_id"], "date": ev["date"], "title": ev["title"],
        "city_state": [city_state(l, g) for l, g in zip(ev["location"], ev["group"])],
        "zip": "",                              # the pages don't show ZIP codes
        "event_type": ["School Visit" if SCHOOL.search(t) else "" for t in ev["title"]],
        "source": "own scraper"})


def extra_events():
    """Events from extra_sites.py (five universities with non-Slate schedules): school
    visits and college fairs only; virtual, on-campus and general events are left out."""
    path = SCRAPER / "output" / "extra_events.csv"
    if not path.exists():
        return pd.DataFrame()
    ev = pd.read_csv(path, dtype=str).fillna("")
    ev = ev[(ev["excluded"] == "") & ~ev["status"].str.contains("cancel|postpon", case=False)]
    return pd.DataFrame({
        "univ_id": ev["univ_id"], "date": ev["date"], "title": ev["title"],
        "city_state": [f"{c}, {s}" if c and s else (f", {s}" if s else "")
                       for c, s in zip(ev["city"], ev["state"])],
        "zip": "", "event_type": ev["event_type"], "source": "extra sites"})


def package_events():
    """Professor Cohen's events: school visits and college fairs that aren't virtual
    (his `first_year_candidate == 1`), in the export format."""
    if not (PACKAGE / "data" / "events.csv").exists():
        print(f"(No package found at {PACKAGE}; using our scraper only.)")
        return pd.DataFrame()
    ev = pd.read_csv(PACKAGE / "data" / "events.csv", dtype=str).fillna("")
    ev = ev[ev["first_year_candidate"] == "1"]
    city = ev["destination_city"].str.strip()
    state = ev["destination_state"].str.strip()
    return pd.DataFrame({
        "univ_id": ("ipeds_" + ev["unitid"]).replace(SAME_UNIVERSITY),
        "date": ev["event_date"], "title": ev["title"],
        "city_state": [f"{c}, {s}" if c and s else (f", {s}" if s else "")
                       for c, s in zip(city, state)],
        "zip": ev["postal_code"].str[:5],
        # His labels, worded so standardize.py reads them ("visit" -> hs_visit)
        "event_type": ev["event_type"].map({"school_visit": "School Visit",
                                            "college_fair": "College Fair"}).fillna(""),
        "source": "professor package"})


def names():
    """univ_id -> (name, state), from the package's colleges.csv and our calendars.csv."""
    out = {}
    if (PACKAGE / "data" / "colleges.csv").exists():
        for r in pd.read_csv(PACKAGE / "data" / "colleges.csv", dtype=str).itertuples():
            out[SAME_UNIVERSITY.get(r.univ_id, r.univ_id)] = (r.university, r.institution_state)
    for r in pd.read_csv(SCRAPER / "calendars.csv", dtype=str).itertuples():
        out[r.univ_id] = (r.name, r.state)
    if (SCRAPER / "output" / "extra_events.csv").exists():
        extra = pd.read_csv(SCRAPER / "output" / "extra_events.csv", dtype=str)
        for r in extra.drop_duplicates("univ_id").itertuples():
            out[r.univ_id] = (r.university, r.univ_state)
    return out


if __name__ == "__main__":
    events = pd.concat([scraped_events(), extra_events(), package_events()], ignore_index=True)
    events = events[~events["univ_id"].isin(EXCLUDE)]
    # The same event found by both sources (same university, date and title) is kept once.
    key = events["title"].str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
    events = events[~pd.DataFrame({"u": events["univ_id"], "d": events["date"], "k": key})
                    .duplicated()]

    # Keep universities seen both before and after SFFA. Cycle = start year of Aug-Jul.
    d = pd.to_datetime(events["date"])
    cycle = d.dt.year.where(d.dt.month >= 8, d.dt.year - 1)
    pre = set(events.loc[cycle.between(2021, 2022), "univ_id"])
    # "After" = the cycles the regression uses (2023-24 to 2025-26), as in code/config.py.
    post = set(events.loc[cycle.between(2023, 2025), "univ_id"])
    keep = pre & post
    skipped = sorted(set(events["univ_id"]) - keep)
    print("Not exported (no events before AND after SFFA):", ", ".join(skipped) or "-")
    VISITS.mkdir(parents=True, exist_ok=True)
    for univ in skipped:                     # remove files left over from earlier runs
        (VISITS / f"{univ}_scraped.csv").unlink(missing_ok=True)

    # Every exported university needs a row in the hand-built universities file.
    lookup = names()
    unis = config.load_universities().set_index("univ_id")
    missing = sorted(keep - set(unis.index))
    if missing:
        rows = "\n".join(f"{u},{lookup.get(u, ('', ''))[0]},{lookup.get(u, ('', ''))[1]},,,0"
                         for u in missing)
        sys.exit("These scraped universities have no row in data/raw/universities.csv. Add these "
                 "lines (univ_id,name,state,admit_rate_2021,rep_share_2020,complete_records), "
                 f"check them, and rerun:\n{rows}")

    for univ, ev in events[events["univ_id"].isin(keep)].sort_values("date").groupby("univ_id"):
        ev.drop(columns=["univ_id", "source"]).to_csv(VISITS / f"{univ}_scraped.csv", index=False)
        group = "exposed" if unis.at[univ, "exposed"] == 1 else "control"
        print(f"Wrote {univ}_scraped.csv: {len(ev)} events ({group}; "
              f"{' + '.join(sorted(ev['source'].unique()))})")
