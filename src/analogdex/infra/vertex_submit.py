"""Vertex custom-job request builders."""
from __future__ import annotations


def build_custom_job_body(display_name: str, image_uri: str, machine_type: str, args: list[str]) -> dict:
    return {
        "displayName": display_name,
        "jobSpec": {
            "workerPoolSpecs": [
                {
                    "machineSpec": {"machineType": machine_type},
                    "replicaCount": 1,
                    "containerSpec": {"imageUri": image_uri, "args": args},
                }
            ],
            "scheduling": {"strategy": "SPOT"},
        },
    }
