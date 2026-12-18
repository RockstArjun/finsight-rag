# Tasks: AI Observability (Module 5)

- [x] **M5-01** Create `codex/module-5-ai-observability` branch and `specs/006-ai-observability/` Spec Kit docs.
- [x] **M5-02** Create `src/finsight/observability/models.py` and `redaction.py`.
- [x] **M5-03** Create `src/finsight/observability/citation_validator.py` and `context.py` (`TraceRecorder` + OTLP payload & best-effort export).
- [x] **M5-04** Create `src/finsight/observability/repository.py` and `postgres_store.py` (`finsight` DB tables with `table_prefix`).
- [x] **M5-05** Create `src/finsight/observability/service.py` and `__init__.py`.
- [x] **M5-06** Update `src/finsight/enterprise/security.py` RBAC with `observability:read` / `observability:manage` and create `src/finsight/api/observability.py`.
- [x] **M5-07** Add `X-Correlation-ID` HTTP middleware in `src/finsight/api/main.py` and telemetry schemas in `schemas.py`.
- [x] **M5-08** Add `/api/v1/observability/*` routes in `src/finsight/api/routes.py`.
- [x] **M5-09** Instrument `search`, `stream_research_chat`, `start_agent_run`, and `AgentRun` in `services.py` and `engine.py`.
- [x] **M5-10** Extend React types & API client (`web/src/shared/api/`).
- [x] **M5-11** Build React `ObservabilityPage`, wire `AppShell`, `App`, `styles.css`, and add React UI tests.
- [x] **M5-12** Add `tests/unit/test_observability_core.py` and `tests/unit/test_observability_postgres_store.py`.
- [x] **M5-13** Add `tests/security/test_observability_isolation.py`.
- [x] **M5-14** Add `tests/integration/test_observability_postgres.py` (`m5_test_*` in `finsight`) and update `.github/workflows/ci.yml` + `tests/unit/conftest.py`.
- [x] **M5-15** Document Module 5 in `docs/modules/MODULE_5_AI_OBSERVABILITY.md`, update `docs/CURRENT_STATE.md` & `README.md`, and run all backend/DB/frontend checks.
