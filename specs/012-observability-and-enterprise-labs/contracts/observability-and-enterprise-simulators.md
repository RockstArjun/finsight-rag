# Contracts: Observability & Enterprise Lab Parity

No backend HTTP API routes are modified in Spec `012`. Client simulators mirror backend invariants directly:

- **Citation Validation (`src/finsight/observability/citation_validator.py`)**:
  - Pattern: `\[ID\s+([^\]\s]+)\]` (case-insensitive).
  - Coverage: `valid / (valid + invalid)` when `invalid > 0`; `1.0` when `valid > 0 || evidence_count == 0`; else `0.0`.
- **Telemetry Attribute Redaction (`src/finsight/observability/redaction.py`)**:
  - Strips `_FORBIDDEN_KEYS` (`password`, `password_hash`, `raw_key`, `key_hash`, `api_key`, `x_api_key`, `token`, `access_token`, `authorization`, `secret`, `jwt_secret`, `dsn`, `database_url`, `prompt`, `prompts`, `messages`, `query`, `content`, `text`, `answer`) and substring matches (`password`, `secret`, `token`, `key_hash`, `raw_key`, `dsn`, `prompt`).
- **RBAC Scope Matrix (`src/finsight/enterprise/security.py`)**:
  - `viewer`: 5 scopes | `analyst`: 10 scopes | `admin`: 16 scopes.
- **Tenant Visibility (`src/finsight/retrieval/filters.py`)**:
  - Chunks match if `tenant_id IS NULL` (shared SEC corpus) OR `tenant_id == caller.org_id`.
