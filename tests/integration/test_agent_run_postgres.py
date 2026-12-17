"""Live PostgreSQL run-store test; enable with FINSIGHT_TEST_DATABASE_URL.

Uses an isolated ``agent_runs_test`` table inside the configured database so the
application's ``agent_runs`` table is never modified.

Example:
    FINSIGHT_TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finsight \
        PYTHONPATH=src pytest -q tests/integration/test_agent_run_postgres.py
"""

import os

import pytest

from finsight.runtime.engine import INTERRUPTED_ERROR, AgentRunStore, AgentRuntime, RunRequest

DSN = os.getenv("FINSIGHT_TEST_DATABASE_URL", "")
TEST_TABLE = "agent_runs_test"
pytestmark = pytest.mark.skipif(
    not DSN, reason="set FINSIGHT_TEST_DATABASE_URL to a PostgreSQL database URL"
)


@pytest.fixture
def repository():
    from finsight.runtime.postgres_store import PostgresRunRepository

    repo = PostgresRunRepository(DSN, table_name=TEST_TABLE)
    with repo._cursor() as cur:
        cur.execute(f"TRUNCATE {TEST_TABLE}")
    try:
        yield repo
    finally:
        with repo._cursor() as cur:
            cur.execute(f"DROP TABLE IF EXISTS {TEST_TABLE}")
        repo.close()


def search(query, mode, top_k, filters):
    return {"results": [{"chunk_id": "ev-1", "text": "Revenue was 100.",
                         "metadata": {"ticker": filters.get("ticker", "ACME")}}]}


def test_completed_run_round_trips_through_postgres(repository):
    from finsight.runtime.postgres_store import PostgresRunRepository

    store = AgentRunStore(repository)
    request = RunRequest(
        "comparison", "Compare revenue", scopes=({"ticker": "AAA"}, {"ticker": "BBB"}),
        calculations=({"tool": "calculate_growth_rate", "start_value": 80, "end_value": 100},),
    )
    run, created = store.create(request, "pg-roundtrip")
    assert created
    AgentRuntime(search, lambda *_: "Revenue was 100 [ID ev-1].").execute(run)
    store.release(run.run_id)

    fresh_repo = PostgresRunRepository(DSN, table_name=TEST_TABLE)
    try:
        fresh = AgentRunStore(fresh_repo)
        loaded = fresh.get(run.run_id)
        original, reloaded = run.snapshot(), loaded.snapshot()
        for key in ("run_id", "workflow", "query", "status", "trace", "evidence", "calculations",
                    "answer", "error"):
            assert reloaded[key] == original[key], key
        assert reloaded["updated_at"] == pytest.approx(original["updated_at"], abs=1e-3)
        assert [item["scope"] for item in loaded.evidence] == [{"ticker": "AAA"}, {"ticker": "BBB"}]
        assert loaded.calculations[0]["result_percent"] == 25
        duplicate, created_again = fresh.create(request, "pg-roundtrip")
        assert not created_again and duplicate.run_id == run.run_id
        with pytest.raises(ValueError):
            fresh.create(RunRequest("research", "different"), "pg-roundtrip")
        assert fresh.get("not-a-uuid") is None
        assert fresh.get("00000000-0000-0000-0000-000000000000") is None
    finally:
        fresh_repo.close()


def test_unfinished_runs_are_failed_on_restart(repository):
    from finsight.runtime.postgres_store import PostgresRunRepository

    store = AgentRunStore(repository)
    run, _ = store.create(RunRequest("research", "What is revenue?"), "pg-crash")
    run.transition("running")

    restarted_repo = PostgresRunRepository(DSN, table_name=TEST_TABLE)
    try:
        loaded = AgentRunStore(restarted_repo).get(run.run_id)
        assert loaded.status == "failed"
        assert loaded.error == INTERRUPTED_ERROR
        assert loaded.trace[-1]["phase"] == "interrupted"
    finally:
        restarted_repo.close()
