"""Read-only held-story breakdown for real processing runs."""

import pytest
from test_llm_repair import TriageLLM
from test_process import process, seed

from bc02.adapters.clients import FakeLLMClient
from bc02.config import load_config
from bc02.pipeline.llm_diagnostics import diagnose, write_report
from bc02.pipeline.runner import run_fixture


def test_diagnose_counts_held_reasons_per_scope(engine, tmp_path) -> None:
    seed(engine)
    run_id = process(engine, llm=FakeLLMClient())
    report = diagnose(engine, load_config())
    assert report["run_id"] == run_id
    for scope in report["scopes"].values():
        assert scope["held"] == scope["enrichments"] > 0 and scope["valid"] == 0
        assert scope["held_by_reason"] == {"local_validation": scope["held"]}
        assert scope["held_by_language"] == {"vi": scope["held"]}
        assert scope["held_rate"] == 1.0
    assert write_report(report, tmp_path).is_file()


def test_diagnose_lists_repair_problems(engine) -> None:
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from bc02.db.models import EnrichmentRun

    seed(engine)
    process(engine, llm=FakeLLMClient())
    with Session(engine) as session:
        row = session.scalars(select(EnrichmentRun)).first()
        assert row is not None
        audit = [{"stage": "extraction", "failure_code": "claim_text_mismatch", "problems": ["x"]}]
        row.result = {**row.result, "audit": audit}
        session.commit()
        scope = row.domain_id
    examples = diagnose(engine, load_config())["scopes"][scope]["problem_examples"]
    assert examples[0]["failure_code"] == "claim_text_mismatch" and examples[0]["problems"] == ["x"]


def test_diagnose_separates_triage_from_held(engine) -> None:
    seed(engine)
    run_id = process(engine, llm=TriageLLM(0))
    report = diagnose(engine, load_config(), run_id)
    for scope in report["scopes"].values():
        assert scope["triage_rejected"] > 0 and scope["held"] == 0
        assert scope["held_rate"] is None


def test_diagnose_refuses_fixture_runs(engine) -> None:
    fixture_run = run_fixture(engine, load_config())
    with pytest.raises(ValueError, match="No real processing run"):
        diagnose(engine, load_config())
    with pytest.raises(ValueError, match="No real processing run"):
        diagnose(engine, load_config(), fixture_run)
