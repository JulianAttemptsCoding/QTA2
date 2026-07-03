"""Small Google Cloud Storage helpers for Vertex workers."""
from __future__ import annotations

from pathlib import Path

from google.cloud import storage


def parse_gs_uri(uri: str) -> tuple[str, str]:
    if not uri.startswith("gs://"):
        raise ValueError(f"not a gs:// URI: {uri}")
    rest = uri[5:]
    bucket, _, name = rest.partition("/")
    if not bucket:
        raise ValueError(f"missing bucket in URI: {uri}")
    return bucket, name


def gcs_join(prefix: str, *parts: str) -> str:
    return prefix.rstrip("/") + "/" + "/".join(str(p).strip("/") for p in parts)


def blob_exists(uri: str) -> bool:
    bucket_name, blob_name = parse_gs_uri(uri)
    return storage.Client().bucket(bucket_name).blob(blob_name).exists()


def download_blob(uri: str, dest: Path) -> Path:
    bucket_name, blob_name = parse_gs_uri(uri)
    dest.parent.mkdir(parents=True, exist_ok=True)
    storage.Client().bucket(bucket_name).blob(blob_name).download_to_filename(dest)
    return dest


def upload_file(src: Path, uri: str) -> None:
    bucket_name, blob_name = parse_gs_uri(uri)
    storage.Client().bucket(bucket_name).blob(blob_name).upload_from_filename(src)
