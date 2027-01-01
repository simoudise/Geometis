#!/bin/bash
# 713dz (build chat): the catalog of the US Geological Survey (ScienceBase) is down, so the 10 m elevation tiles of Bakersfield and San Diego come from their fixed addresses; a test of the 1 m route on Oakland, whose tiles are known.
set -u
source ~/.geometis-env
D=~/geometis-data/gkg/dem/3dep13; H=https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current; cd $D || exit 1; ls
for t in n36w119 n36w120 n33w117 n33w118 n34w117 n34w118; do [ -s USGS_13_$t.tif ] && continue; curl -fsSL --retry 5 -m 1500 -o USGS_13_$t.part $H/$t/USGS_13_$t.tif && mv USGS_13_$t.part USGS_13_$t.tif || { echo "FAILED $t"; exit 1; }; done; ls -l | awk '{print $5,$9}'
PY=~/geometis-venv/bin/python; C=~/Geometis-mini/work/cities/builder; cp ~/Geometis-mini/jobs/inbox-files/r713d/city_parts2.py $C/relations/city_parts.py && cp $C/relations/city_parts.py ~/Geometis-mini/jobs/inbox-files/r713d/city_parts.py && cd $C || exit 1
export GEOMETIS_SOURCE_SET=common GEOMETIS_WEATHER_STATION=x GEOMETIS_WEATHER_ISD=x GEOMETIS_WEATHER_NAME=x GEOMETIS_GEOFENCES=us-ca-oakland GEOMETIS_PG_DSN="dbname=geometis_oakland options='-c default_transaction_read_only=on'" GEOMETIS_PBF=$HOME/geometis-data/osrm/norcal.osm.pbf GEOMETIS_PBF_DATE=2026-10-21
$PY - <<'P' || exit 1
import os, relations.city_parts as c
u=c._bucket(c.box()); new={k.rsplit("/",1)[1] for k in u}; old={os.path.basename(x) for x in open(c.D/"tiles.txt").read().split()}
print("by catalog",len(old),"by storage",len(new),"missing",sorted(old-new),"extra",sorted(new-old)); raise SystemExit(1 if old-new else 0)
P
