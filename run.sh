#!/usr/bin/env bash
# Rebuild every result from the raw data, in order. Run from anywhere:
#   bash run.sh
# Stops at the first error (set -e), so a missing input never produces stale results.
# Inputs and software are listed in README.md. Nothing here downloads web pages:
# the scraper's saved output (scraper/output/) is used as is.
set -euo pipefail
cd "$(dirname "$0")"

# 1. Turn records that arrived as PDFs / Word files / scans into tables (data/derived/visits/)
python code/prep_cincinnati.py       # 169-page PDF table
python code/prep_montana_state.py    # one Word/PDF itinerary per trip
python code/prep_unk.py              # scanned report, read by OCR (needs tesseract + poppler)
python code/prep_utaustin.py         # CRM export without a location column
python code/prep_wwu.py              # two sheets (CRM + archive) -> one table

# 2. Scraped calendars + Prof. Cohen's package -> one file per university (data/derived/visits/)
python scraper/export.py

# 3. School and ZIP demographics
python code/prep_high_schools.py     # NCES -> URM share by high school
python code/prep_zip_demographics.py # Census ACS -> URM share of residents by ZIP

# 4. Analysis
python code/standardize.py           # every university's file -> one common format, events categorized
python code/build_panel.py           # match visits to schools and ZIPs -> university x cycle panel
python code/estimate.py              # DiD, robustness, event studies -> output/
python code/summary_stats.py         # Tables 1-2 and URM histograms -> output/

# 5. Validation: public calendars vs records requests (CU Boulder, Montana State)
python validation/compare_cu.py
python validation/compare_cu_map.py
python code/validate_calendar.py

# 6. Numbers and tables the paper quotes -> output/stats/*.txt, output/tables/table*.tex
python code/paper_results.py

# 7. Paper and slides: both read every number, table and figure from output/
(cd paper && quarto render paper.qmd)            # -> paper/paper.pdf
(cd presentation && quarto render slides.qmd)    # -> presentation/slides.html
