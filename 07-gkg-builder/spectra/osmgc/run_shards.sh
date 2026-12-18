#!/bin/bash
# Run the OSMGraphCLIP map-data stage (create_multiscale_dataset.py, with osmgc_fast) as N separate processes, each on
# its own share of the locations file and its own output folder. The authors run locations in threads, which never
# use a second processor for their Python code; separate processes do.
# usage: run_shards.sh REPO LOCATIONS.csv OUTDIR N PYTHON POSTGIS_URL
set -uo pipefail
R=$1; L=$2; O=$3; N=$4; PY=$5; URL=$6
H=$(cd "$(dirname "$0")" && pwd)
mkdir -p $O
head -1 $L > $O/header.csv
tail -n +2 $L | awk -v n=$N -v o=$O 'BEGIN{} {print > (o "/part-" (NR-1)%n ".body")}'
pids=()
for i in $(seq 0 $((N-1))); do
  [ -s $O/part-$i.body ] || continue
  cat $O/header.csv $O/part-$i.body > $O/part-$i.csv
  ( cd $R && PYTHONPATH=$R $PY $H/osmgc_run.py create_multiscale_dataset.py --output-dir $O/shard-$i \
      --locations-file $O/part-$i.csv --band-radii 2000 10000 20000 --bbox-size 1000 --backend postgis \
      --postgis-url $URL --workers 1 --no-resume > $O/shard-$i.log 2>&1 ) &
  pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait $p || rc=1; done
exit $rc
