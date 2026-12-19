#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

MODE="full"
FORCE_BUILD=0

for arg in "$@"; do
  case "${arg}" in
    --local) MODE="local" ;;
    --build) FORCE_BUILD=1 ;;
    -h|--help)
      cat <<'EOF'
Usage: bash scripts/stack_up.sh [--local] [--build]

Options:
  --local   Start lightweight local stack only (qdrant + api + web)
  --build   Force rebuilding api/web Docker images before startup
EOF
      exit 0
      ;;
    *)
      echo "[ERROR] Unknown option: ${arg}" >&2
      exit 2
      ;;
  esac
done

log()  { printf '[INFO] %s\n' "$*"; }
warn() { printf '[WARN] %s\n' "$*" >&2; }

read_dotenv_var() {
  local key="$1"
  local env_file="${REPO_ROOT}/.env"
  [[ -f "${env_file}" ]] || return 1
  local line
  line="$(grep -E "^[[:space:]]*${key}=" "${env_file}" | tail -n 1 || true)"
  [[ -n "${line}" ]] || return 1
  local val="${line#*=}"
  val="${val%$'\r'}"
  val="${val#"${val%%[![:space:]]*}"}"
  val="${val%"${val##*[![:space:]]}"}"
  if [[ "${#val}" -ge 2 ]]; then
    if [[ ( "${val:0:1}" == '"' && "${val: -1}" == '"' ) || ( "${val:0:1}" == "'" && "${val: -1}" == "'" ) ]]; then
      val="${val:1:${#val}-2}"
    fi
  fi
  printf '%s' "${val}"
}

resolve_config_var() {
  local key="$1"
  local default_val="${2:-}"
  local current="${!key-}"
  if [[ -n "${current}" ]]; then
    printf '%s' "${current}"
    return 0
  fi
  local from_dotenv
  from_dotenv="$(read_dotenv_var "${key}" || true)"
  if [[ -n "${from_dotenv}" ]]; then
    printf '%s' "${from_dotenv}"
    return 0
  fi
  printf '%s' "${default_val}"
}

is_truthy() {
  local raw
  raw="$(printf '%s' "${1:-}" | tr '[:upper:]' '[:lower:]')"
  [[ "${raw}" == "1" || "${raw}" == "true" || "${raw}" == "yes" || "${raw}" == "on" ]]
}

ensure_docker() {
  if docker info >/dev/null 2>&1; then
    return 0
  fi
  warn "Docker daemon is not responding."
  if [[ "$(uname -s)" == "Darwin" ]] && command -v open >/dev/null 2>&1; then
    log "Launching Docker Desktop and waiting up to 45s..."
    open -a Docker >/dev/null 2>&1 || true
    for _ in $(seq 1 45); do
      if docker info >/dev/null 2>&1; then
        return 0
      fi
      sleep 1
    done
  fi
  echo "[ERROR] Docker daemon is unavailable. Start Docker Desktop and retry." >&2
  return 1
}

cleanup_stale_containers() {
  local stale
  stale="$(docker ps -aq --filter "name=_finsight-" 2>/dev/null || true)"
  if [[ -n "${stale}" ]]; then
    warn "Removing stale Docker Compose temporary containers..."
    docker rm -f ${stale} >/dev/null 2>&1 || true
  fi
}

ensure_images() {
  if [[ "${FORCE_BUILD}" -eq 1 ]]; then
    log "Building api and web images..."
    docker compose build api web || {
      warn "docker compose build had an issue; continuing with any cached images."
    }
  else
    if ! docker image inspect finsight-rag-api:latest >/dev/null 2>&1; then
      log "finsight-rag-api image missing; building api..."
      docker compose build api || return 1
    fi
    if ! docker image inspect finsight-rag-web:latest >/dev/null 2>&1; then
      log "finsight-rag-web image missing; building web..."
      docker compose build web || return 1
    fi
  fi

  if [[ "${MODE}" == "full" ]] && docker image inspect finsight-rag-api:latest >/dev/null 2>&1; then
    if [[ "${FORCE_BUILD}" -eq 1 ]] || ! docker image inspect finsight-rag-worker:latest >/dev/null 2>&1; then
      log "Tagging finsight-rag-worker:latest from finsight-rag-api:latest (skipping duplicate build)..."
      docker tag finsight-rag-api:latest finsight-rag-worker:latest || true
    fi
  fi
}

resolve_python() {
  if [[ -x "${REPO_ROOT}/.venv/bin/python" ]]; then
    printf '%s\n' "${REPO_ROOT}/.venv/bin/python"
  elif [[ -x "${REPO_ROOT}/.venv/Scripts/python.exe" ]]; then
    printf '%s\n' "${REPO_ROOT}/.venv/Scripts/python.exe"
  elif command -v python3 >/dev/null 2>&1; then
    command -v python3
  elif command -v python >/dev/null 2>&1; then
    command -v python
  else
    printf '\n'
  fi
}

run_terraform_infra_up() {
  if command -v make >/dev/null 2>&1; then
    make infra-up
    return $?
  fi
  MSYS_NO_PATHCONV=1 docker run --rm --add-host=host.docker.internal:host-gateway \
    -v "${REPO_ROOT}/infra/terraform:/tf" -w /tf hashicorp/terraform:1.9 init -no-color && \
  MSYS_NO_PATHCONV=1 docker run --rm --add-host=host.docker.internal:host-gateway \
    -v "${REPO_ROOT}/infra/terraform:/tf" -w /tf hashicorp/terraform:1.9 apply -auto-approve -var-file=envs/floci.tfvars -no-color
}

wait_for_url() {
  local url="$1"
  local attempts="${2:-30}"
  local sleep_secs="${3:-2}"
  for _ in $(seq 1 "${attempts}"); do
    if curl -fsS "${url}" >/dev/null 2>&1; then
      return 0
    fi
    sleep "${sleep_secs}"
  done
  return 1
}

run_migrations_with_retry() {
  local py_bin="$1"
  local dsn="$2"
  [[ -z "${py_bin}" ]] && { warn "Python not found; skipping SQL migrations."; return 0; }
  for attempt in 1 2 3; do
    if PYTHONPATH="${REPO_ROOT}/src" "${py_bin}" "${REPO_ROOT}/scripts/migrate.py" up --dsn "${dsn}"; then
      return 0
    fi
    warn "Migration attempt ${attempt}/3 failed; waiting 3s before retry..."
    sleep 3
  done
  warn "Migrations could not be applied automatically (continuing startup)."
  return 0
}

provision_floci_cloud() {
  log "Starting Floci AWS emulator (--profile cloud)..."
  if ! docker compose --profile cloud up -d floci; then
    warn "Failed to start finsight-floci container."
    return 1
  fi

  if ! wait_for_url "http://127.0.0.1:4566/_floci/health" 25 1; then
    warn "Floci health endpoint did not respond in time."
    return 1
  fi

  # Floci stores state in memory by default; wipe stale local tfstate if secret is absent.
  local py_bin
  py_bin="$(resolve_python)"
  if [[ -f "${REPO_ROOT}/infra/terraform/terraform.tfstate" ]] && [[ -n "${py_bin}" ]]; then
    if ! "${py_bin}" -c "
import boto3
sm = boto3.client('secretsmanager', endpoint_url='http://127.0.0.1:4566', region_name='us-east-1', aws_access_key_id='test', aws_secret_access_key='test')
names = [s['Name'] for s in sm.list_secrets().get('SecretList', [])]
raise SystemExit(0 if 'finsight/app' in names else 1)
" >/dev/null 2>&1; then
      warn "Floci state reset detected; clearing stale terraform.tfstate..."
      rm -f "${REPO_ROOT}/infra/terraform/terraform.tfstate" "${REPO_ROOT}/infra/terraform/terraform.tfstate.backup"
    fi
  fi

  log "Provisioning S3, Secrets Manager, RDS Postgres, and ElastiCache Redis via Terraform..."
  if ! run_terraform_infra_up; then
    warn "Terraform infra-up failed; trying clean init/apply once more..."
    rm -f "${REPO_ROOT}/infra/terraform/terraform.tfstate" "${REPO_ROOT}/infra/terraform/terraform.tfstate.backup"
    if ! run_terraform_infra_up; then
      warn "Floci Terraform provisioning failed; falling back to local observability stack."
      return 1
    fi
  fi

  run_migrations_with_retry "${py_bin}" "postgresql://postgres:postgres@127.0.0.1:7001/finsight"
  bootstrap_floci_auth_if_enabled "${py_bin}"
  return 0
}

bootstrap_floci_auth_if_enabled() {
  local py_bin="$1"
  if ! is_truthy "${EFFECTIVE_AUTH_ENABLED}"; then
    return 0
  fi
  if [[ -z "${py_bin}" ]]; then
    warn "Python not found; skipping Floci RDS enterprise tenant bootstrap."
    return 0
  fi
  local org_slug org_name admin_email admin_pass analyst_email analyst_pass viewer_email viewer_pass
  org_slug="$(resolve_config_var BOOTSTRAP_ORG_SLUG acme)"
  org_name="$(resolve_config_var BOOTSTRAP_ORG_NAME "Acme Capital")"
  admin_email="$(resolve_config_var BOOTSTRAP_ADMIN_EMAIL admin@acme.com)"
  admin_pass="$(resolve_config_var BOOTSTRAP_ADMIN_PASSWORD AdminPass123!)"
  analyst_email="$(resolve_config_var BOOTSTRAP_ANALYST_EMAIL analyst@acme.com)"
  analyst_pass="$(resolve_config_var BOOTSTRAP_ANALYST_PASSWORD AnalystPass123!)"
  viewer_email="$(resolve_config_var BOOTSTRAP_VIEWER_EMAIL viewer@acme.com)"
  viewer_pass="$(resolve_config_var BOOTSTRAP_VIEWER_PASSWORD ViewerPass123!)"

  log "AUTH_ENABLED=true: ensuring starter enterprise tenants ('${org_slug}' & 'northstar') exist in Floci RDS..."
  if ! BOOTSTRAP_ORG_SLUG="${org_slug}" \
    BOOTSTRAP_ORG_NAME="${org_name}" \
    BOOTSTRAP_ADMIN_EMAIL="${admin_email}" \
    BOOTSTRAP_ADMIN_PASSWORD="${admin_pass}" \
    BOOTSTRAP_ANALYST_EMAIL="${analyst_email}" \
    BOOTSTRAP_ANALYST_PASSWORD="${analyst_pass}" \
    BOOTSTRAP_VIEWER_EMAIL="${viewer_email}" \
    BOOTSTRAP_VIEWER_PASSWORD="${viewer_pass}" \
    PYTHONPATH="${REPO_ROOT}/src" "${py_bin}" "${REPO_ROOT}/scripts/bootstrap_enterprise.py" \
    --dsn "postgresql://postgres:postgres@127.0.0.1:7001/finsight" \
    --starter-defaults; then
    warn "Enterprise starter-defaults bootstrap returned an error (continuing startup)."
  fi
}

start_compose_with_fallback() {
  local profile_mode="$1"
  if [[ "${profile_mode}" == "cloud" ]]; then
    log "Starting API, RQ worker, Jaeger, OTel Collector, Qdrant, and Web with Secrets Manager..."
    if SECRETS_MANAGER_SECRET_ID="finsight/app" \
      DOCKER_AWS_ENDPOINT_URL="http://host.docker.internal:4566" \
      DOCKER_AGENT_RUN_DATABASE_URL="" \
      DOCKER_ENTERPRISE_DATABASE_URL="" \
      DOCKER_OBSERVABILITY_DATABASE_URL="" \
      DOCKER_REDIS_URL="" \
      REDIS_URL="" \
      AUTH_ENABLED="${EFFECTIVE_AUTH_ENABLED}" \
      JOB_BACKEND="redis" \
      RATE_LIMIT_BACKEND="redis" \
      RATE_LIMIT_PER_MINUTE="${EFFECTIVE_RATE_LIMIT}" \
      OTEL_EXPORTER_OTLP_ENDPOINT="http://otel-collector:4318/v1/traces" \
      docker compose --profile cloud up -d --no-build; then
      return 0
    fi
    warn "Cloud compose start hit an error; clearing app containers and retrying once..."
    docker rm -f finsight-api finsight-web finsight-worker >/dev/null 2>&1 || true
    if SECRETS_MANAGER_SECRET_ID="finsight/app" \
      DOCKER_AWS_ENDPOINT_URL="http://host.docker.internal:4566" \
      DOCKER_AGENT_RUN_DATABASE_URL="" \
      DOCKER_ENTERPRISE_DATABASE_URL="" \
      DOCKER_OBSERVABILITY_DATABASE_URL="" \
      DOCKER_REDIS_URL="" \
      REDIS_URL="" \
      AUTH_ENABLED="${EFFECTIVE_AUTH_ENABLED}" \
      JOB_BACKEND="redis" \
      RATE_LIMIT_BACKEND="redis" \
      RATE_LIMIT_PER_MINUTE="${EFFECTIVE_RATE_LIMIT}" \
      OTEL_EXPORTER_OTLP_ENDPOINT="http://otel-collector:4318/v1/traces" \
      docker compose --profile cloud up -d --no-build; then
      return 0
    fi
    warn "Falling back to observability-only compose profile..."
    profile_mode="observability"
  fi

  if [[ "${profile_mode}" == "observability" ]]; then
    if OTEL_EXPORTER_OTLP_ENDPOINT="http://otel-collector:4318/v1/traces" \
      docker compose --profile observability up -d --no-build; then
      return 0
    fi
    warn "Observability profile failed; falling back to core local stack..."
  fi

  docker compose up -d --no-build || docker compose up -d
}

# ---- Execution ----
EFFECTIVE_AUTH_ENABLED="$(resolve_config_var AUTH_ENABLED false)"
EFFECTIVE_RATE_LIMIT="$(resolve_config_var RATE_LIMIT_PER_MINUTE 60)"

ensure_docker || exit 1
cleanup_stale_containers
ensure_images || exit 1

ACTIVE_PROFILE="local"
if [[ "${MODE}" == "full" ]]; then
  if provision_floci_cloud; then
    ACTIVE_PROFILE="cloud"
  else
    ACTIVE_PROFILE="observability"
    py_bin="$(resolve_python)"
    if [[ -n "${py_bin}" ]]; then
      PYTHONPATH="${REPO_ROOT}/src" "${py_bin}" "${REPO_ROOT}/scripts/migrate.py" up >/dev/null 2>&1 || \
        warn "Local host PostgreSQL migration skipped (no local DSN reachable or already up to date)."
    fi
  fi
else
  py_bin="$(resolve_python)"
  if [[ -n "${py_bin}" ]]; then
    PYTHONPATH="${REPO_ROOT}/src" "${py_bin}" "${REPO_ROOT}/scripts/migrate.py" up >/dev/null 2>&1 || true
  fi
fi

start_compose_with_fallback "${ACTIVE_PROFILE}" || {
  echo "[ERROR] Unable to start FinSight containers cleanly." >&2
  exit 1
}

log "Waiting for FinSight API (http://127.0.0.1:8001/api/v1/health)..."
if wait_for_url "http://127.0.0.1:8001/api/v1/health" 45 2; then
  curl -fsS "http://127.0.0.1:8001/api/v1/health"
  printf '\n'
else
  warn "FinSight API did not become healthy within 90s; check 'docker compose logs api'."
fi

if wait_for_url "http://127.0.0.1:5174" 15 1; then
  log "Frontend reachable at http://localhost:5174"
else
  warn "Frontend not yet reachable on http://localhost:5174; check 'docker compose logs web'."
fi

printf '\n=== FinSight Live Endpoints (%s mode) ===\n' "${ACTIVE_PROFILE}"
printf '  Platform Book    : http://localhost:5174/ (Default, no login required; /handbook alias)\n'
printf '  Retrieval Lab    : http://localhost:5174/retrieval\n'
printf '  Workspace Login  : http://localhost:5174/login\n'
printf '  Swagger UI       : http://localhost:8001/docs\n'
printf '  ReDoc            : http://localhost:8001/redoc\n'
printf '  Theme Workbook   : http://localhost:8001/docs/theme\n'
printf '  Qdrant Dashboard : http://localhost:6333/dashboard\n'
if [[ "${ACTIVE_PROFILE}" == "cloud" || "${ACTIVE_PROFILE}" == "observability" ]]; then
  printf '  Jaeger Traces UI : http://localhost:16686\n'
fi
if [[ "${ACTIVE_PROFILE}" == "cloud" ]]; then
  printf '  Floci AWS Health : http://localhost:4566/_floci/health\n'
  printf '  Floci RDS PgSQL  : postgresql://postgres:postgres@127.0.0.1:7001/finsight\n'
  printf '  Floci Redis      : redis://127.0.0.1:6380/0\n'
fi
if is_truthy "${EFFECTIVE_AUTH_ENABLED}"; then
  printf '  Auth Mode        : enabled (admin email: %s)\n' "$(resolve_config_var BOOTSTRAP_ADMIN_EMAIL admin@acme.com)"
fi
if ! curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
  warn "Ollama is not running on 127.0.0.1:11434. BM25 (sparse) works offline; run 'ollama serve' for Dense/Hybrid embeddings and local LLM chat."
fi
printf '\n'
docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}' 2>/dev/null || true
