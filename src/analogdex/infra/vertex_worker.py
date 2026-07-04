"""CPU-only Vertex worker entrypoint.

Q0 uses the lightweight probe task to verify that the Cloud Build image can start
as a Vertex custom job. Q3 will call the dedicated fit/kNN scripts from this same
image; no GPU or LLM dependency is present.
"""
from __future__ import annotations

import argparse
import json
import platform
import runpy
import time

import analogdex


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AnalogDex Vertex CPU worker")
    parser.add_argument("--task", choices=["probe", "fit-sweep", "knn-windows", "shape-transition"], default="probe")
    parser.add_argument("--sleep-seconds", type=int, default=300)
    return parser


def run_probe(sleep_seconds: int) -> int:
    payload = {
        "task": "probe",
        "analogdex_version": analogdex.__version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "sleep_seconds": sleep_seconds,
        "compute_policy": "vertex-cpu-only",
    }
    print(json.dumps(payload, sort_keys=True), flush=True)
    if sleep_seconds > 0:
        time.sleep(sleep_seconds)
    print("ANALOGDEX_VERTEX_PROBE: PASS", flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    args, task_args = build_parser().parse_known_args(argv)
    if args.task == "probe":
        return run_probe(args.sleep_seconds)
    if args.task == "fit-sweep":
        sys_argv = ["scripts/q3_fit_sweep.py", *task_args]
        import sys
        old = sys.argv
        try:
            sys.argv = sys_argv
            runpy.run_path("scripts/q3_fit_sweep.py", run_name="__main__")
        finally:
            sys.argv = old
        return 0
    if args.task == "knn-windows":
        sys_argv = ["scripts/q3_knn_windows.py", *task_args]
        import sys
        old = sys.argv
        try:
            sys.argv = sys_argv
            runpy.run_path("scripts/q3_knn_windows.py", run_name="__main__")
        finally:
            sys.argv = old
        return 0
    if args.task == "shape-transition":
        sys_argv = ["scripts/shape_transition_vertex_worker.py", *task_args]
        import sys
        old = sys.argv
        try:
            sys.argv = sys_argv
            runpy.run_path("scripts/shape_transition_vertex_worker.py", run_name="__main__")
        finally:
            sys.argv = old
        return 0
    raise AssertionError(f"unhandled task {args.task}")


if __name__ == "__main__":
    raise SystemExit(main())
