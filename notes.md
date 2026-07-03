## [2026-07-03T08:40:27Z] Q0/START
- Read the full user-provided AnalogDex Q0->Q5 execution prompt.
- Read README.md, PROTOCOL.md, PLAN.md, FEASIBILITY.md, QC_AUDIT.md, SOURCES.md, docs/TRIALS.md, configs/, src/analogdex/, scripts/, tests/, data/README.md, pyproject.toml, Makefile, environment.yml, and vertex.md before task execution.
- Initialized this folder as its own git repository to avoid mixing the study with the parent QTA0 worktree; origin set to https://github.com/JulianAttemptsCoding/QTA2.git.
- gh authenticated as JulianAttemptsCoding; QTA2 exists and is currently empty.
- gcloud present and authenticated; active project from gcloud config is project-c779f701-1a49-4a58-b54.
- .env presence check by key name only: APCA_API_KEY_ID PRESENT; APCA_API_SECRET_KEY PRESENT.
- .gitignore contains .env; will verify with git check-ignore before first commit.
- Rule reminder: heavy computation remains on Vertex CPU custom jobs only; local machine is orchestration, data snapshotting, stats, docs, and tests.

## [2026-07-03T08:51:18Z] Q0/B-001
- Ran `python -m pip install -e ".[dev]"`: success.
- Ran `pytest -q`: 19 passed in 28.59s.
- Ran `make smoke`: failed because no `make`, `mingw32-make`, or `nmake` command is installed/on PATH in this Windows shell.
- Attempted environment repair: `conda install -y -c conda-forge make` reported transaction verification errors; `choco install make -y --no-progress` failed without elevated permissions/lock access.
- Ran direct smoke command `python scripts/q2_fit_smoke.py`: planted sigmoid-label fraction 0.82; real hit-rate 1.00 on n=7; placebo n=0; printed `GATE Q2 SMOKE: PASS`.
- QA: code-level B-001 checks are green; exact `make smoke` wrapper remains an environment-tooling caveat, not a study hard blocker under section 10.

## [2026-07-03T08:54:17Z] Q0/B-002
- Implemented `scripts/q0_gate_data.py` as the live Alpaca Q0 gate and added pure helpers in `src/analogdex/data/q0_gate.py`.
- Added unit tests for environment parsing, session summaries, feed choice, depth checks, and report rendering.
- Ran `pytest -q`: 23 passed in 21.74s before live gate.
- Ran `python scripts/q0_gate_data.py`: PASS; wrote `docs/Q0_REPORT.md`.
- Q0 feed matrix: default, iex, and sip all reached earliest session 2023-01-03 with median 78 bars/session on the SPY/AAPL/MSFT/NVDA probe.
- Selected downstream feed: sip.
- Daily bars for CS: PASS; 3500 rows from 2023-01-03 through 2026-06-30.
- Assets enumeration: PASS via paper API endpoint; 11382 active tradable US equities on allowed exchanges.
- Post-task QA: `pytest -q` 23 passed in 21.94s.

## [2026-07-03T09:14:09Z] Q0/B-003
- Consulted `gcloud ... --help` output for Artifact Registry create/describe, Cloud Build submit, billing project describe, and Vertex custom-job create flags before executing commands.
- Verified billing: `gcloud billing projects describe project-c779f701-1a49-4a58-b54 --format=json` returned billingEnabled true.
- Created Artifact Registry Docker repo `analogdex` in us-central1 after describe returned NOT_FOUND.
- Added `docker/Dockerfile`, `cloudbuild.yaml`, `.dockerignore`, `.gcloudignore`, and `analogdex.infra.vertex_worker`.
- Verified Cloud Build upload manifest excluded `.env`, data/raw, and data/snapshots.
- Ran Cloud Build command: `gcloud builds submit . --config=cloudbuild.yaml --substitutions=_IMAGE_URI=us-central1-docker.pkg.dev/project-c779f701-1a49-4a58-b54/analogdex/worker:20260703-085551 --project=project-c779f701-1a49-4a58-b54`.
- Cloud Build ID: 4ede92d7-b93d-4e0f-a6a9-22bc36767e00; image digest sha256:7e8e3d210fde91f7f2e179d477800cbd8d348eb15d21b182cbc21e8333a00241.
- First Vertex create attempt failed before launch because unquoted PowerShell comma parsing caused an invalid worker-pool-spec; fixed by quoting worker-pool-spec and args.
- Ran Vertex probe create command: `gcloud ai custom-jobs create --region=us-central1 --project=project-c779f701-1a49-4a58-b54 --display-name=analogdex-q0-probe-20260703-085551 --worker-pool-spec="machine-type=n2-standard-4,replica-count=1,container-image-uri=us-central1-docker.pkg.dev/project-c779f701-1a49-4a58-b54/analogdex/worker:20260703-085551" --args="--task=probe,--sleep-seconds=300" --format=json`.
- Vertex probe job: projects/987318647780/locations/us-central1/customJobs/8095434743555817472; state JOB_STATE_SUCCEEDED; start 2026-07-03T09:04:27Z; end 2026-07-03T09:09:30Z.
- Cloud Logging marker confirmed: `ANALOGDEX_VERTEX_PROBE: PASS`.
- Budget estimate recorded in BUDGET.md using n2-standard-4 on-demand assumption $0.25/hr for 0.0842 wall hours; estimated Vertex cost $0.03 cumulative.
- `gcloud ai custom-jobs list` with active analogdex filter returned []; no Vertex jobs left pending/running.
- Post-task QA: `pytest -q` 25 passed in 22.66s.

## [2026-07-03T09:14:09Z] Q0/GATE
- Q0 gate criteria re-checked: B-001 local install/tests/smoke script PASS with documented missing `make` executable caveat; B-002 Alpaca data gate PASS; B-003 Cloud Build + Vertex probe PASS.
- Re-read QC_AUDIT.md Master Checklist delta: N-04 and N-10 remain designed controls pending Q1/Q4/Q5 artifacts, but Q0 data/feed prerequisites are now satisfied; N-14 improved from plan-only to Cloud Build/Vertex probe verified. Heavy Q3 jobs still must use Vertex CPU and require a spot/scheduling solution before launch.
- Gate result: Q0-PASS.

## [2026-07-03T09:20:33Z] Q1/B-101
- Implemented `scripts/q1_snapshot.py freeze-universe` and pure helpers in `src/analogdex/data/snapshot.py`.
- Added tests for candidate filtering, median dollar-volume ranking, universe selection, and batching.
- Assumption logged: the prompt's P-06 phrase "all 22 symbols" conflicts with PROTOCOL.md/configs/universe.yaml top 18 + SPY + QQQ (=20 total). Because PROTOCOL.md and universe constants are immutable, B-101 follows top18+2 and treats "22" as an arithmetic typo unless a future protocol addendum says otherwise.
- Ran `pytest -q`: 28 passed in 22.08s before live freeze.
- Ran `python scripts/q1_snapshot.py freeze-universe --feed sip --batch-size 100 --out-dir data/snapshots`: success.
- Alpaca assets after registered common-stock filter: 2948 candidates; ranked symbols with presample daily bars: 2452.
- Frozen traded symbols: TSLA, NVDA, AAPL, MSFT, AMZN, AMD, META, GOOGL, AVGO, INTC, ADBE, PYPL, COIN, QCOM, MU, COST, TXN, CSCO.
- Context-only symbols: SPY, QQQ.
- Wrote `data/snapshots/universe.json`; SHA-256 printed by script: 6016a9713a0b279e63c6cc7be697bdd8824503108a98b41750bcf5fc6dc3af11.
- `data/snapshots/universe_presample_rank.csv` remains ignored as a local artifact; `universe.json` is allowed by .gitignore for the freeze commit.
- Post-task QA: `pytest -q` 28 passed in 25.75s.

## [2026-07-03T09:59:54Z] Q1/B-102
- Extended `scripts/q1_snapshot.py` with `pull-snapshots`; added parquet snapshot manifests and GCS upload support.
- Added `pyarrow>=15.0` to pyproject.toml and environment.yml because parquet snapshots are now a required path.
- Created GCS bucket `gs://project-c779f701-1a49-4a58-b54-analogdex` in us-central1 with uniform bucket-level access after verifying it did not exist.
- First full pull run `q1_20260703T092402Z` fetched and wrote all parquet snapshots, then failed at manifest creation due a Windows relative-path bug. Fixed path resolution and added reuse-existing recovery.
- First upload recovery exposed a GCS destination bug that copied parquets to the snapshot root; second exposed nested run-id copying. Canonical run was moved to fresh run id `q1_20260703T095527Z`; partial GCS copies are noncanonical and ignored by the manifest.
- Canonical B-102 command: `python scripts/q1_snapshot.py pull-snapshots --feed sip --batch-size 5 --out-dir data/snapshots --run-id q1_20260703T095527Z --reuse-existing --upload`.
- Canonical GCS prefix: `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/snapshots/q1_20260703T095527Z/`.
- GCS listing confirmed: bars_5min_raw.parquet, daily_ohlc.parquet, session_frame.parquet, universe.json, SNAPSHOT_MANIFEST.json.
- Snapshot row counts: 5-min raw 2783793; daily OHLC 17500; session_frame 1363393; ticker-session groups 17500.
- Snapshot hashes in `data/snapshots/SNAPSHOT_MANIFEST.json`: bars_5min_raw 869a32e24cd180fdab80bd234fecd16d8e7eecd6f541e24a8f37d864dfe94a54; daily_ohlc 8ee2b591e2d9b77143d19d304360a2bfab76174952e15845d760f1b655809ea6; session_frame 8500425f3621c288c5da92170466ca6b59036292c680a706393124ae647449ab; universe 6016a9713a0b279e63c6cc7be697bdd8824503108a98b41750bcf5fc6dc3af11.
- Post-task QA: `pytest -q` 29 passed in 24.17s; after manifest session-count refresh, `pytest -q` 29 passed in 25.32s.

## [2026-07-03T10:02:07Z] Q1/B-103
- Implemented `scripts/q1_leakage_checks.py` and `analogdex.data.leakage` for same-session forward-horizon spot checks.
- Added unit test coverage for finite forward-return geometry.
- Ran `pytest -q`: 30 passed in 29.36s.
- Ran `python scripts/q1_leakage_checks.py --manifest data/snapshots/SNAPSHOT_MANIFEST.json --n 20 --seed 103 --report docs/Q1_LEAKAGE_REPORT.md`: PASS.
- Sampled checks: 240 horizon checks across 20 sampled sessions; every finite fwd_h matched an in-session horizon and every beyond-close horizon was non-finite.

## [2026-07-03T10:02:07Z] Q1/GATE
- Q1 gate criteria re-checked: universe frozen in commit 678eaa0 before full 5-minute snapshot pull; canonical snapshots hashed and uploaded to GCS under run id q1_20260703T095527Z; leakage checks pass.
- Re-read QC_AUDIT.md Master Checklist delta: N-04 same-session geometry now has live snapshot spot-check evidence in addition to unit tests; N-07 universe selection is frozen from presample ADV; N-15 raw data remains gitignored with only universe and manifest committed.
- Gate result: Q1-PASS.

## [2026-07-03T10:10:58Z] Q2/B-201
- Implemented `scripts/q2_label_sanity.py` and `analogdex.label_sanity` for the one-month real-label sanity gate.
- Added tests for label summary flags and ticker-slot entropy.
- Ran `pytest -q`: 32 passed in 28.25s before live label sanity.
- Ran `python scripts/q2_label_sanity.py --manifest data/snapshots/SNAPSHOT_MANIFEST.json --month 2023-07 --report docs/Q2_LABEL_SANITY.md --artifact data/snapshots/q2_label_sanity_2023-07.parquet`: PASS.
- Label rows: 1556; none rate 0.00%; top label sigmoid 34.25%; no Q2 kill or single-label warning fired.
- Distribution: sigmoid 533, sine 520, power_shift 214, linear 143, hinge 137, exponential 9.
- Post-task QA: `pytest -q` 32 passed in 26.62s.

## [2026-07-03T10:10:58Z] Q2/GATE
- Q2 gate criteria re-checked: synthetic smoke already PASS from B-001; real-label sanity PASS; `none` rate is below 30%; top label is below 70%.
- Re-read QC_AUDIT.md Master Checklist delta: N-06 dictionary identifiability now has live-data sanity evidence with no `none` flood and no single-label degeneracy; N-13 remains green with 32 local tests.
- Gate result: Q2-PASS.

## [2026-07-03T10:17:02Z] Q3/PREP
- Implemented Vertex-only Q3 workers: `scripts/q3_fit_sweep.py` for ticker-quarter fit shards and `scripts/q3_knn_windows.py` for ticker kNN window shards.
- Added GCS helpers, Q3 shard/window helpers, a REST-based Vertex Spot submitter, and a Q3 RunManifest writer.
- Added `google-cloud-storage>=2.14` to dependencies for worker-side GCS access.
- Official Google docs checked for Spot custom training: use REST/Python scheduling strategy `SPOT` in `jobSpec.scheduling`; the current `gcloud ai custom-jobs create --help` did not expose a spot flag.
- Heavy-compute guard: the full fit sweep and kNN control will be launched only as Vertex custom jobs; no local full-sample fit/kNN execution.
- QA: `pytest -q` 35 passed in 46.11s.

## [2026-07-03T10:20:45Z] Q3/B-301-LAUNCH
- Cloud Build ID ef87d616-80ff-4ae8-9bb6-1b85d3ef7711 built image `us-central1-docker.pkg.dev/project-c779f701-1a49-4a58-b54/analogdex/worker:20260703-101702`; digest sha256:7e848950aea42e13e14b99f212f74221a2a5bb62fa01d399a1bd6d9fa28a0576.
- Wrote and uploaded RunManifest `manifest_q3_20260703T101954Z_fit.json` to `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- Dry-run request body confirmed `jobSpec.scheduling.strategy = SPOT`.
- Launched Vertex Spot fit sweep on n2-standard-16: projects/987318647780/locations/us-central1/customJobs/9220032828631154688.
- Args: `--task=fit-sweep`, snapshot `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/snapshots/q1_20260703T095527Z`, output `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z`.

## [2026-07-03T10:32:56Z] Q3/B-301-POLL
- 10-minute roll-up: fit job projects/987318647780/locations/us-central1/customJobs/9220032828631154688 remains JOB_STATE_PENDING.
- No Vertex compute spend accrues while pending. No local heavy computation started.

## [2026-07-03T10:41:44Z] Q3/B-301-RETRY1
- Fit job projects/987318647780/locations/us-central1/customJobs/9220032828631154688 failed with worker exit status 2 after provisioning.
- Cloud Logging showed `vertex_worker.py: error: unrecognized arguments: --snapshot-gcs-uri ... --out-gcs-prefix ...`.
- Root cause: worker parser did not pass unknown task-specific args through to the task script.
- Fix: switched `analogdex.infra.vertex_worker` to `parse_known_args()` and added parser pass-through test.
- QA after fix: `pytest -q` 36 passed in 48.57s.
- Rebuilt worker image with Cloud Build ID ae33b902-1635-434d-b1e8-da81421da2b0; image `us-central1-docker.pkg.dev/project-c779f701-1a49-4a58-b54/analogdex/worker:20260703-104144`; digest sha256:99483c2a0846c3c86d3a8f771f97774f0dfb9b5ac9829828d8e4ede0d80f884f.
- Relaunched Vertex Spot fit sweep on n2-standard-16: projects/987318647780/locations/us-central1/customJobs/8288069180742172672.

## [2026-07-03T10:58:11Z] Q3/B-301-POLL
- 10-minute roll-up: retry fit job projects/987318647780/locations/us-central1/customJobs/8288069180742172672 is JOB_STATE_RUNNING.
- GCS progress check found 19 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T11:07:37Z] Q3/B-301-POLL
- 20-minute roll-up: retry fit job projects/987318647780/locations/us-central1/customJobs/8288069180742172672 is still running.
- GCS progress check found 34 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T11:17:06Z] Q3/B-301-POLL
- 30-minute roll-up: retry fit job projects/987318647780/locations/us-central1/customJobs/8288069180742172672 is still running.
- GCS progress check found 48 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T11:26:23Z] Q3/B-301-POLL
- 40-minute roll-up: retry fit job projects/987318647780/locations/us-central1/customJobs/8288069180742172672 is still running.
- GCS progress check found 63 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T11:29:24Z] Q3/B-301-PARALLEL-RELAUNCH
- Cancelled monolithic retry job projects/987318647780/locations/us-central1/customJobs/8288069180742172672 to avoid multi-hour sequential runtime; terminal state JOB_STATE_CANCELLED at 2026-07-03T11:27:52Z.
- Rationale: shard outputs are resume-safe and existing files are skipped. Relaunched disjoint ticker groups after cancellation to avoid write races.
- Uploaded per-group manifests `manifest_q3_20260703T101954Z_fit_g1.json` through `fit_g4.json`.
- Launched Vertex Spot n2-standard-16 group jobs:
- g1 TSLA,NVDA,AAPL,MSFT,AMZN: projects/987318647780/locations/us-central1/customJobs/8734066281340207104.
- g2 AMD,META,GOOGL,AVGO,INTC: projects/987318647780/locations/us-central1/customJobs/9019481907724812288.
- g3 ADBE,PYPL,COIN,QCOM,MU: projects/987318647780/locations/us-central1/customJobs/8440769355607703552.
- g4 COST,TXN,CSCO,SPY,QQQ: projects/987318647780/locations/us-central1/customJobs/6839739688077492224.

## [2026-07-03T11:41:22Z] Q3/B-301-POLL
- 10-minute group-job roll-up: g1 and g3 are JOB_STATE_RUNNING; g2 and g4 remain JOB_STATE_PENDING.
- GCS progress check found 97 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T11:50:50Z] Q3/B-301-POLL
- 20-minute group-job roll-up: g1 and g3 are JOB_STATE_RUNNING; g2 and g4 remain JOB_STATE_PENDING.
- GCS progress check found 124 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T12:11:41Z] Q3/B-301-POLL
- 30-minute group-job roll-up: g1 and g3 are JOB_STATE_SUCCEEDED; g2 and g4 are JOB_STATE_RUNNING.
- GCS progress check found 183 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T12:21:21Z] Q3/B-301-POLL
- 40-minute group-job roll-up: g1 and g3 are JOB_STATE_SUCCEEDED; g2 and g4 are JOB_STATE_RUNNING.
- GCS progress check found 212 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T12:30:37Z] Q3/B-301-POLL
- 50-minute group-job roll-up: g1 and g3 are JOB_STATE_SUCCEEDED; g2 and g4 are JOB_STATE_RUNNING.
- GCS progress check found 240 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T12:39:56Z] Q3/B-301-POLL
- 60-minute group-job roll-up: g1 and g3 are JOB_STATE_SUCCEEDED; g2 and g4 are JOB_STATE_RUNNING.
- GCS progress check found 268 of expected 280 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- No local heavy computation started.

## [2026-07-03T12:47:34Z] Q3/B-301
- Fit sweep complete on Vertex Spot CPU; no local full-sample fit sweep run.
- Final GCS shard count: 280 of expected 280 `fit_*.parquet` files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- Terminal group job states: g1/g2/g3/g4 all JOB_STATE_SUCCEEDED.
- Failed first attempt: projects/987318647780/locations/us-central1/customJobs/9220032828631154688 (arg parser failure fixed).
- Cancelled monolithic retry after partial progress: projects/987318647780/locations/us-central1/customJobs/8288069180742172672.
- Post-task QA: `pytest -q` 36 passed in 29.02s.

## [2026-07-03T12:49:18Z] Q3/B-302-LAUNCH
- Wrote and uploaded RunManifest `manifest_q3_20260703T101954Z_knn.json` to `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z/`.
- Launched Vertex Spot raw-shape kNN window job on n2-standard-32: projects/987318647780/locations/us-central1/customJobs/1301367677574447104.
- Args: `--task=knn-windows`, snapshot `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/snapshots/q1_20260703T095527Z`, output `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T101954Z`.

## [2026-07-03T13:22:29Z] Q3/BUGFIX
- Q3 reconciliation failed for run q3_20260703T101954Z: fit/kNN shard counts existed, but row counts were lower than the original expected-session calculation.
- Root cause: old `symbolize_panel` and kNN window logic used nth present row position rather than actual `bar_idx`, shifting anchors in sessions with missing slots. This violated the registered anchor-slot semantics.
- Fix: `symbolize_panel`, `knn_windows_for_ticker`, leakage checks, and expected anchor counts now require actual `bar_idx` windows and actual in-session horizon bars.
- Added tests for missing-bar anchor behavior.
- Reran Q2 label sanity under corrected logic: PASS; rows 1546; none rate 0.00%; top label sigmoid 34.02%.
- Old Q3 artifacts under q3_20260703T101954Z are invalid for statistics and will not be used. New Q3 run id required.
- QA after fix: `pytest -q` 38 passed in 27.98s.

## [2026-07-03T13:26:50Z] Q3/RESUME
- Resumed from STATE.json phase Q3, last_completed_task B-201, budget_est_usd 0.81, active_jobs [].
- Reconciled Vertex jobs: no active AnalogDex jobs; one unrelated project job `agorasim-p3-iipr-named-v1-rerun1` was running and is not part of this protocol run.
- Working tree contains stale failed `docs/Q3_REPORT.md` from invalidated q3_20260703T101954Z; it will be overwritten after the corrected Q3 rerun.
- QA: `pytest -q` 38 passed in 27.70s.
- Verified command surfaces via `gcloud builds submit --help`, `gcloud storage cp --help`; Spot custom-job body uses REST `jobSpec.scheduling.strategy = "SPOT"`.

## [2026-07-03T13:31:30Z] Q3/B-301-RELAUNCH
- Built corrected worker image with Cloud Build: `us-central1-docker.pkg.dev/project-c779f701-1a49-4a58-b54/analogdex/worker:20260703-132735`; build id 0c52afa3-bf85-4270-a631-daea9ab8e260; status SUCCESS.
- New Q3 run id: q3_20260703T132735Z; old run q3_20260703T101954Z remains invalidated and unused.
- Wrote and uploaded RunManifests `manifest_q3_20260703T132735Z_fit_g1.json` through `fit_g4.json` to `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- Launched Vertex Spot n2-standard-16 fit jobs:
- g1 TSLA,NVDA,AAPL,MSFT,AMZN: projects/987318647780/locations/us-central1/customJobs/847207802651803648.
- g2 AMD,META,GOOGL,AVGO,INTC: projects/987318647780/locations/us-central1/customJobs/3240026579669090304.
- g3 ADBE,PYPL,COIN,QCOM,MU: projects/987318647780/locations/us-central1/customJobs/5458893821079191552.
- g4 COST,TXN,CSCO,SPY,QQQ: projects/987318647780/locations/us-central1/customJobs/2795296116466253824.
- Returned job specs confirm `jobSpec.scheduling.strategy = SPOT`; no local heavy computation started.

## [2026-07-03T13:43:57Z] Q3/B-301-POLL
- 10-minute corrected-run roll-up: g1 and g4 are JOB_STATE_RUNNING; g2 and g3 remain JOB_STATE_PENDING.
- GCS progress check found 31 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T13:53:48Z] Q3/B-301-POLL
- 20-minute corrected-run roll-up: g1 and g4 are JOB_STATE_RUNNING; g2 and g3 remain JOB_STATE_PENDING.
- GCS progress check found 49 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T14:03:14Z] Q3/B-301-POLL
- 30-minute corrected-run roll-up: g1 and g4 are JOB_STATE_RUNNING; g2 and g3 remain JOB_STATE_PENDING.
- GCS progress check found 67 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T14:13:00Z] Q3/B-301-POLL
- 40-minute corrected-run roll-up: g1 and g4 are JOB_STATE_RUNNING; g2 and g3 remain JOB_STATE_PENDING.
- GCS progress check found 84 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started; pending Spot jobs have not failed or expired, so no relaunch yet.

## [2026-07-03T14:22:37Z] Q3/B-301-POLL
- 50-minute corrected-run roll-up: g1 is JOB_STATE_SUCCEEDED; g3 and g4 are JOB_STATE_RUNNING; g2 remains JOB_STATE_PENDING.
- GCS progress check found 100 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T14:32:04Z] Q3/B-301-POLL
- 60-minute corrected-run roll-up: g1 is JOB_STATE_SUCCEEDED; g3 and g4 are JOB_STATE_RUNNING; g2 remains JOB_STATE_PENDING.
- GCS progress check found 112 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started; g2 is still a live Spot attempt, not a failed/expired retry.

## [2026-07-03T14:41:24Z] Q3/B-301-POLL
- 70-minute corrected-run roll-up: g1 is JOB_STATE_SUCCEEDED; g3 and g4 are JOB_STATE_RUNNING; g2 remains JOB_STATE_PENDING.
- GCS progress check found 124 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T14:50:45Z] Q3/B-301-POLL
- 80-minute corrected-run roll-up: g1 is JOB_STATE_SUCCEEDED; g3 and g4 are JOB_STATE_RUNNING; g2 remains JOB_STATE_PENDING.
- GCS progress check found 137 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T15:00:15Z] Q3/B-301-POLL
- 90-minute corrected-run roll-up: g1 is JOB_STATE_SUCCEEDED; g3 and g4 are JOB_STATE_RUNNING; g2 remains JOB_STATE_PENDING.
- GCS progress check found 150 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T15:09:38Z] Q3/B-301-POLL
- 100-minute corrected-run roll-up: g1 is JOB_STATE_SUCCEEDED; g3 and g4 are JOB_STATE_RUNNING; g2 remains JOB_STATE_PENDING.
- GCS progress check found 163 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T15:19:01Z] Q3/B-301-POLL
- 110-minute corrected-run roll-up: g1 is JOB_STATE_SUCCEEDED; g3 and g4 are JOB_STATE_RUNNING; g2 remains JOB_STATE_PENDING.
- GCS progress check found 175 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T15:28:27Z] Q3/B-301-POLL
- 120-minute corrected-run roll-up: g1 is JOB_STATE_SUCCEEDED; g3 and g4 are JOB_STATE_RUNNING; g2 remains JOB_STATE_PENDING.
- GCS progress check found 187 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T15:38:05Z] Q3/B-301-POLL
- 130-minute corrected-run roll-up: g1 and g3 are JOB_STATE_SUCCEEDED; g2 and g4 are JOB_STATE_RUNNING.
- GCS progress check found 202 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- A light GCS name-count confirmed ticker partitioning was correct; no local heavy computation started.

## [2026-07-03T15:49:46Z] Q3/B-301-POLL
- 140-minute corrected-run roll-up: g1 and g3 are JOB_STATE_SUCCEEDED; g2 and g4 are JOB_STATE_RUNNING.
- GCS progress check found 224 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started.

## [2026-07-03T15:59:08Z] Q3/B-301-POLL
- 150-minute corrected-run roll-up: g1 and g3 are JOB_STATE_SUCCEEDED; g2 and g4 are JOB_STATE_RUNNING.
- GCS progress check found 241 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started; all jobs remain under the 4-hour per-job cap.

## [2026-07-03T16:13:05Z] Q3/B-301-POLL
- 170-minute corrected-run roll-up: g1 and g3 are JOB_STATE_SUCCEEDED; g2 and g4 are JOB_STATE_RUNNING.
- GCS progress check found 267 `fit_*.parquet` shard files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- No local heavy computation started; all jobs remain under the 4-hour per-job cap.

## [2026-07-03T16:22:00Z] Q3/B-301
- Corrected fit sweep complete on Vertex Spot CPU; no local full-sample fit sweep run.
- Final corrected GCS shard count: 280 of expected 280 `fit_*.parquet` files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- Terminal group job states: g1/g2/g3/g4 all JOB_STATE_SUCCEEDED.
- Job wall hours for budget ledger: g1 0.79, g2 0.78, g3 1.19, g4 2.68 at $0.25/hr assumption; cumulative Vertex estimate now 2.18.
- Post-task QA: `pytest -q` 38 passed in 31.42s.

## [2026-07-03T16:25:06Z] Q3/B-302-LAUNCH
- Wrote and uploaded RunManifest `manifest_q3_20260703T132735Z_knn.json` to `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- Launched Vertex Spot raw-shape kNN window job on n2-standard-32: projects/987318647780/locations/us-central1/customJobs/4285055207265533952.
- Args: `--task=knn-windows`, snapshot `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/snapshots/q1_20260703T095527Z`, output `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z`.
- Returned job spec confirms `jobSpec.scheduling.strategy = SPOT`; no local heavy computation started.

## [2026-07-03T16:33:00Z] Q3/B-302
- Raw-shape kNN control complete on Vertex Spot CPU; no local kNN heavy computation run.
- Job projects/987318647780/locations/us-central1/customJobs/4285055207265533952 reached JOB_STATE_SUCCEEDED; wall hours 0.08 at $0.50/hr assumption; cumulative Vertex estimate now 2.22.
- Final GCS kNN shard count: 20 of expected 20 `knn_*.parquet` files under `gs://project-c779f701-1a49-4a58-b54-analogdex/analogdex/shards/q3_20260703T132735Z/`.
- Q3 reconciliation PASS: expected fit shards 280, actual fit shards 280; expected kNN ticker shards 20, actual kNN ticker shards 20; expected/actual fit rows 69,665; expected/actual kNN rows 69,665; zero missing or mismatched shards.
- Reread QC_AUDIT.md Master Checklist at gate: N-14 Vertex-CPU/manifests/budget now PASS for Q3; N-04 same-session/leakage remains PASS under corrected bar-index geometry; no negative deltas.
- Post-task QA: `pytest -q` 38 passed in 26.89s.

## [2026-07-03T16:36:00Z] Q4/B-401
- Confirmed `docs/TRIALS.md` has exactly 13 registered trial rows before computing any Q4 in-sample statistic.
- Rows 1-9 are dictionary configs, row 10 raw-shape kNN control, rows 11-13 momentum/AR(1)/HKS baselines; placebo remains a validity check and is not selectable.
- No Q4 statistics computed before this entry.
- Post-task QA: `pytest -q` 38 passed in 34.21s.

## [2026-07-03T16:47:00Z] Q4/B-402-PREP
- Implemented shared Q4/Q5 evaluation helpers plus `scripts/q4_cpcv_eval.py` and `scripts/q5_holdout_once.py`.
- Added unit tests for registered trial counting, actual-`bar_idx` momentum geometry, non-overlap execution, and cost-aware daily scoring.
- QA before Q4 statistics: `pytest -q` 42 passed in 29.42s.
- No Q4 statistics computed before this implementation QA entry.

## [2026-07-03T17:10:00Z] Q4/B-402-B-403
- Ran `scripts/q4_cpcv_eval.py` from corrected Q3 artifacts `data/shards/q3_20260703T132735Z`.
- CPCV completed 15 splits and wrote `docs/Q4_CV_REPORT.md` plus `docs/Q4_CV_SUMMARY.json`.
- Registered trial medians were produced for all 13 rows; placebo was reported separately.
- Selected Protocol dictionary winner for Q5: trial 6 `dictionary_k2_h24`, median net Sharpe -14.0389.
- Q5 DSR input variance across the 13 CV-median Sharpes: 77.840236.
- Weak/negative CV performance is not a kill; per PLAN, Q5 runs once regardless.
- Post-task QA: `pytest -q` 42 passed in 28.56s.

## [2026-07-03T17:35:00Z] Q5/B-501-B-502
- Ran one-shot holdout with frozen Q4 winner trial 6 `dictionary_k2_h24` over 2025-07-01 to 2026-06-30.
- Wrote `docs/RESULTS.md` and `docs/RESULTS_SUMMARY.json`.
- Holdout criteria: IC -0.0124 with 95% CI [-0.0352, 0.0105] failed; DM vs momentum passed (p=0.0000) but DM vs AR(1) failed (p=0.6290); DSR 0.0000 failed; net total return -0.5469 failed vs SPY buy-and-hold 0.2225.
- Verdict: PARKED-CONFIRMED. This is a successful protocol completion and not a failure.
- Repro gate: reran Q4 and Q5 into `runs/repro/`; `docs/Q4_CV_SUMMARY.json` exactly matched `runs/repro/Q4_CV_SUMMARY.json`; `docs/RESULTS_SUMMARY.json` exactly matched `runs/repro/RESULTS_SUMMARY.json`.
- Vertex reconciliation at end: no active AnalogDex Vertex jobs pending/running.
- Final budget estimate: 2.22, below the 10.00 hard stop.
- Final QA: `pytest -q` 42 passed in 29.62s.
- Closing state: Q0 through Q5 complete; no remaining protocol tasks. If this thread must resume, re-paste this same prompt and continue from STATE.json verdict PARKED-CONFIRMED.
