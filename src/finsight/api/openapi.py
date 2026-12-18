"""Enterprise OpenAPI 3.1 metadata, security schema enrichment, and branded Swagger/ReDoc UI."""

from __future__ import annotations

import html
import json
import os
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse, Response

from finsight.api.schemas import (
    ErrorResponse,
    QuotaExceededErrorResponse,
    RateLimitErrorResponse,
)
from finsight.api.theme import (
    render_css_variables,
    render_favicon_svg,
    render_redoc_theme,
    render_theme_workbook_html,
)

API_TITLE = "FinSight Enterprise API"
API_SUMMARY = (
    "Institutional Financial RAG, Multi-Agent Research, LLM Gateway & Observability Platform"
)
API_VERSION = "2.0.0"
API_CONTACT = {
    "name": "Arjun Chauhan (GitHub @RockstArjun · LinkedIn rockstarjun)",
    "url": "https://www.linkedin.com/in/rockstarjun/",
}
API_LICENSE = {
    "name": "FinSight Educational Non-Commercial License",
    "url": "https://github.com/RockstArjun/finsight-rag/blob/main/LICENSE",
}
API_SERVERS = [
    {"url": "/", "description": "Active Origin (Recommended)"},
    {"url": "http://localhost:8001", "description": "Docker Compose Stack"},
    {"url": "http://localhost:8000", "description": "Local Uvicorn Development"},
]

API_DESCRIPTION = """
Enterprise REST & SSE API for institutional financial research across SEC filings and private tenant documents.

### Platform Capabilities
- **Hybrid Financial Retrieval:** Dense vector search (`Qdrant`), lexical matching (`BM25`), Reciprocal Rank Fusion, cross-encoder reranking, and adjacent-context expansion with tenant isolation.
- **AI Research Gateway:** Multi-provider streaming synthesis (`SSE`) with verified inline `[chunk_id]` citations and automatic fallback routing.
- **Agentic Financial Runtime:** Durable, idempotent multi-step research & comparison workflows (`POST /api/v1/agents/runs`) with deterministic financial calculators.
- **Observability & Governance:** OpenTelemetry span/trace storage, cost & citation coverage SLAs, RBAC, tenant quotas, and immutable audit logs.

---

### Authentication
Protected endpoints accept **either** authentication mechanism via the **Authorize** dialog:

1. **JWT Bearer (`BearerAuth`)** — Obtain an `access_token` from `POST /api/v1/auth/login` and paste the raw JWT in **Authorize**.
2. **Tenant API Key (`ApiKeyAuth`)** — Pass an `X-API-Key` header (`fs_live_...`) provisioned via `POST /api/v1/admin/keys`.

---

### Standard Request & Response Headers

| Header | Direction | Purpose |
|---|---|---|
| `X-Correlation-ID` | Request / Response | Propagates or assigns a trace correlation ID (`X-Request-ID` also accepted on input). |
| `Idempotency-Key` | Request (`POST /agents/runs`) | Guarantees at-most-once execution for retried agent run submissions. |
| `X-RateLimit-Limit` | Response | Active per-minute request ceiling for the caller principal or IP. |
| `X-RateLimit-Remaining` | Response | Remaining request budget in the current 60-second window. |
| `Retry-After` | Response (`429`) | Seconds until the current rate-limit window resets. |

---

### Standard Error Codes

| Status | Meaning | Schema |
|---|---|---|
| `401` | Missing, malformed, expired, or revoked credentials | `ErrorResponse` |
| `403` | Authenticated principal lacks the required RBAC permission | `ErrorResponse` |
| `404` | Requested run, trace, document, query, or API key does not exist in caller org | `ErrorResponse` |
| `409` | Conflicting state (e.g., an evaluation job is already running) | `ErrorResponse` |
| `422` | Schema validation error or domain rule violation | `HTTPValidationError` / `ErrorResponse` |
| `429` | Per-minute rate limit or daily org quota exceeded | `RateLimitErrorResponse` / `QuotaExceededErrorResponse` |
| `503` | Backing dependency (Postgres, Qdrant, LLM provider, or storage) unavailable | `ErrorResponse` |

---

### RBAC Role Matrix

| Role | Access Scope |
|---|---|
| `viewer` | Read-only retrieval search, evaluation reports, and gateway provider catalog |
| `analyst` | Viewer scope + AI research chat streaming, agent runs, private documents, and observability traces |
| `admin` | Full tenant administration: API keys, daily quotas, retention purges, alert thresholds, and audit log |
""".strip()

OPENAPI_TAGS: list[dict[str, Any]] = [
    {
        "name": "System & Health",
        "description": "Service readiness, vector/lexical index telemetry, and backing store health probes.",
    },
    {
        "name": "Authentication",
        "description": "JWT issuance and active principal/organization introspection.",
    },
    {
        "name": "Retrieval",
        "description": "Dense, sparse BM25, RRF hybrid, and cross-encoder reranked evidence search over filings.",
    },
    {
        "name": "AI Research Gateway",
        "description": "Provider catalog inspection and grounded Server-Sent Events (SSE) research synthesis.",
    },
    {
        "name": "Agent Runtime",
        "description": "Durable, idempotent multi-step research and comparison workflows with tool execution traces.",
    },
    {
        "name": "Evaluation & Review",
        "description": "Benchmark dataset inspection, human qrel grading, and retrieval metric evaluation jobs.",
    },
    {
        "name": "Observability & Telemetry",
        "description": "Tenant-scoped latency/cost/citation SLA summaries, trace inspection, OTLP export, and alert thresholds.",
    },
    {
        "name": "Enterprise Admin — Keys & Quotas",
        "description": "API key lifecycle (create, rotate, revoke), daily org usage quotas, retention purges, and audit trail.",
    },
    {
        "name": "Enterprise Admin — Private Documents",
        "description": "Tenant-isolated private filing ingestion, listing, and deletion across vector and BM25 stores.",
    },
]

TAG_GROUPS: list[dict[str, Any]] = [
    {
        "name": "Platform & Access",
        "tags": ["System & Health", "Authentication"],
    },
    {
        "name": "Intelligence & Retrieval",
        "tags": ["Retrieval", "AI Research Gateway", "Agent Runtime"],
    },
    {
        "name": "Governance & Telemetry",
        "tags": [
            "Evaluation & Review",
            "Observability & Telemetry",
            "Enterprise Admin — Keys & Quotas",
            "Enterprise Admin — Private Documents",
        ],
    },
]

_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}

FAVICON_SVG = render_favicon_svg()

SWAGGER_THEME_CSS = (
    render_css_variables()
    + "\n\n"
    + """* {
  box-sizing: border-box;
}

html,
body {
  margin: 0;
  padding: 0;
  background: var(--fs-bg);
  color: var(--fs-ink);
  font-family: 'DM Sans', system-ui, -apple-system, sans-serif;
  -webkit-font-smoothing: antialiased;
}

::-webkit-scrollbar {
  width: 9px;
  height: 9px;
}

::-webkit-scrollbar-track {
  background: var(--fs-bg);
}

::-webkit-scrollbar-thumb {
  background: var(--fs-border);
  border-radius: 6px;
}

::-webkit-scrollbar-thumb:hover {
  background: var(--fs-border-hover);
}

/* FinSight Enterprise Header */
.fs-topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(16, 18, 17, 0.92);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--fs-border);
}

.fs-topbar-inner {
  max-width: 1440px;
  margin: 0 auto;
  padding: 12px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.fs-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  text-decoration: none;
  color: var(--fs-ink);
}

.fs-brand-text {
  display: flex;
  align-items: center;
  gap: 10px;
  font-family: 'Manrope', sans-serif;
  font-weight: 700;
  font-size: 17px;
  letter-spacing: -0.02em;
}

.fs-badge {
  font-family: 'DM Mono', monospace;
  font-size: 11px;
  font-weight: 500;
  color: var(--fs-accent);
  background: var(--fs-accent-soft);
  border: 1px solid var(--fs-accent-border);
  border-radius: 999px;
  padding: 3px 10px;
  letter-spacing: 0.02em;
}

.fs-nav {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.fs-nav a {
  color: var(--fs-ink-secondary);
  text-decoration: none;
  font-size: 13px;
  font-weight: 500;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid transparent;
  transition: color 0.15s ease, background 0.15s ease, border-color 0.15s ease;
}

.fs-nav a:hover {
  color: var(--fs-ink);
  background: var(--fs-surface-elevated);
  border-color: var(--fs-border);
}

.fs-nav a.fs-nav-active {
  color: var(--fs-bg);
  background: var(--fs-accent);
  border-color: var(--fs-accent);
  font-weight: 600;
}

/* Swagger UI Root & Typography */
.swagger-ui {
  color: var(--fs-ink);
  font-family: 'DM Sans', system-ui, -apple-system, sans-serif;
}

.swagger-ui .topbar {
  display: none;
}

.swagger-ui .wrapper {
  max-width: 1440px;
  padding: 20px 24px 64px;
}

.swagger-ui .info {
  margin: 12px 0 24px;
  padding: 28px 30px;
  background: linear-gradient(180deg, var(--fs-surface-elevated) 0%, var(--fs-surface) 100%);
  border: 1px solid var(--fs-border);
  border-radius: 14px;
}

.swagger-ui .info .title {
  color: var(--fs-ink);
  font-family: 'Manrope', sans-serif;
  font-weight: 800;
  font-size: 32px;
  letter-spacing: -0.03em;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.swagger-ui .info .title small {
  background: var(--fs-accent-soft);
  border: 1px solid var(--fs-accent-border);
  border-radius: 999px;
  padding: 2px 10px;
  margin-left: 4px;
}

.swagger-ui .info .title small pre {
  color: var(--fs-accent);
  font-family: 'DM Mono', monospace;
  font-size: 12px;
  padding: 0;
}

.swagger-ui .info .title small.version-stamp {
  background: var(--fs-surface-input);
  border-color: var(--fs-border-hover);
}

.swagger-ui .info .title small.version-stamp pre {
  color: var(--fs-ink-secondary);
}

.swagger-ui .info a {
  color: var(--fs-accent);
}

.swagger-ui .info h3,
.swagger-ui .info h4 {
  color: var(--fs-ink);
  font-family: 'Manrope', sans-serif;
  margin-top: 22px;
  margin-bottom: 10px;
}

.swagger-ui .info p,
.swagger-ui .info li,
.swagger-ui .markdown p,
.swagger-ui .markdown li,
.swagger-ui .renderedMarkdown p,
.swagger-ui .renderedMarkdown li {
  color: var(--fs-ink-secondary);
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  line-height: 1.65;
}

.swagger-ui .info hr {
  border: 0;
  border-top: 1px solid var(--fs-border);
  margin: 18px 0;
}

.swagger-ui .info code,
.swagger-ui .markdown code,
.swagger-ui .renderedMarkdown code {
  font-family: 'DM Mono', monospace;
  font-size: 12.5px;
  color: var(--fs-accent);
  background: var(--fs-surface-input);
  border: 1px solid var(--fs-border);
  border-radius: 5px;
  padding: 2px 6px;
}

.swagger-ui .info table,
.swagger-ui .markdown table,
.swagger-ui .renderedMarkdown table {
  width: 100%;
  border-collapse: collapse;
  margin: 12px 0;
  background: var(--fs-surface-input);
  border: 1px solid var(--fs-border);
  border-radius: 8px;
  overflow: hidden;
}

.swagger-ui .info table th,
.swagger-ui .markdown table th,
.swagger-ui .renderedMarkdown table th {
  text-align: left;
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--fs-ink);
  background: var(--fs-surface-elevated);
  border-bottom: 1px solid var(--fs-border);
  padding: 10px 14px;
}

.swagger-ui .info table td,
.swagger-ui .markdown table td,
.swagger-ui .renderedMarkdown table td {
  color: var(--fs-ink-secondary);
  border-bottom: 1px solid var(--fs-border);
  padding: 9px 14px;
  font-size: 13px;
}

/* Server & Authorize Toolbar */
.swagger-ui .scheme-container {
  background: var(--fs-surface);
  border: 1px solid var(--fs-border);
  border-radius: 12px;
  box-shadow: none;
  margin: 0 0 20px;
  padding: 18px 22px;
}

.swagger-ui .schemes > label,
.swagger-ui .servers-title {
  color: var(--fs-ink-secondary);
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.swagger-ui select,
.swagger-ui input[type='text'],
.swagger-ui input[type='password'],
.swagger-ui input[type='search'],
.swagger-ui input[type='email'],
.swagger-ui textarea {
  background: var(--fs-surface-input) !important;
  color: var(--fs-ink) !important;
  border: 1px solid var(--fs-border) !important;
  border-radius: 8px !important;
  font-family: 'DM Mono', monospace;
  font-size: 13px;
  box-shadow: none !important;
}

.swagger-ui select:focus,
.swagger-ui input:focus,
.swagger-ui textarea:focus {
  outline: none !important;
  border-color: var(--fs-accent-border) !important;
}

/* Filter Input */
.swagger-ui .filter-container {
  margin: 0 0 18px;
}

.swagger-ui .filter-container .operation-filter-input {
  background: var(--fs-surface) !important;
  border: 1px solid var(--fs-border) !important;
  color: var(--fs-ink) !important;
  padding: 10px 14px !important;
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
}

/* Buttons */
.swagger-ui .btn {
  background: var(--fs-surface-elevated);
  color: var(--fs-ink);
  border: 1px solid var(--fs-border);
  border-radius: 8px;
  box-shadow: none;
  font-family: 'DM Sans', sans-serif;
  font-weight: 600;
  transition: all 0.15s ease;
}

.swagger-ui .btn:hover {
  border-color: var(--fs-border-hover);
  background: #232825;
}

.swagger-ui .btn.authorize {
  color: var(--fs-accent);
  background: var(--fs-accent-soft);
  border-color: var(--fs-accent-border);
}

.swagger-ui .btn.authorize svg {
  fill: var(--fs-accent);
}

.swagger-ui .btn.execute {
  background: var(--fs-accent);
  border-color: var(--fs-accent);
  color: var(--fs-bg);
}

.swagger-ui .btn.execute:hover {
  background: #d2f58d;
  border-color: #d2f58d;
}

.swagger-ui .btn.cancel {
  color: var(--fs-delete);
  border-color: rgba(248, 113, 113, 0.45);
  background: rgba(248, 113, 113, 0.08);
}

/* Tag Groups & Endpoint Cards */
.swagger-ui .opblock-tag-section {
  background: var(--fs-surface);
  border: 1px solid var(--fs-border);
  border-radius: 14px;
  margin-bottom: 18px;
  padding: 6px 16px 14px;
}

.swagger-ui .opblock-tag {
  border-bottom: 1px solid var(--fs-border);
  color: var(--fs-ink);
  font-family: 'Manrope', sans-serif;
  font-size: 19px;
  font-weight: 700;
  padding: 14px 4px;
  margin-bottom: 12px;
}

.swagger-ui .opblock-tag:hover {
  background: transparent;
}

.swagger-ui .opblock-tag small {
  color: var(--fs-ink-muted);
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
  font-weight: 400;
}

.swagger-ui .opblock {
  border-radius: 10px;
  border: 1px solid var(--fs-border);
  background: var(--fs-surface-input);
  box-shadow: none;
  margin: 0 0 10px;
}

.swagger-ui .opblock .opblock-summary {
  padding: 10px 14px;
  border-bottom: 1px solid transparent;
}

.swagger-ui .opblock.is-open .opblock-summary {
  border-bottom-color: var(--fs-border);
}

.swagger-ui .opblock .opblock-summary-method {
  border-radius: 6px;
  font-family: 'DM Mono', monospace;
  font-size: 12px;
  font-weight: 600;
  min-width: 74px;
  padding: 6px 10px;
}

.swagger-ui .opblock .opblock-summary-path,
.swagger-ui .opblock .opblock-summary-path__deprecated {
  color: var(--fs-ink);
  font-family: 'DM Mono', monospace;
  font-size: 13.5px;
  font-weight: 500;
}

.swagger-ui .opblock .opblock-summary-description {
  color: var(--fs-ink-secondary);
  font-family: 'DM Sans', sans-serif;
  font-size: 13px;
}

.swagger-ui .opblock.opblock-get {
  border-color: rgba(52, 211, 153, 0.28);
  background: rgba(52, 211, 153, 0.04);
}

.swagger-ui .opblock.opblock-get .opblock-summary-method {
  background: var(--fs-get-soft);
  color: var(--fs-get);
  border: 1px solid rgba(52, 211, 153, 0.35);
}

.swagger-ui .opblock.opblock-post {
  border-color: rgba(195, 237, 121, 0.28);
  background: rgba(195, 237, 121, 0.04);
}

.swagger-ui .opblock.opblock-post .opblock-summary-method {
  background: var(--fs-post-soft);
  color: var(--fs-post);
  border: 1px solid rgba(195, 237, 121, 0.4);
}

.swagger-ui .opblock.opblock-put {
  border-color: rgba(251, 191, 36, 0.28);
  background: rgba(251, 191, 36, 0.04);
}

.swagger-ui .opblock.opblock-put .opblock-summary-method {
  background: var(--fs-put-soft);
  color: var(--fs-put);
  border: 1px solid rgba(251, 191, 36, 0.35);
}

.swagger-ui .opblock.opblock-delete {
  border-color: rgba(248, 113, 113, 0.28);
  background: rgba(248, 113, 113, 0.04);
}

.swagger-ui .opblock.opblock-delete .opblock-summary-method {
  background: var(--fs-delete-soft);
  color: var(--fs-delete);
  border: 1px solid rgba(248, 113, 113, 0.35);
}

/* Operation Body, Parameters & Responses */
.swagger-ui .opblock-body {
  background: var(--fs-surface);
  border-radius: 0 0 10px 10px;
}

.swagger-ui .opblock-section-header {
  background: var(--fs-surface-elevated);
  border-top: 1px solid var(--fs-border);
  border-bottom: 1px solid var(--fs-border);
  box-shadow: none;
}

.swagger-ui .opblock-section-header h4,
.swagger-ui .opblock-section-header label,
.swagger-ui .opblock-description-wrapper p,
.swagger-ui .opblock-external-docs-wrapper p,
.swagger-ui .opblock-title_normal p {
  color: var(--fs-ink);
}

.swagger-ui table thead tr td,
.swagger-ui table thead tr th {
  color: var(--fs-ink-muted);
  border-bottom: 1px solid var(--fs-border);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.swagger-ui .parameter__name,
.swagger-ui .parameter__type,
.swagger-ui .parameter__in,
.swagger-ui .response-col_status,
.swagger-ui .response-col_links,
.swagger-ui .col_header {
  color: var(--fs-ink);
  font-family: 'DM Mono', monospace;
}

.swagger-ui .parameter__name.required span,
.swagger-ui .parameter__name.required::after {
  color: var(--fs-put);
}

.swagger-ui .parameter__extension,
.swagger-ui .parameter__in,
.swagger-ui .prop-format {
  color: var(--fs-ink-muted);
}

.swagger-ui .response-col_description__inner p,
.swagger-ui .responses-inner h4,
.swagger-ui .responses-inner h5 {
  color: var(--fs-ink-secondary);
}

.swagger-ui .tab li {
  color: var(--fs-ink-muted);
}

.swagger-ui .tab li button.tablinks {
  color: inherit;
}

.swagger-ui .tab li.active {
  color: var(--fs-accent);
}

.swagger-ui .opblock-body pre.microlight,
.swagger-ui .highlight-code pre.microlight,
.swagger-ui pre.example {
  background: #0b0d0c !important;
  color: var(--fs-ink) !important;
  border: 1px solid var(--fs-border);
  border-radius: 8px;
  font-family: 'DM Mono', monospace;
  font-size: 12.5px;
  line-height: 1.55;
  padding: 14px;
}

.swagger-ui .response-control-media-type__accept-message {
  color: var(--fs-get);
}

/* Models / Schemas Panel */
.swagger-ui section.models {
  background: var(--fs-surface);
  border: 1px solid var(--fs-border);
  border-radius: 14px;
}

.swagger-ui section.models h4 {
  color: var(--fs-ink);
  font-family: 'Manrope', sans-serif;
  border-bottom: 1px solid var(--fs-border);
}

.swagger-ui section.models h4:hover {
  background: transparent;
}

.swagger-ui section.models .model-container {
  background: var(--fs-surface-input);
  border: 1px solid var(--fs-border);
  border-radius: 8px;
  margin: 10px 14px;
}

.swagger-ui .model-title,
.swagger-ui .model,
.swagger-ui .model-box,
.swagger-ui .prop-name {
  color: var(--fs-ink);
}

.swagger-ui .model .property.primitive {
  color: var(--fs-ink-muted);
}

.swagger-ui .prop-type {
  color: var(--fs-accent);
  font-family: 'DM Mono', monospace;
}

/* Authorize Modal */
.swagger-ui .dialog-ux .backdrop-ux {
  background: rgba(6, 8, 7, 0.78);
  backdrop-filter: blur(4px);
}

.swagger-ui .dialog-ux .modal-ux {
  background: var(--fs-surface);
  border: 1px solid var(--fs-border-hover);
  border-radius: 14px;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.65);
}

.swagger-ui .dialog-ux .modal-ux-header {
  border-bottom: 1px solid var(--fs-border);
}

.swagger-ui .dialog-ux .modal-ux-header h3,
.swagger-ui .dialog-ux .modal-ux-content h4,
.swagger-ui .dialog-ux .modal-ux-content p,
.swagger-ui .dialog-ux .modal-ux-content label {
  color: var(--fs-ink);
}

.swagger-ui .dialog-ux .modal-ux-header .close-modal svg {
  fill: var(--fs-ink-secondary);
}

/* Icon Contrast Fixes on Dark Surfaces */
.swagger-ui svg.arrow,
.swagger-ui .expand-operation svg,
.swagger-ui .expand-methods svg,
.swagger-ui .model-toggle::after {
  fill: var(--fs-ink-secondary);
}

.swagger-ui .authorization__btn svg {
  fill: var(--fs-ink-muted);
}

.swagger-ui .authorization__btn.locked svg {
  fill: var(--fs-accent);
}

.swagger-ui .copy-to-clipboard {
  background: var(--fs-surface-elevated);
  border: 1px solid var(--fs-border);
  border-radius: 6px;
}

.swagger-ui .copy-to-clipboard button {
  filter: invert(0.88);
}

@media (max-width: 720px) {
  .swagger-ui .wrapper {
    padding: 12px 12px 48px;
  }
  .swagger-ui .info {
    padding: 18px 16px;
  }
}
""".strip()
)


def _render_topbar(active: str) -> str:
    swagger_cls = "fs-nav-active" if active == "swagger" else ""
    redoc_cls = "fs-nav-active" if active == "redoc" else ""
    theme_cls = "fs-nav-active" if active == "theme" else ""
    web_url = os.getenv("FINSIGHT_WEB_URL", "http://localhost:5173").strip() or "http://localhost:5173"
    safe_web_url = html.escape(web_url, quote=True)
    return f"""
<header class="fs-topbar">
  <div class="fs-topbar-inner">
    <a class="fs-brand" href="/docs">
      <img src="/docs/assets/favicon.svg" alt="FinSight" width="28" height="28" />
      <span class="fs-brand-text">
        <span>FinSight</span>
        <span class="fs-badge">API Reference &middot; v{API_VERSION}</span>
      </span>
    </a>
    <nav class="fs-nav" aria-label="API Documentation Navigation">
      <a href="/docs" class="{swagger_cls}">Swagger UI</a>
      <a href="/redoc" class="{redoc_cls}">ReDoc</a>
      <a href="/docs/theme" class="{theme_cls}">Theme Workbook</a>
      <a href="/openapi.json" target="_blank" rel="noopener">OpenAPI JSON</a>
      <a href="/api/v1/health" target="_blank" rel="noopener">Health</a>
      <a href="{safe_web_url}" target="_blank" rel="noopener">Workbench &#8599;</a>
    </nav>
  </div>
</header>
""".strip()


def _swagger_html() -> str:
    topbar = _render_topbar("swagger")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{API_TITLE} — Swagger UI</title>
  <link rel="icon" type="image/svg+xml" href="/docs/assets/favicon.svg" />
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css" />
  <link rel="stylesheet" href="/docs/assets/swagger-theme.css" />
</head>
<body>
  {topbar}
  <main id="swagger-ui"></main>
  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function () {{
      window.ui = SwaggerUIBundle({{
        url: "/openapi.json",
        dom_id: "#swagger-ui",
        layout: "BaseLayout",
        deepLinking: true,
        displayRequestDuration: true,
        filter: true,
        persistAuthorization: true,
        docExpansion: "list",
        defaultModelsExpandDepth: 1,
        defaultModelExpandDepth: 2,
        requestSnippetsEnabled: true,
        showExtensions: true,
        showCommonExtensions: true,
        tryItOutEnabled: false,
        syntaxHighlight: {{
          activate: true,
          theme: "obsidian"
        }}
      }});
    }};
  </script>
</body>
</html>
"""


def _redoc_html() -> str:
    topbar = _render_topbar("redoc")
    redoc_theme_json = json.dumps(render_redoc_theme())
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{API_TITLE} — ReDoc</title>
  <link rel="icon" type="image/svg+xml" href="/docs/assets/favicon.svg" />
  <link rel="stylesheet" href="/docs/assets/swagger-theme.css" />
  <style>
    body {{
      background: var(--fs-bg);
      color: var(--fs-ink);
    }}
  </style>
</head>
<body>
  {topbar}
  <div id="redoc-container"></div>
  <script src="https://cdn.jsdelivr.net/npm/redoc@next/bundles/redoc.standalone.js"></script>
  <script>
    Redoc.init("/openapi.json", {{
      hideDownloadButton: false,
      expandResponses: "200,201,202",
      pathInMiddlePanel: true,
      sortOperationsAlphabetically: false,
      theme: {redoc_theme_json}
    }}, document.getElementById("redoc-container"));
  </script>
</body>
</html>
"""


def _header_ref(name: str) -> dict[str, str]:
    return {"$ref": f"#/components/headers/{name}"}


def _error_response(description: str, schema_name: str = "ErrorResponse", *, rate_limited: bool = False) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "description": description,
        "content": {
            "application/json": {
                "schema": {"$ref": f"#/components/schemas/{schema_name}"}
            }
        },
        "headers": {
            "X-Correlation-ID": _header_ref("X-Correlation-ID"),
        },
    }
    if rate_limited:
        payload["headers"]["Retry-After"] = _header_ref("Retry-After")
        payload["headers"]["X-RateLimit-Limit"] = _header_ref("X-RateLimit-Limit")
        payload["headers"]["X-RateLimit-Remaining"] = _header_ref("X-RateLimit-Remaining")
    return payload


def build_custom_openapi(app: FastAPI):
    """Build a cached OpenAPI 3.1 generator enriched with security schemes, headers, and errors."""

    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema is not None:
            return app.openapi_schema

        schema = get_openapi(
            title=API_TITLE,
            version=API_VERSION,
            summary=API_SUMMARY,
            description=API_DESCRIPTION,
            routes=app.routes,
            tags=OPENAPI_TAGS,
            servers=API_SERVERS,
            contact=API_CONTACT,
            license_info=API_LICENSE,
        )

        schema.setdefault("info", {})["x-logo"] = {
            "url": "/docs/assets/favicon.svg",
            "altText": "FinSight",
        }
        schema["x-tagGroups"] = TAG_GROUPS

        components = schema.setdefault("components", {})
        security_schemes = components.setdefault("securitySchemes", {})
        security_schemes["BearerAuth"] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": (
                "JWT access token returned by POST /api/v1/auth/login. "
                "Paste only the raw token; Swagger adds the Bearer prefix automatically."
            ),
        }
        security_schemes["ApiKeyAuth"] = {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "Tenant-scoped API key (fs_live_...) provisioned via POST /api/v1/admin/keys.",
        }

        schemas = components.setdefault("schemas", {})
        schemas.setdefault("ErrorResponse", ErrorResponse.model_json_schema())
        schemas.setdefault("QuotaExceededErrorResponse", QuotaExceededErrorResponse.model_json_schema())
        schemas.setdefault("RateLimitErrorResponse", RateLimitErrorResponse.model_json_schema())

        headers = components.setdefault("headers", {})
        headers["X-Correlation-ID"] = {
            "description": "Correlation identifier echoed from request or generated per request.",
            "schema": {"type": "string", "example": "corr-9b4a7e1c2f"},
        }
        headers["X-RateLimit-Limit"] = {
            "description": "Maximum allowed requests per 60-second window.",
            "schema": {"type": "integer", "example": 60},
        }
        headers["X-RateLimit-Remaining"] = {
            "description": "Remaining requests allowed in the current 60-second window.",
            "schema": {"type": "integer", "example": 59},
        }
        headers["Retry-After"] = {
            "description": "Seconds until the current rate-limit window resets.",
            "schema": {"type": "integer", "example": 42},
        }

        for path, path_item in schema.get("paths", {}).items():
            if not isinstance(path_item, dict):
                continue
            for method, operation in path_item.items():
                if method.lower() not in _HTTP_METHODS or not isinstance(operation, dict):
                    continue
                responses = operation.setdefault("responses", {})
                if path == "/api/v1/health":
                    operation["security"] = []
                    if "200" in responses and isinstance(responses["200"], dict):
                        responses["200"].setdefault("headers", {})["X-Correlation-ID"] = _header_ref(
                            "X-Correlation-ID"
                        )
                    continue

                if path == "/api/v1/auth/login":
                    operation["security"] = []
                    if "200" in responses and isinstance(responses["200"], dict):
                        resp_headers = responses["200"].setdefault("headers", {})
                        resp_headers["X-Correlation-ID"] = _header_ref("X-Correlation-ID")
                        resp_headers["X-RateLimit-Limit"] = _header_ref("X-RateLimit-Limit")
                        resp_headers["X-RateLimit-Remaining"] = _header_ref("X-RateLimit-Remaining")
                    responses.setdefault(
                        "401",
                        _error_response("Invalid email or password credentials."),
                    )
                    responses.setdefault(
                        "429",
                        _error_response(
                            "Per-minute anonymous login rate limit exceeded.",
                            schema_name="RateLimitErrorResponse",
                            rate_limited=True,
                        ),
                    )
                    responses.setdefault(
                        "503",
                        _error_response("Enterprise authentication store is unavailable."),
                    )
                    continue

                if path.startswith("/api/v1/"):
                    operation["security"] = [{"BearerAuth": []}, {"ApiKeyAuth": []}]
                    for status_code, resp_spec in responses.items():
                        if str(status_code).startswith("2") and isinstance(resp_spec, dict):
                            resp_headers = resp_spec.setdefault("headers", {})
                            resp_headers["X-Correlation-ID"] = _header_ref("X-Correlation-ID")
                            resp_headers["X-RateLimit-Limit"] = _header_ref("X-RateLimit-Limit")
                            resp_headers["X-RateLimit-Remaining"] = _header_ref(
                                "X-RateLimit-Remaining"
                            )
                    responses.setdefault(
                        "401",
                        _error_response("Authentication credentials missing, invalid, or expired."),
                    )
                    responses.setdefault(
                        "403",
                        _error_response("Authenticated principal lacks the required RBAC permission."),
                    )
                    responses.setdefault(
                        "429",
                        _error_response(
                            "Per-minute rate limit or daily org quota exceeded.",
                            schema_name="RateLimitErrorResponse",
                            rate_limited=True,
                        ),
                    )
                    responses.setdefault(
                        "503",
                        _error_response("Required backing datastore or service is unavailable."),
                    )

        app.openapi_schema = schema
        return app.openapi_schema

    return custom_openapi


def register_docs_routes(app: FastAPI) -> None:
    """Register branded Swagger UI, ReDoc, and static docs asset routes outside OpenAPI."""

    @app.get("/docs/assets/favicon.svg", include_in_schema=False)
    def docs_favicon() -> Response:
        return Response(content=FAVICON_SVG, media_type="image/svg+xml")

    @app.get("/docs/assets/swagger-theme.css", include_in_schema=False)
    def docs_theme_css() -> Response:
        return Response(content=SWAGGER_THEME_CSS, media_type="text/css; charset=utf-8")

    @app.get("/docs", include_in_schema=False)
    def custom_swagger_ui() -> HTMLResponse:
        return HTMLResponse(content=_swagger_html())

    @app.get("/redoc", include_in_schema=False)
    def custom_redoc_ui() -> HTMLResponse:
        return HTMLResponse(content=_redoc_html())

    @app.get("/docs/theme", include_in_schema=False)
    def custom_theme_workbook() -> HTMLResponse:
        return HTMLResponse(content=render_theme_workbook_html(_render_topbar("theme")))


def configure_openapi(app: FastAPI) -> None:
    """Attach the enriched OpenAPI schema generator and branded documentation routes."""
    app.openapi = build_custom_openapi(app)
    register_docs_routes(app)
