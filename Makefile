.PHONY: up ingest eval api worker migrate test test-coverage web-test web-coverage web-check infra-up infra-down loadtest backup restore stack-up stack-up-local stack-down stack-down-deep

up:
	docker compose up -d

stack-up:
	bash scripts/stack_up.sh

stack-up-local:
	bash scripts/stack_up.sh --local

stack-down:
	bash scripts/stack_down.sh

stack-down-deep:
	bash scripts/stack_down.sh --deep

ingest:
	python scripts/ingest_filings.py

eval:
	python scripts/run_eval.py

api:
	uvicorn finsight.api.main:app --reload

worker:
	python -m finsight.jobs.worker

migrate:
	python scripts/migrate.py up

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

infra-up:
	docker run --rm --add-host=host.docker.internal:host-gateway -v "$(CURDIR)/infra/terraform:/tf" -w /tf hashicorp/terraform:1.9 init -no-color
	docker run --rm --add-host=host.docker.internal:host-gateway -v "$(CURDIR)/infra/terraform:/tf" -w /tf hashicorp/terraform:1.9 apply -auto-approve -var-file=envs/floci.tfvars -no-color

infra-down:
	docker run --rm --add-host=host.docker.internal:host-gateway -v "$(CURDIR)/infra/terraform:/tf" -w /tf hashicorp/terraform:1.9 destroy -auto-approve -var-file=envs/floci.tfvars -no-color

loadtest:
	docker run --rm --add-host=host.docker.internal:host-gateway -v "$(CURDIR)/loadtest/k6:/scripts:ro" -e BASE_URL="$${BASE_URL:-http://host.docker.internal:8001}" -e API_KEY="$${API_KEY:-}" -e AUTH_EMAIL="$${AUTH_EMAIL:-}" -e AUTH_PASSWORD="$${AUTH_PASSWORD:-}" grafana/k6:0.57.0 run /scripts/health.js
	docker run --rm --add-host=host.docker.internal:host-gateway -v "$(CURDIR)/loadtest/k6:/scripts:ro" -e BASE_URL="$${BASE_URL:-http://host.docker.internal:8001}" -e API_KEY="$${API_KEY:-}" -e AUTH_EMAIL="$${AUTH_EMAIL:-}" -e AUTH_PASSWORD="$${AUTH_PASSWORD:-}" grafana/k6:0.57.0 run /scripts/retrieval.js
	docker run --rm --add-host=host.docker.internal:host-gateway -v "$(CURDIR)/loadtest/k6:/scripts:ro" -e BASE_URL="$${BASE_URL:-http://host.docker.internal:8001}" -e API_KEY="$${API_KEY:-}" -e AUTH_EMAIL="$${AUTH_EMAIL:-}" -e AUTH_PASSWORD="$${AUTH_PASSWORD:-}" grafana/k6:0.57.0 run /scripts/agent_run.js

backup:
	python ops/backup/s3_backup.py backup

restore:
	python ops/backup/s3_backup.py restore
