# Recruitment Resource Allocation After SFFA

Taylor McAndrew, MIT 14.33, Fall 2026

Did public universities newly restricted by *Students for Fair Admissions v. Harvard* (June 2023)
shift their high-school recruitment visits toward high schools with more underrepresented-minority
(URM) students, compared with universities that were not using race in admissions before the ruling?

## Reproducing the project

### 1. Software (tested on macOS with Python 3.11+)

```bash
python -m venv .venv                 # a project-only Python environment
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

The virtual environment keeps this project's package versions separate from anything else on
your computer; `requirements.txt` pins the versions used.

Three steps also need programs outside Python:

| Program | Needed by | Install (Mac) |
|---|---|---|
| Quarto (tested with 1.11.9) | building the paper and slides | https://quarto.org/docs/get-started/ |
| TinyTeX (or another TeX distribution) | turning the paper into a PDF | `quarto install tinytex` |
| tesseract + poppler | `code/prep_unk.py` (reads a scanned PDF by OCR) | `brew install tesseract poppler` |
| textutil (built into macOS) or LibreOffice | `code/prep_montana_state.py` (old `.doc` files) | LibreOffice only if not on a Mac |

### 2. Inputs

Raw data are not in the repository (public-records files and large NCES files). Every file, where
it comes from and where to put it is listed in [`data/raw/README.md`](data/raw/README.md). Two
hand-built inputs are committed: `data/raw/universities.csv` (one row per university) and
`data/manual/hs_crosswalk.csv` (hand matches of school names to NCES IDs).

### 3. Run

From the project folder:

```bash
bash run.sh
```

`run.sh` rebuilds everything in order and stops at the first error. The paper is written to
`paper/paper.pdf` and the slides to `presentation/slides.html`. It does not download web
pages (see "Data collection" below); the only download is the Census ACS table, fetched on the
first run and then reused.

## Pipeline

| Step | Script | Writes |
|---|---|---|
| Records that arrived as PDFs, Word files or scans → tables | `code/prep_cincinnati.py`, `prep_montana_state.py`, `prep_unk.py`, `prep_utaustin.py`, `prep_wwu.py` | `data/derived/visits/*.csv` |
| Scraped calendars + Prof. Cohen's package → one file per university | `scraper/export.py` | `data/derived/visits/<univ>_scraped.csv` |
| URM share of each high school (NCES) | `code/prep_high_schools.py` | `data/derived/high_schools.csv` |
| URM share of residents of each ZIP (Census ACS 2017–2021) | `code/prep_zip_demographics.py` | `data/derived/zip_demographics.csv` |
| Every university's file → one format; each event categorized | `code/standardize.py` | `data/derived/visits_standardized.csv`, `output/event_categories.csv` |
| Match visits to high schools and ZIPs; university × cycle panel | `code/build_panel.py` | `data/derived/visits_clean.csv`, `panel_cycle.csv`, `panel_semester.csv`, `output/unmatched_schools.csv` |
| Difference-in-differences, robustness, event studies | `code/estimate.py` | `output/tables/did_results.*`, `event_study_*.csv`, `leave_one_out.csv`, `descriptives.csv`, `trends_by_university.csv`, `prepost_by_university.csv`; `output/figures/trends.png`, `event_study_*.png` |
| Summary tables and histograms for the data section | `code/summary_stats.py` | `output/tables/table1_sample.csv`, `table2_by_group.csv`, `summary_tables.html`; `output/figures/hist_urm_*.png` |
| Validation: public calendars vs records requests (CU Boulder, Montana State) | `validation/compare_cu_map.py`, `code/validate_calendar.py` | `validation/output/`, `output/tables/calendar_validation_montana_state.csv` |
| Every number and table the paper quotes | `code/paper_results.py` | `output/stats/*.txt`, `output/tables/table*.tex` |
| Paper (reads `\stat{}`, `\tbl{}`, `\fig{}` from `output/`) | `paper/paper.qmd`, `paper/references.bib` (Quarto) | `paper/paper.pdf` |
| Slides (every number read from `output/`) | `presentation/slides.qmd` (Quarto) | `presentation/slides.html` |

Every analysis choice (sample cycles, URM threshold, which events count, the treatment rules and
each university's file layout) is in `code/config.py`.

## Definitions

- **Recruitment cycle:** August to July, labeled by its start year (2023 = Aug 2023 – Jul 2024).
  Cycles 2021–2025 are used; *Post* = 1 from the 2023 cycle onward.
- **Treatment (exposed = 1) vs control (exposed = 0):** a university is control if it did not
  consider race in admissions before SFFA: public universities in the nine states with a prior ban
  (AZ, CA, FL, ID, MI, NE, NH, OK, WA), plus universities that had stopped on their own (UGA,
  Georgia State, Texas A&M, Texas Tech; evidence for each in `code/config.py`). `exposed` is
  computed from these rules by `config.load_universities()`, not stored in the raw file.
- **Eligible event:** a visit to one high school (`hs_visit`), in person or virtual.
- **URM share of a school:** (American Indian/Alaska Native + Black + Hispanic + Native
  Hawaiian/Pacific Islander students) / total students, NCES 2021-22, held fixed.

## Specification

$$Y_{it} = \alpha_i + \lambda_t + \beta\,(Post_t \times Exposed_i) + \varepsilon_{it}$$

- *Y_it* (`y_index`): mean URM share of the high schools university *i* visited in cycle *t*,
  divided by the university's own pre-SFFA mean (so every university's baseline is 1).
- α_i university fixed effects; λ_t cycle fixed effects.
- Weighted by matched eligible visits; standard errors clustered by university, with a wild cluster
  bootstrap p-value (Webb weights, 9,999 draws, seed 1433).

Robustness columns: unweighted; share of visits to schools above 40/50/60% URM; dropping the
2023-24 cycle; complete records only; counting fairs hosted
at a single school; ZIP-level URM share; baselines from ≥ 20 pre-SFFA visits; clustering by state.

## Data collection (not part of `run.sh`)

These scripts download archived web pages (Wayback Machine) and save what they find. Their saved
output is committed and used by `run.sh`; rerunning them can give slightly different results as
the archive changes.

| Script | What it does | Saved output |
|---|---|---|
| `scraper/find_calendars.py` | finds universities' Slate event-calendar pages | `scraper/calendars.csv` |
| `scraper/harvest.py` | collects every event from every archived copy of each calendar | `scraper/output/events.csv`, `coverage.csv` |
| `scraper/extra_sites.py` | six universities with non-Slate schedules | `scraper/output/extra_events.csv`, `extra_coverage.csv` |
| `scraper/check_archive.sh`, `check_candidates.sh`, `list_pages.sh` | count the archive's saved copies of candidate pages before and after SFFA, to decide which to harvest | printed to the screen; chosen pages go in `scraper/new_calendars.csv` / `calendars.csv` |
| `validation/scrape_cu.py`, then `validation/compare_cu.py` | optional second CU Boulder check against its scraped event calendar (the last scrape saved no events, so the paper uses the map-pin comparison instead) | `validation/output/cu_calendar_*.csv`, `validation_cu.csv` |

Matching quality (CU Boulder): 85.5% of 3,382 eligible visits match a high school with
demographics; a hand check of 75 random matches found all 75 correct. Unmatched schools are listed
in `output/unmatched_schools.csv`; add hand matches to `data/manual/hs_crosswalk.csv`.

## Repository structure

| Folder | Contents |
|---|---|
| `code/` | cleaning and analysis scripts, run by `run.sh` |
| `scraper/` | web-calendar collection (see above) |
| `validation/` | checks of scraped data against records-request data |
| `data/raw/` | original inputs, never edited (see its README) |
| `data/derived/` | everything the code builds from raw data; safe to delete and rebuild |
| `data/manual/` | hand-coded school matches |
| `output/` | tables and figures, all written by code |
| `paper/` | paper source (`paper.qmd`), bibliography (`references.bib`) and built `paper.pdf` |
| `presentation/` | slides source (`slides.qmd`) and rendered `slides.html` |
