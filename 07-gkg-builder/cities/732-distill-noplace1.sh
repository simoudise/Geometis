#!/bin/bash
# 732 (build chat): row 6, step 2 repeated without place attributes (beside the result, does not decide): draw 1 of 10 at 10%.
PY=~/geometis-venv/bin/python; T=~/Geometis-mini/work/cities/transfer94; D=~/geometis-data/transfer
mkdir -p $D/r711-noplace && $PY -s - <<'P' || exit 1
import glob, os, pandas as pd
D = os.path.expanduser("~/geometis-data/transfer")
for c in ("us-ca-san-francisco", "us-ca-oakland"):
    for f in glob.glob(f"{D}/r711/{c}-*.parquet"):
        o = f"{D}/r711-noplace/{os.path.basename(f)}"; t = pd.read_parquet(f)
        if f.endswith("-x.parquet"):
            gone = [x for x in t if x.startswith(("p50_", "places"))]; print(c, "left out", gone)
            if not gone: raise SystemExit("no place attribute found")
            t = t.drop(columns=gone)
        t.to_parquet(o, index=False)
P
cd $T && PYTHONPATH=$T $PY -s distill_step2.py prepare $D/r711-noplace ~/geometis-data/stage0/eval-t1 $D/r732 || exit 1
cd $T && PYTHONPATH=$T $PY -s distill_step2.py draw $D/r711-noplace $D/r732 10 1 || exit 1
