PYTHON ?= python
.PHONY: setup up migrate lint test config dry-run
setup:
	$(PYTHON) -m pip install -e ".[dev]"
	$(PYTHON) -m pre_commit install
up:
	docker compose up -d postgres dashboard
migrate:
	$(PYTHON) -m alembic upgrade head
lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .
	$(PYTHON) -m mypy
test:
	$(PYTHON) -m pytest -q
config:
	$(PYTHON) -m bc02.cli config
dry-run:
	$(PYTHON) -m bc02.cli dry-run
