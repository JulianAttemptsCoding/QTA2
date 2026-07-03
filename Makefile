.PHONY: setup test smoke gate-data
setup:
	pip install -e ".[dev]"
test:
	pytest -q
smoke:
	python scripts/q2_fit_smoke.py
gate-data:
	python scripts/q0_gate_data.py
