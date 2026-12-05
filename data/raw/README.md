# Raw data

Original inputs, saved exactly as received and never edited. Except for `universities.csv`, these
files are not committed (public-records files and large NCES files; see `.gitignore`). Put each file
at the path shown, then run `bash run.sh` from the project folder.

## Hand-built (committed)

| Path | Contents |
|---|---|
| `universities.csv` | one row per university: `univ_id, name, state, admit_rate_2021, rep_share_2020, complete_records`. `complete_records` = 1 for full records-request data, 0 for advertised events from calendars. Treatment status is computed in `code/config.py`, not stored here. |

## University recruitment records (`visits/`)

Public-records responses, one file per university, saved unedited. The column layout of each is
described in `VISIT_FILES` in `code/config.py`.

| File | University | Request |
|---|---|---|
| `cu_boulder.xlsx` | University of Colorado Boulder | Colorado Open Records Act no. 879 (received Oct 2026) |
| `cudenver.xlsx` | University of Colorado Denver | Colorado Open Records Act no. 911 |
| `montana_state/` (folder of Word/PDF itineraries) | Montana State University | FOIA request |
| `umass.xlsx` | University of Massachusetts Amherst | public records request |
| `cincinnati.pdf` | University of Cincinnati | public records request |
| `umn.xlsx` | University of Minnesota Twin Cities | NextRequest 26-2380 |
| `tamu.xlsx` | Texas A&M University | Texas Public Information Act, L006734 |
| `ttu.xlsx` | Texas Tech University | ORR2026-275 |
| `utaustin.xlsx` | University of Texas at Austin | R014862-102826 |
| `vcu.xlsx` | Virginia Commonwealth University | Virginia FOIA, NextRequest 26-500 |
| `ucdavis.xlsx` | University of California, Davis | UCDPRA260944 |
| `wwu.xlsx` | Western Washington University | P002681-102826 |
| `uwseattle.xlsx` | University of Washington Seattle | NextRequest 26-1830 |
| `fsu.xlsx` | Florida State University | NextRequest 26-1003 |
| `unf.xlsx` | University of North Florida | Florida public records request (Office of the General Counsel) |
| `boisestate.xlsx` | Boise State University | Idaho PRR 26-938 |
| `unk.pdf` | University of Nebraska at Kearney | NextRequest 26-667 |
| `wmu.xlsx` | Western Michigan University | Michigan FOIA 26-330 |
| `uconn.xlsx` | University of Connecticut | Connecticut FOIA (University Communications) |

## Other sources

| Path | Contents | How to get it |
|---|---|---|
| `college-recruitment-data/` | Prof. Cohen's package of events from archived university calendars | `college-recruitment-data.zip`, received from Prof. Cohen (Nov 2026); unzip here |
| `nces/elsi_public_2021_22.csv` | public schools, 2021-22: name, 12-digit NCES ID, city/state/ZIP, lowest/highest grade, total students, AIAN, Asian, Hispanic, Black and NHPI counts | NCES ElSi Table Generator (https://nces.ed.gov/ccd/elsi/), Public School, 2021-22, all 50 states + DC, exported as CSV |
| `nces/elsi_public_coords_2021_22.csv` | public schools, 2021-22: School ID, Latitude, Longitude (used only by `validation/compare_cu_map.py`) | same ElSi table generator, same year |
| `nces/pss2122_pu.csv` | Private School Survey 2021-22, public-use file | https://nces.ed.gov/surveys/pss/pssdata.asp → 2021–22 → Data: Text (CSV) |
| `nces/pss2324_pu.csv` | Private School Survey 2023-24, public-use file (fills in schools missing from 2021-22) | same page → 2023–24 |
| `acs_zcta_2021.csv` | ACS 2017–2021 5-year, race/ethnicity by ZIP (tables B03002, B01001B/C/E/I) | downloaded automatically by `code/prep_zip_demographics.py` on the first run |
