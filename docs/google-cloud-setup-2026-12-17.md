# Running SPECTRA training on Google Cloud: setup instructions for Evangelos (December 17, 2026)

INTERNAL. Build chat. Evangelos decided on December 17 that the training runs on Google Cloud and that OSMGraphCLIP uses its full map-graph encoder (decision register, version 13). This document says what Evangelos does himself, what the build chat does, what moves to the cloud and what stays on Synapse machines, and how spending stays under his control.

## 1. The plan in one paragraph

The Mac mini keeps the databases and does the light work (heads, probes, statistics). The heavy work moves to machines rented by the hour in the Google Cloud project "geometis": one machine with an NVIDIA L4 graphics card trains SPECTRA and GraphSAGE, and one machine with many processors builds the OpenStreetMap graphs for OSMGraphCLIP. Each machine starts, runs its job, copies the results to a private storage bucket and deletes itself. The build chat drives everything from the Mac mini through the job runner, using the Google Cloud command-line tool. Evangelos signs in once on the Mac mini; the build chat never sees his password or any key.

## 2. What Evangelos does (about 30 minutes, once)

### Part A. In a web browser (any computer)

1. Go to https://console.cloud.google.com and sign in as esimoudis@synapsepartners.co.
2. At the top of the page, open the project picker and choose **geometis**.
3. **Billing.** Open the menu (three lines, top left) > **Billing**. Check that a billing account is linked to the project. If the page offers to link one, link the Synapse billing account.
4. **Budget alert.** In **Billing** > **Budgets & alerts** > **Create budget**:
   - Scope: project geometis only.
   - Amount: a monthly amount you are comfortable with for the two paid tests and the setup (the build chat suggests $50 until you approve the full run; you raise it then).
   - Alerts at 50, 90 and 100 percent, sent to your email.
   A budget sends email; it does not stop spending. Section 5 says what stops spending.
5. **Turn on the compute service.** Menu > **APIs & Services** > **Library**, search "Compute Engine API", open it and click **Enable** (if it says "Manage", it is already on). Cloud Storage is on by default.
6. **Check the quota.** Menu > **IAM & Admin** > **Quotas & System Limits**. Filter by region us-central1 and check:
   - "NVIDIA L4 GPUs": at least 1 (the project already has one approved);
   - "CPUs": at least 48 (8 for the L4 machine plus up to 32 for the OpenStreetMap machine, with room to spare);
   - "GPUs (all regions)": at least 1.
   If a value is lower, click it, choose **Edit quota** and request the number above. Google answers quota requests by email; tell the build chat the result.

### Part B. On the Mac mini (in person, or through Screen Sharing from the MacBook)

The build chat has installed the Google Cloud command-line tool on the Mac mini (job 537). Open **Terminal** on the Mac mini and type these three lines, one at a time:

```
gcloud auth login
gcloud config set project geometis
gcloud config set compute/region us-central1
```

The first line opens a browser window: sign in as esimoudis@synapsepartners.co and click **Allow**. Google stores the sign-in on the Mac mini (in the hidden folder ~/.config/gcloud). Then tell the build chat "signed in".

What the sign-in allows: jobs on the Mac mini can create and delete machines and storage in the geometis project, with your account's rights. The build chat confines its jobs to that project, names every resource with the prefix "spectra-", and lists each one in HANDOFF. To withdraw the access at any time, type `gcloud auth revoke --all` on the Mac mini.

## 3. What moves to Google Cloud, and what does not

**Moves (public data and code only), into one private bucket, gs://spectra-geometis-sf in us-central1:**

| Item | Size | Why |
|---|---|---|
| The verified r2 export (Teacher and Common graphs, Parquet) and its checksum list | 1.3 GB | Training input. Checked against the checksum list again in the cloud before any run. |
| The Northern California OpenStreetMap extract (norcal.osm.pbf) | 0.65 GB | OSMGraphCLIP builds its map graphs from it (the cloud machine loads it into its own database, as the Mac mini did). |
| The training code, as a snapshot of the repository at a named commit | under 1 MB | The cloud machines run exactly the committed code. |
| Later: the fold file and the east-west split file (which entity is in which fold; no labels) | a few MB | Per-fold training uses source entities only. |

The export holds the San Francisco GKG built from public sources (Overture, OpenStreetMap, the Census, transit timetables, weather, DataSF and SFMTA datasets, lidar, canopy, noise). The export specification (section 6) records that the data are public, which the public-data compute rule allows.

**Comes back to the Mac mini:** the embeddings (one vector per entity per run), the training logs and the timing files.

**Never moves:** CITYDATA trips or anything derived from them (they are not in the GKG export); crash labels and every other task label (the heads that read labels run on the Mac mini); the databases; any password, key or token.

## 4. What the build chat does after "signed in"

Each step stops for Evangelos where the plan says so.

1. **Bucket and upload (cost: cents).** Create the private bucket, upload the items in section 3, and check every file's checksum in the cloud.
2. **Paid test 1, training speed (about 2 hours of an L4 machine, under $5).** A g2-standard-8 machine (one L4, 8 processors, 32 GB; about $0.85 per hour on demand) runs the same timing script as job 533, on the graphics card. It writes its results to the bucket and deletes itself.
3. **Paid test 2, OpenStreetMap graph building (about 1 hour of a 32-processor machine, a few dollars).** The machine loads the extract and runs the authors' pipeline on 200 locations with 32 workers, then deletes itself.
4. **Report to Evangelos:** the measured cloud cost of each training budget (docs/spectra-timing-2026-12-17.md, section 3) and of the OSMGraphCLIP pass. **The full run's spending is his decision**, made on these numbers.
5. Plan step 4: the run plan, with the training budget, goes to the verification chat before the full run.

## 5. How spending stays under control

- **Every machine has a hard time limit.** Each one is created with a maximum run time (for example 3 hours for the tests) after which Google deletes it automatically, even if a job hangs.
- **Every machine deletes itself when its job ends**, so idle machines cost nothing.
- **Disks are deleted with their machines.** Only the bucket persists (a few gigabytes cost a few cents a month).
- **The budget alert** emails you at 50, 90 and 100 percent.
- **To stop everything yourself:** in the console, Menu > **Compute Engine** > **VM instances**, tick every machine whose name starts with "spectra-" and click **Delete**. Nothing else in the project needs touching.
- The build chat starts no paid machine beyond the two tests in section 4 until you approve the spending for the full run.
