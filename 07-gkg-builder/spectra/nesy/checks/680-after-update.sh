#!/bin/bash
# 680 (build chat): after the macOS update: row counts against job 679, PostgreSQL, Python packages, key files. Changes no project data.
sw_vers -productVersion; uptime; df -h /System/Volumes/Data | tail -1
O=~/geometis-data/before-macos-27.3.1; Q=/opt/homebrew/opt/postgresql@17/bin/psql; bad=0
$Q -d geometis -Atc "select version()" | cut -c1-60; $Q -d geometis -Atc "select postgis_lib_version()"
for d in geometis geometis_common; do
  $Q -d $d -Atc "select format('select %L, count(*) from %I.%I;', schemaname||'.'||tablename, schemaname, tablename) from pg_tables where schemaname not in ('pg_catalog','information_schema') order by 1" | $Q -d $d -At > $O/$d-after.txt || exit 1
  if cmp -s $O/$d-counts.txt $O/$d-after.txt; then echo "$d: all $(wc -l < $O/$d-after.txt) tables have the same row counts"; else echo "$d: DIFFERENT"; diff $O/$d-counts.txt $O/$d-after.txt | head; bad=1; fi
done
~/geometis-venv/bin/python -I - <<'P' || bad=1
import sys,torch,numpy as np,pandas,sklearn,torch_geometric,duckdb,geopandas,psycopg
print(sys.version.split()[0],torch.__version__,np.__version__,pandas.__version__,sklearn.__version__,"pyg",torch_geometric.__version__,"duckdb",duckdb.__version__)
a=torch.rand(500,500); d=(a.to("mps")@a.to("mps")).cpu()-a@a; print("graphics processor works",torch.backends.mps.is_available(),"largest difference from the processor",float(d.abs().max()))
P
shasum -a 256 ~/geometis-data/stage0/frozen-t1-city-2026-12-31.json ~/geometis-data/stage0/step0/r5-score.json ~/geometis-data/stage0/city/*.parquet
for p in 5000 5001 5002; do nc -z localhost $p && echo "port $p answers"; done
launchctl list | grep -E "synapse|postgres"
exit $bad
