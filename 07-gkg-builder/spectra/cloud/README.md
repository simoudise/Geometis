# SPECTRA on Google Cloud: scripts (prepared December 17, 2026; none has run)

Driven from the Mac mini through the job runner after Evangelos signs in with `gcloud auth login` (docs/google-cloud-setup-2026-12-17.md). Every resource is named `spectra-*`, lives in project geometis, region us-central1, and every machine has a hard maximum run time and deletes itself when its job ends.

| Script | Runs where | What it does | Cost |
|---|---|---|---|
| `00-bucket-upload.sh` | Mac mini job | Creates private bucket gs://spectra-geometis-sf; uploads the r2 export, its checksum list, norcal.osm.pbf and a code snapshot; gcloud validates each upload's hash | cents |
| `10-l4-timing.sh` | Mac mini job | Creates VM spectra-l4-timing (g2-standard-8, one L4), max 3 h, which runs `vm-l4-timing.sh` | about $0.85/h on demand |
| `vm-l4-timing.sh` | on the VM (startup script) | Copies data, re-checks every SHA-256, runs timing.py on CUDA, uploads results, deletes its own VM | |
| `20-osmgc-cpu.sh` | Mac mini job | Creates VM spectra-osmgc-cpu (c2d-standard-32), max 4 h, which runs `vm-osmgc-cpu.sh` | |
| `vm-osmgc-cpu.sh` | on the VM | PostGIS + osm2pgsql load of the extract, authors' code at commit 7c28143 with torch 2.8.0, osmgc_timing.py with 32 workers on 200 locations, uploads, deletes its VM | |
