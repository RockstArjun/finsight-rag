.PHONY: up ingest eval api ui test test-coverage web-test web-coverage web-check

up:
	docker compose up -d

ingest:
	python scripts/ingest_filings.py

eval:
	python scripts/run_eval.py

api:
	uvicorn finsight.api.main:app --reload

ui:
	streamlit run ui/streamlit_app.py

test:
	pytest -q

test-coverage:
	pytest -q --cov=src/finsight --cov-branch --cov-report=term-missing --cov-report=xml

web-test:
	cd web && npm test

web-coverage:
	cd web && npm run test:coverage

web-check:
	cd web && npm run typecheck && npm run lint && npm run build
