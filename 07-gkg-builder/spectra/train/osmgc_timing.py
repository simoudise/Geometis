"""Plan step 3, OSMGraphCLIP part (correction 1): time the published OSMGraphCLIP checkpoint on San Francisco.

Runs in its own environment (~/osmgc-venv) with the authors' code (github.com/d-michail/osmgraphclip, pinned commit
in the job) and a local PostGIS copy of the Northern California OpenStreetMap extract (database osm_norcal, loaded
with osm2pgsql --slim --hstore, as the authors' PostGIS backend requires). No GeoMetis database is read.

python osmgc_timing.py EXPORTDIR REPO OUTDIR OUTJSON [--sample 200] [--model osmgraphclip-ms-l40]

Two ways to use the checkpoint, both timed:
1. Location encoder only (the README's inference path): coordinates in, embedding out, no OpenStreetMap data at
   query time. Timed on every road segment and intersection of the Teacher export (full count, not a sample).
2. Graph encoder with band features (the multiscale model's own encoder): for each location, the authors'
   create_multiscale_dataset.py (PostGIS backend) and create_graphs.py build the OpenStreetMap graph and the
   concentric-band features, then the model encodes them. Timed on a random sample of segment midpoints and
   intersections; the full cost is the per-location time times the number of locations.
Writes timings only; the sample's embeddings are discarded.
"""
import argparse, json, os, subprocess, sys, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def log(**k):
    print(json.dumps({"t": time.strftime("%H:%M:%S"), **k}, default=str), flush=True)


def points(exportdir):
    import shapely
    out = []
    for tbl in ("road_segment", "intersection_node"):
        df = pq.read_table(os.path.join(exportdir, "teacher", "attributes", f"{tbl}.parquet"), columns=["eid", "geom_wkb_hex"]).to_pandas()
        g = shapely.from_wkb(df.geom_wkb_hex.to_numpy(object))
        p = shapely.line_interpolate_point(g, 0.5, normalized=True) if tbl == "road_segment" else g
        out.append(pd.DataFrame({"kind": tbl, "lon": shapely.get_x(p), "lat": shapely.get_y(p)}))
    return pd.concat(out, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    for x in ("exportdir", "repo", "outdir", "outjson"):
        ap.add_argument(x)
    ap.add_argument("--sample", type=int, default=200)
    ap.add_argument("--model", default="osmgraphclip-ms-l40")
    ap.add_argument("--postgis-url", default="postgresql:///osm_norcal")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--bbox-size", type=float, default=1000)
    ap.add_argument("--no-cache", action="store_true",
                    help="do not pass --embedding-cache-path (job 536: the shared SQLite cache raised errors with 4 workers)")
    a = ap.parse_args()
    sys.path.insert(0, a.repo)
    import torch
    from osmgraphclip.load import get_osmgraphclip_from_hf
    res = {"model": a.model, "torch": torch.__version__, "threads": torch.get_num_threads()}
    P = points(a.exportdir)
    res["locations_total"] = {k: int(v) for k, v in P.kind.value_counts().items()}
    if abs(P.lon).max() > 180:
        raise SystemExit("geometry is not in longitude and latitude; stop")

    # 1. Location encoder, every segment and intersection.
    t0 = time.time()
    model = get_osmgraphclip_from_hf(a.model, device="cpu", return_all=True)
    model.eval()
    res["load_s"] = time.time() - t0
    with torch.no_grad():
        t0 = time.time()
        X = torch.tensor(P[["lon", "lat"]].to_numpy(), dtype=torch.float64)
        for i in range(0, len(X), 8192):
            model.encode_location(X[i:i + 8192]) if hasattr(model, "encode_location") else model.location(X[i:i + 8192])
        res["location_encoder_all_s"] = time.time() - t0
    log(location_encoder=res["location_encoder_all_s"], n=len(P))

    # 2. Graph encoder with bands, on a sample, in two halves that share the authors' SBERT embedding cache
    # (--embedding-cache-path, which their documentation provides for large builds). The first half warms the cache;
    # the second half measures the steady per-location time used for the full count.
    rng = np.random.default_rng(0)
    S = P.iloc[rng.choice(len(P), size=min(a.sample, len(P)), replace=False)]
    env = dict(os.environ, PYTHONPATH=a.repo)
    py = sys.executable
    cache = os.path.join(a.outdir, "sbert-cache.sqlite")
    os.makedirs(a.outdir, exist_ok=True)
    halves = {}
    for half, part in (("warm", S.iloc[: len(S) // 2]), ("timed", S.iloc[len(S) // 2:])):
        d = os.path.join(a.outdir, half); os.makedirs(d, exist_ok=True)
        loc = os.path.join(d, "locations.csv")
        part[["lat", "lon"]].to_csv(loc, index=False)
        h = {"n": len(part)}
        t0 = time.time()
        r = subprocess.run([py, os.path.join(a.repo, "create_multiscale_dataset.py"), "--output-dir", d, "--locations-file", loc,
                            "--band-radii", "2000", "10000", "20000", "--bbox-size", str(a.bbox_size), "--backend", "postgis",
                            "--postgis-url", a.postgis_url, "--workers", str(a.workers), "--no-resume",
                            ] + ([] if a.no_cache else ["--embedding-cache-path", cache]), env=env, cwd=a.repo)
        h["dataset_s"] = time.time() - t0; h["dataset_rc"] = r.returncode
        t0 = time.time()
        r = subprocess.run([py, os.path.join(a.repo, "create_graphs.py"), "--output-dir", d, "--tagw-path",
                            os.path.join(a.repo, "data", "all_tags30_frequency1.json"), "--embedding-backend", "sbert",
                            "--workers", str(a.workers), "--no-resume"] + ([] if a.no_cache else ["--embedding-cache-path", cache]), env=env, cwd=a.repo)
        h["graphs_s"] = time.time() - t0; h["graphs_rc"] = r.returncode
        from osmgraphclip.data.multiscale_dataset import MultiscaleOsmDataset, _collate_multiscale
        ds = MultiscaleOsmDataset(d, mode="both", resolution_mode="finest")
        h["built"] = len(ds)
        t0 = time.time()
        with torch.no_grad():
            for i in range(0, len(ds), 64):
                b = _collate_multiscale([ds[j] for j in range(i, min(i + 64, len(ds)))])
                model.encode_graph_and_bands(b["osm"], b.get("bands"))
        h["encode_s"] = time.time() - t0
        h["per_location_s"] = (h["dataset_s"] + h["graphs_s"] + h["encode_s"]) / max(h["built"], 1)
        halves[half] = h
        log(half=half, **h)
        json.dump({**res, "halves": halves}, open(a.outjson, "w"), indent=1)
    res["halves"] = halves
    res["per_location_s"] = halves["timed"]["per_location_s"]
    res["all_locations_h"] = res["per_location_s"] * len(P) / 3600
    res["note"] = ("steady per-location time (second half, warm SBERT cache) with --workers %d; the full run repeats the "
                   "same pipeline over every location" % a.workers)
    json.dump(res, open(a.outjson, "w"), indent=1)
    log(**{k: v for k, v in res.items() if k != "locations_total"})


if __name__ == "__main__":
    main()
