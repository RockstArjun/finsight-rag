.PHONY: up ingest eval api ui test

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
