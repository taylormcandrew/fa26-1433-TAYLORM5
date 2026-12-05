#!/bin/bash
# list_pages.sh: which pages under a candidate's address the Wayback Machine saved, with the
# number of copies before SFFA (Aug 2021 - Jun 2023) and after (Aug 2023 on). Shows only pages
# saved before SFFA, most-saved first. Query strings (?id=...) are cut so one page = one line.
# Run from scraper/:   bash list_pages.sh okstate udel uvm uoregon utah
for id in "$@"; do
  page=$(grep "^$id," candidates.csv | cut -d, -f4)
  echo "== $id  (${page#https://})"
  curl -s "https://web.archive.org/cdx/search/cdx?url=${page#https://}&matchType=prefix&fl=timestamp,original&filter=statuscode:200" |
    awk '{d = substr($1, 1, 8); u = $2; sub(/[?#].*/, "", u); sub(/^https?:\/\/(www\.)?/, "", u); sub(/:80\//, "/", u)}
         d >= 20210801 && d < 20230701 {b[u]++}
         d >= 20230801 {a[u]++}
         END {for (u in b) printf "%5d %5d  %s\n", b[u], a[u], u}' |
    sort -rn | head -15
  sleep 5
done
