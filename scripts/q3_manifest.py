"""Write and optionally upload a Q3 RunManifest before launching Vertex jobs."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from analogdex.infra import RunManifest


def _git_commit() -> str:
    return subprocess.check_output("git rev-parse HEAD", shell=True, text=True).strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create Q3 run manifest")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--phase", required=True)
    parser.add_argument("--config", default="configs/dictionary.yaml")
    parser.add_argument("--snapshot-manifest", default="data/snapshots/SNAPSHOT_MANIFEST.json")
    parser.add_argument("--out-dir", default="runs/manifests")
    parser.add_argument("--upload-gcs-prefix", default="")
    args = parser.parse_args(argv)

    snapshot_payload = json.loads(Path(args.snapshot_manifest).read_text(encoding="utf-8"))
    snapshot_hashes = {f["relative_path"]: f["sha256"] for f in snapshot_payload["files"]}
    manifest = RunManifest.create(
        args.run_id,
        args.phase,
        Path(args.config),
        persona_bank_hash="n/a",
        prompt_hashes={},
        model_ids=[],
        seed=11,
        data_snapshot_hashes=snapshot_hashes,
        notes=f"code_commit={_git_commit()} snapshot_run_id={snapshot_payload['run_id']}",
    )
    path = manifest.write(Path(args.out_dir))
    print(path)
    if args.upload_gcs_prefix:
        dest = args.upload_gcs_prefix.rstrip("/") + "/" + path.name
        cmd = subprocess.list2cmdline(["gcloud", "storage", "cp", str(path), dest])
        subprocess.run(cmd, shell=True, check=True)
        print(dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
