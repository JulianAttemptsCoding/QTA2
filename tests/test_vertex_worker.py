from analogdex.infra.vertex_worker import build_parser, main


def test_vertex_worker_probe_fast(capsys):
    assert main(["--task", "probe", "--sleep-seconds", "0"]) == 0
    out = capsys.readouterr().out
    assert "vertex-cpu-only" in out
    assert "ANALOGDEX_VERTEX_PROBE: PASS" in out


def test_vertex_worker_parser_defaults():
    args = build_parser().parse_args([])
    assert args.task == "probe"
    assert args.sleep_seconds == 300
