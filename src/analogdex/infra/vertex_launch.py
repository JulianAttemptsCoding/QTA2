"""Vertex AI CPU custom-job launcher SKELETON (project rule: heavy compute on
Vertex; this project needs NO GPU — the two heavy steps are the dictionary fit
sweep and the raw-shape kNN baseline, both embarrassingly parallel CPU work).

Intended shape (verify flags with `gcloud ai custom-jobs create --help` at Q0):
  machine: n2-standard-16 (fit sweep) / n2-standard-32 (kNN baseline), spot,
  container: Artifact Registry image built by Cloud Build from docker/Dockerfile,
  args: --task {fit|knn} --shard i/N --gcs gs://<bucket>/analogdex
Jobs are resume-safe: each shard writes runs/<run_id>/shard_i.parquet to GCS and
skips shards whose output already exists. Estimated total spend: < $3.
"""
