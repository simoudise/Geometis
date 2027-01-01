#!/bin/bash
# 692 (build chat): fingerprints again. Job 690 gave Oakland 0 jobs by transit, because the street map for the transit router held San Francisco only; each city now gets its own regional cut.
set -u
source ~/.geometis-env; export JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home  # job 689 failed without it
PY=~/geometis-venv/bin/python; C=~/Geometis-mini/work/cities/07-gkg-builder
mkdir -p $C/transfer && cp ~/Geometis-mini/jobs/inbox-files/r692-city_fp.py $C/transfer/city_fp.py && touch $C/transfer/__init__.py || exit 1
cd $C || exit 1
D=~/geometis-data/gkg/public/2026-12-31-cityfp; O=~/geometis-data/gkg/public/2026-11-23-cityfp
for c in san-francisco oakland; do mkdir -p $D/$c; for f in $O/tl_2024_us_uac20.zip $O/faa_*.xlsx $O/ghcnd* $O/isd* $O/bls_oews_41860.json; do [ -e $D/$c/$(basename $f) ] || ln -s $f $D/$c/; done; done
GEOMETIS_PG_DSN="dbname=geometis_common" GEOMETIS_SOURCE_SET=common GEOMETIS_GEOFENCES=us-ca-san-francisco $PY -u -m transfer.city_fp san-francisco || exit 1
GEOMETIS_PG_DSN="dbname=geometis_oakland" GEOMETIS_SOURCE_SET=common GEOMETIS_GEOFENCES=us-ca-oakland $PY -u -m transfer.city_fp oakland || exit 1
echo "== sf-city-v1, stored in the full graph"
/opt/homebrew/opt/postgresql@17/bin/psql -d geometis -Atc "select variable, left(component,90), round(value::numeric,4) from gkg.measured_value where kind='factor_value' and feature_eid=(select eid from gkg.entity where urn='urn:urban-kg:City:tiger2024:0667000' and geofence_id='us-ca-san-francisco') order by 1,2"
