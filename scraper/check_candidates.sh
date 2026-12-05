#!/bin/bash
# check_candidates.sh: for each candidate page, count the Wayback Machine's saved copies
# before SFFA (Aug 2021 - Jun 2023) and after (Aug 2023 on). Only pages with copies in BOTH
# windows can enter the regression. Includes addresses that start with the page's address
# (e.g. the same page with ?c=&country= added). One request every 5 seconds, to stay polite.
# Run from scraper/:   bash check_candidates.sh
printf "%-12s %6s %6s\n" univ before after
while IFS=, read -r id name state page; do
  curl -s "https://web.archive.org/cdx/search/cdx?url=${page#https://}&matchType=prefix&fl=timestamp&filter=statuscode:200" |
    awk -v id="$id" '{d = substr($1, 1, 8)}  # the date part of the 14-digit timestamp
                     d >= 20210801 && d < 20230701 {b++}
                     d >= 20230801 {a++}
                     END {printf "%-12s %6d %6d\n", id, b, a}'
  sleep 5
done < candidates.csv
