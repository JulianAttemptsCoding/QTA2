from analogdex.infra.vertex_worker import build_parser, main


def test_vertex_worker_probe_fast(capsys):
    assert main(["--task", "probe", "--sleep-seconds", "0"]) == 0
    out = capsys.readouterr().out
    assert "vertex-cpu-only" in out
    assert "ANALOGDEX_VERTEX_PROBE: PASS" in out


def test_vertex_worker_parser_defaults():
    args, rest = build_parser().parse_known_args([])
    assert args.task == "probe"
    assert args.sleep_seconds == 300
    assert rest == []


def test_vertex_worker_parser_passes_task_args():
    args, rest = build_parser().parse_known_args(
        ["--task=shape-transition", "--snapshot-gcs-uri=gs://b/s", "--out-gcs-prefix=gs://b/o"]
    )
    assert args.task == "shape-transition"
    assert rest == ["--snapshot-gcs-uri=gs://b/s", "--out-gcs-prefix=gs://b/o"]
