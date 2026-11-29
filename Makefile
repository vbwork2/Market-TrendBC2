PYTHON ?= python
PYTEST_ARGS ?= --basetemp=data/pytest
.PHONY: watch-recheck entity-suggest topic-summaries cluster-label-export cluster-evaluate
.PHONY: setup build up up-full migrate lint test config dry-run crawl crawl-loop crawl-status filter process translate index chat chat-terminal backfill-crawl backfill-periods live report report-status openai-check embedding-check browser-setup eda evaluation-prepare evaluation-import evaluate ranking-evaluate ranking-llm-label ranking-feedback ranking-benchmark source-audit llm-diagnose survey-design survey-import survey-fit survey-llm
setup:
	$(PYTHON) -m pip install -e ".[dev]"
	$(PYTHON) -m pre_commit install
# Optional: Playwright and Chromium for sources with render_js: true.
browser-setup:
	$(PYTHON) -m pip install -e ".[browser]"
	$(PYTHON) -m playwright install chromium
# Rebuild every time: the image bakes src/ and config/, and run 6bfb59db (11/11) processed
# with a stale image that still had the ranking weights replaced on 10/11.
# `docker compose up --build` on Compose 5.5 builds through bake and stops with
# "additional privileges requested: pass --allow=fs.read=Dockerfile" (19/11/2026), so the
# application image is built once and tagged for both services.
build:
	docker build -t project-dashboard:latest -t project-pipeline:latest .
up: build
	docker compose up -d --no-build postgres dashboard
# Full local pilot, including the CPU embedding service and weekly scheduler.
up-full: build
	docker compose -f docker-compose.yml -f compose.embedding.yml up -d --no-build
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
cluster-label-export:
	$(PYTHON) -m bc02.cli cluster-label-export $(CLUSTER_ARGS)
cluster-evaluate:
	$(PYTHON) -m bc02.cli cluster-evaluate $(CLUSTER_ARGS)
ranking-evaluate:
	$(PYTHON) -m bc02.pipeline.ranking_evaluation $(EVALUATION_ARGS)
# E5 with AI proxy grades instead of human judges (real OpenAI calls, capped by
# ranking_labels.max_cost_usd). Results are llm_proxy and never eligible for D3.
ranking-llm-label:
	$(PYTHON) -m bc02.pipeline.ranking_labels $(EVALUATION_ARGS)
# Read-only: dashboard feedback on published stories -> E5 items.jsonl (label_origin feedback).
ranking-feedback:
	$(PYTHON) -m bc02.pipeline.ranking_feedback $(EVALUATION_ARGS)
# Offline: fixed candidate weights scored on graded lists and survey answers (minimax regret).
ranking-benchmark:
	$(PYTHON) -m bc02.pipeline.ranking_benchmark $(EVALUATION_ARGS)
source-audit:
	$(PYTHON) -m bc02.cli source-audit
# Read-only: why stories of the latest real processing run were held.
llm-diagnose:
	$(PYTHON) -m bc02.cli llm-diagnose $(DIAGNOSE_ARGS)
# Ranking preference survey (E5): pairwise tasks for business users, then a Bradley-Terry fit.
survey-design:
	$(PYTHON) -m bc02.pipeline.preference_survey design $(SURVEY_ARGS)
# Survey page answers exported as JSON (one file per viewer) -> responses CSV with R01 codes.
survey-import:
	$(PYTHON) -m bc02.pipeline.preference_survey import $(SURVEY_ARGS)
survey-fit:
	$(PYTHON) -m bc02.pipeline.preference_survey fit $(SURVEY_ARGS)
# AI proxy respondents (real OpenAI calls, capped by ranking_survey.llm_max_cost_usd).
survey-llm:
	$(PYTHON) -m bc02.pipeline.llm_survey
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
# Backfill: fetch links up to BACKFILL_DAYS old once, then rebuild past weekly periods
# oldest first (real OpenAI calls, no email).
BACKFILL_DAYS ?= 84
BACKFILL_WEEKS ?= 12
backfill-crawl:
	$(PYTHON) -m bc02.cli crawl --backfill-days $(BACKFILL_DAYS)
backfill-periods:
	$(PYTHON) -m bc02.cli backfill-periods --weeks $(BACKFILL_WEEKS)
filter:
	$(PYTHON) -m bc02.cli filter $(FILTER_ARGS)
# Translate foreign text of published periods (real OpenAI calls, within the llm run budget).
translate:
	$(PYTHON) -m bc02.cli translate $(TRANSLATION_ARGS)
# Chatbot index of published stories and their article chunks (real BGE-M3; safe to rerun).
index:
	$(PYTHON) -m bc02.cli index
watch-recheck:
	$(PYTHON) -m bc02.cli watch-recheck $(WATCH_ARGS)
entity-suggest:
	$(PYTHON) -m bc02.cli entity-suggest
topic-summaries:
	$(PYTHON) -m bc02.cli topic-summaries $(SUMMARY_ARGS)
# One chatbot question: make chat CHAT_USER=lan Q="Kỳ này có tin gì mới về ở cữ?"
chat:
	$(PYTHON) -m bc02.cli chat --user "$(CHAT_USER)" --question "$(Q)"
# Interactive chatbot test in the terminal: same answer path as the dashboard, read-only DB.
chat-terminal:
	$(PYTHON) scripts/chat_terminal.py $(CHAT_ARGS)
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
