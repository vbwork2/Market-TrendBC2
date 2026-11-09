PYTHON ?= python
PYTEST_ARGS ?= --basetemp=data/pytest
.PHONY: setup up up-full migrate lint test config dry-run crawl crawl-loop crawl-status filter process live report report-status openai-check embedding-check browser-setup eda evaluation-prepare evaluation-import evaluate ranking-evaluate source-audit
setup:
	$(PYTHON) -m pip install -e ".[dev]"
	$(PYTHON) -m pre_commit install
# Optional: Playwright and Chromium for sources with render_js: true.
browser-setup:
	$(PYTHON) -m pip install -e ".[browser]"
	$(PYTHON) -m playwright install chromium
up:
	docker compose up -d postgres dashboard
# Full local pilot, including the CPU embedding service and weekly scheduler.
up-full:
	docker compose -f docker-compose.yml -f compose.embedding.yml up -d --build
migrate:
	$(PYTHON) -m alembic upgrade head
lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .
	$(PYTHON) -m mypy
test:
	$(PYTHON) -m pytest -q $(PYTEST_ARGS)
config:
	$(PYTHON) -m bc02.cli config
# Read-only diagnostics; never migrate, collect, process or send email.
eda:
	$(PYTHON) -m bc02.cli eda
evaluation-prepare:
	$(PYTHON) -m bc02.cli evaluation-prepare
evaluation-import:
	$(PYTHON) -m bc02.cli evaluation-import $(EVALUATION_ARGS)
evaluate:
	$(PYTHON) -m bc02.cli evaluate $(EVALUATION_ARGS)
ranking-evaluate:
	$(PYTHON) -m bc02.pipeline.ranking_evaluation $(EVALUATION_ARGS)
source-audit:
	$(PYTHON) -m bc02.cli source-audit
dry-run:
	$(PYTHON) -m bc02.cli dry-run
crawl:
	$(PYTHON) -m bc02.cli crawl
# Continuous collection: one poll now, then every crawler.poll_interval_minutes.
crawl-loop:
	$(PYTHON) -m bc02.cli crawl-loop
crawl-status:
	$(PYTHON) -m bc02.cli crawl-status
process:
	$(PYTHON) -m bc02.cli process
filter:
	$(PYTHON) -m bc02.cli filter $(FILTER_ARGS)
live:
	$(PYTHON) -m bc02.cli live
report:
	$(PYTHON) -m bc02.cli report
report-status:
	$(PYTHON) -m bc02.cli report-status
openai-check:
	$(PYTHON) -m bc02.cli openai-check
embedding-check:
	$(PYTHON) -m bc02.cli embedding-check
