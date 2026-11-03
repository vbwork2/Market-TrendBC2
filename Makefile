PYTHON ?= python
.PHONY: setup up migrate lint test config dry-run crawl process live report openai-check embedding-check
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
crawl:
	$(PYTHON) -m bc02.cli crawl $(CRAWL_ARGS)
process:
	$(PYTHON) -m bc02.cli process $(CRAWL_ARGS)
live:
	$(PYTHON) -m bc02.cli live $(CRAWL_ARGS)
report:
	$(PYTHON) -m bc02.cli report $(CRAWL_ARGS)
openai-check:
	$(PYTHON) -m bc02.cli openai-check
embedding-check:
	$(PYTHON) -m bc02.cli embedding-check
