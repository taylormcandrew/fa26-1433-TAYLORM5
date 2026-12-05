#!/bin/bash
# check_archive.sh: how many saved copies the Wayback Machine has of each candidate page,
# per year. A page is worth harvesting only if it has copies both before (2021-2023) and
# after (2023-2026) SFFA. One request every 5 seconds, to stay polite.
# Run from scraper/:   bash check_archive.sh
while IFS=, read -r id name state page; do
  url=${page#https://}
  echo "== $id  ($url)"
  curl -s "https://web.archive.org/cdx/search/cdx?url=$url&output=txt&fl=timestamp&filter=statuscode:200" \
    | cut -c1-4 | sort | uniq -c        # count of saved copies per year
  sleep 5
done < new_calendars.csv
