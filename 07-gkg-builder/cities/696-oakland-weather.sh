#!/bin/bash
# 696 (job 693 again: it asked for a 2027 file that NOAA has not published; years now 2024 to 2026) (build chat): hourly weather for Oakland (Oakland airport, NOAA GHCNh, from January 2024) in geometis_oakland, with the code and rules that loaded San Francisco's weather.
set -u
source ~/.geometis-env
export GEOMETIS_PG_DSN="dbname=geometis_oakland" GEOMETIS_SOURCE_SET=full GEOMETIS_GEOFENCES=us-ca-oakland   # "full" only lets weather.py download station files
PY=~/geometis-venv/bin/python; C=~/Geometis-mini/work/cities/07-gkg-builder; cd $C || exit 1
for f in stats_build curbs weather; do sed -i '' 's/us-ca-san-francisco/us-ca-oakland/g' relations/$f.py || exit 1; done
sed -i '' -e 's#public/2026-12-07-ghcnh#public/2026-12-31-ghcnh-oakland#' -e 's/^STATIONS = .*/STATIONS = {"USW00023230": ("FM15", "72493023230")}/' -e 's/USW00023234 and USL000FTPC1/USW00023230 (Oakland International Airport)/' -e 's/USW00023234/USW00023230/g' relations/weather.py || exit 1
sed -i '' 's/range(FIRST_YEAR, now + 1)/range(FIRST_YEAR, 2027)/' relations/weather.py && grep -q 'range(FIRST_YEAR, 2027)' relations/weather.py || exit 1
grep -n '^STATIONS\|^G = \|^DIR\|^EDGE_SRC' relations/weather.py
$PY -u -m relations.stats_build schema || exit 1
for s in stage load edges check; do $PY -u -m relations.weather $s || { echo "WEATHER STEP $s FAILED"; exit 1; }; done
$PY -u -m relations.build views || exit 1
for d in geometis_common geometis_oakland; do echo "== $d weather: variable, values, hours"; /opt/homebrew/opt/postgresql@17/bin/psql -d $d -Atc "select variable, count(*), count(distinct observed_at), count(distinct feature_eid) from gkg.measured_value where kind='weather' group by 1 order by 1" || exit 1; done
