.PHONY: dev fmt lint typecheck test ci recreate-venv

PYTHON ?= python3.11

dev:
	$(PYTHON) -m venv .venv && . .venv/bin/activate && pip install -e '.[dev]'
fmt:
	ruff format .
lint:
	ruff check .
typecheck:
	mypy src tests
test:
	pytest -q
ci: fmt lint typecheck test

recreate-venv:
	rm -rf .venv
	$(MAKE) dev
