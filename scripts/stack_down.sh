#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${REPO_ROOT}"

RECLAIM_MODE="standard"
for arg in "$@"; do
  case "${arg}" in
    --deep) RECLAIM_MODE="deep" ;;
    --no-prune) RECLAIM_MODE="none" ;;
    -h|--help)
      cat <<'EOF'
Usage: bash scripts/stack_down.sh [--deep | --no-prune]

Options:
  (default)    Destroy Terraform state if Floci is up, stop all Compose profiles/containers,
               and safely prune Docker build cache + dangling images (keeps api/web images).
  --deep       Also prune all unused Docker images (keeps Qdrant data & host PostgreSQL).
  --no-prune   Stop containers/Terraform only without running Docker prune steps.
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

if ! docker info >/dev/null 2>&1; then
  log "Docker daemon is not running; nothing to stop."
  exit 0
fi

# 1. Cleanly destroy Floci Terraform resources if both tfstate and Floci exist.
if [[ -f "${REPO_ROOT}/infra/terraform/terraform.tfstate" ]]; then
  if curl -fsS "http://127.0.0.1:4566/_floci/health" >/dev/null 2>&1; then
    log "Destroying Floci Terraform resources (RDS, ElastiCache, S3, Secrets Manager)..."
    if ! make infra-down; then
      warn "make infra-down returned non-zero; falling back to direct container removal."
    fi
  else
    warn "Floci is not reachable; skipping terraform destroy and cleaning stale state."
  fi
fi

# 2. Tear down all Docker Compose profiles (falls back cleanly if any profile fails).
log "Stopping all Docker Compose profiles..."
docker compose --profile cloud --profile observability --profile worker down --remove-orphans || {
  warn "docker compose down encountered an error; continuing with direct container cleanup."
}

# 3. Sweep any remaining project or Floci-spawned containers.
for pattern in "finsight-" "floci-aws" "floci-spike" "_finsight-"; do
  ids="$(docker ps -aq --filter "name=${pattern}" 2>/dev/null || true)"
  if [[ -n "${ids}" ]]; then
    log "Removing leftover containers matching '${pattern}'..."
    docker rm -f ${ids} >/dev/null 2>&1 || warn "Some containers matching '${pattern}' could not be removed."
  fi
done

# Reset local Terraform state files because Floci uses ephemeral in-memory control plane state.
rm -f "${REPO_ROOT}/infra/terraform/terraform.tfstate" \
      "${REPO_ROOT}/infra/terraform/terraform.tfstate.backup" 2>/dev/null || true

# 4. Safe reclaim steps (never deletes ./data/qdrant_storage or host PostgreSQL).
if [[ "${RECLAIM_MODE}" != "none" ]]; then
  log "Reclaiming Docker build cache..."
  docker builder prune -af >/dev/null 2>&1 || warn "docker builder prune failed."

  if [[ "${RECLAIM_MODE}" == "deep" ]]; then
    log "Deep-reclaiming all unused Docker images..."
    docker image prune -af >/dev/null 2>&1 || warn "docker image prune -af failed."
  else
    log "Reclaiming dangling Docker images (keeping finsight-rag-api/web for fast restart)..."
    docker image prune -f >/dev/null 2>&1 || warn "docker image prune failed."
  fi

  if docker volume inspect trivy-cache >/dev/null 2>&1; then
    docker volume rm trivy-cache >/dev/null 2>&1 || true
  fi
fi

log "Remaining containers & Docker disk summary:"
docker ps -a --format 'table {{.Names}}\t{{.Status}}' 2>/dev/null || true
docker system df 2>/dev/null || true
log "Shutdown and reclaim complete."
