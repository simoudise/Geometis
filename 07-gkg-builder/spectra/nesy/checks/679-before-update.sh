#!/bin/bash
# 679 (build chat): before the macOS update: flush the database to disk and record row counts per table, to compare afterwards. Changes no data.
O=~/geometis-data/before-macos-27.3.1; mkdir -p $O; Q=/opt/homebrew/opt/postgresql@17/bin/psql
for d in geometis geometis_common; do
  $Q -d $d -Atc "select format('select %L, count(*) from %I.%I;', schemaname||'.'||tablename, schemaname, tablename) from pg_tables where schemaname not in ('pg_catalog','information_schema') order by 1" | $Q -d $d -At > $O/$d-counts.txt || exit 1
  echo "$d tables $(wc -l < $O/$d-counts.txt) sha256 $(shasum -a 256 < $O/$d-counts.txt | cut -c1-16)"
done
$Q -d geometis -Atc "checkpoint" || exit 1
