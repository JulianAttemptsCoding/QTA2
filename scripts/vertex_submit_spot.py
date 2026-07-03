"""Submit a Vertex AI custom job with Spot scheduling via REST."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

import requests
from analogdex.infra.vertex_submit import build_custom_job_body


def access_token() -> str:
    cmd = subprocess.list2cmdline(["gcloud", "auth", "print-access-token"])
    return subprocess.check_output(cmd, shell=True, text=True).strip()


def submit(project: str, region: str, body: dict) -> dict:
    url = f"https://{region}-aiplatform.googleapis.com/v1/projects/{project}/locations/{region}/customJobs"
    resp = requests.post(
        url,
        headers={"Authorization": f"Bearer {access_token()}", "Content-Type": "application/json; charset=utf-8"},
        data=json.dumps(body),
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Submit Vertex Spot custom job")
    parser.add_argument("--project", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--display-name", required=True)
    parser.add_argument("--image-uri", required=True)
    parser.add_argument("--machine-type", required=True)
    parser.add_argument("--arg", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    body = build_custom_job_body(args.display_name, args.image_uri, args.machine_type, args.arg)
    if args.dry_run:
        print(json.dumps(body, indent=2, sort_keys=True))
        return 0
    print(json.dumps(submit(args.project, args.region, body), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
