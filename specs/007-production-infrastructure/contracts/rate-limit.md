# Contract: Shared Per-Principal Rate Limiting (`RATE_LIMIT_BACKEND`)

**Feature Branch**: `codex/module-6-production-infrastructure`  
**Created**: 2026-12-18  

## 1. Environment Configuration

| Variable | Values | Default | Description |
|---|---|---|---|
| `RATE_LIMIT_BACKEND` | `off` \| `memory` \| `redis` | `memory` (or `off` when local limits are disabled) | Fixed-window per-minute rate limiter implementation. |
| `RATE_LIMIT_PER_MINUTE` | Positive integer | `60` | Maximum allowed requests per principal per 60-second UTC minute window. |
| `REDIS_URL` | Redis DSN | required when `RATE_LIMIT_BACKEND=redis` | Redis connection string storing `finsight:rl:{principal_id}:{window}` counters. |

## 2. Storage & Accounting Separation

- **Redis key**: `finsight:rl:{principal_id}:{window}` where `window = int(time.time() // 60)` and TTL = `60` seconds.
- **Coexistence with Module 4 Quotas**:
  - Module 4's PostgreSQL `quota_usage` table continues enforcing daily organization-level token/request quotas independently.
  - Redis/memory rate limiting enforces short-horizon (per-minute) burst protection per principal across API replicas.

## 3. HTTP Response Contract (`429 Too Many Requests` & Headers)

On rate-limited routes (both allowed and rejected responses include limit metadata when rate limiting is active):
- `X-RateLimit-Limit`: configured requests-per-minute limit (e.g. `60`).
- `X-RateLimit-Remaining`: remaining requests in the current window (`0` when throttled).
- `Retry-After` (required on `429`): integer seconds remaining until the current 60s window resets (`>= 1`).

Response body on `429`:

```json
{
  "detail": "Rate limit exceeded. Retry after N seconds.",
  "limit": 60,
  "retry_after_seconds": 17
}
```
