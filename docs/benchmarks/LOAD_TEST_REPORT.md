# FinSight 2.0 — Production Load Test & Bottleneck Report (Module 6)

**Date**: 2026-12-18  
**Branch**: `codex/module-6-production-infrastructure` (`k6 v0.57.0`)  

## 1. Environment & Workload Profile

| Dimension | Configuration Tested |
|---|---|
| **Host Machine** | Apple M2, 8 CPU cores, 16 GiB RAM (Docker Desktop for macOS) |
| **API Service** | `finsight-api` (`uvicorn finsight.api.main:app`, single process/worker) |
| **Vector & Sparse Corpus** | `qdrant/qdrant:v1.18.2` (`finsight_filings_module1_v2`, **11,712** indexed chunks) + in-process BM25 snapshot (`d207f41b63af1996`) |
| **Auth / Persistence** | `AUTH_ENABLED=true` (HS256 JWT), `agent_run_store=postgres`, `enterprise_store=postgres`, `observability_store=postgres` (PostgreSQL 16 local host) |
| **Observability** | `OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318/v1/traces` (`otel-collector` -> Jaeger active) |
| **Rate-Limiting Override** | `RATE_LIMIT_PER_MINUTE=10000` during throughput runs (so latency reflects API/retrieval rather than deliberate `429` throttling; org daily quotas temporarily raised during burst runs and restored to `500/100/50` afterward) |

## 2. Measured Results

| Scenario (`loadtest/k6/`) | Workload | Requests / Runs | Error Rate | Min | p50 (Median) | p90 | p95 | p99 | Max | Throughput |
|---|---|---|---|---|---|---|---|---|---|---|
| `health.js` | 10 constant VUs / 15s (`GET /api/v1/health`) | **8,216 reqs** | **0.00%** | 7.91 ms | **17.11 ms** | 21.94 ms | **25.15 ms** | **39.20 ms** | 254.99 ms | **547.56 req/s** |
| `retrieval.js` | 2 -> 6 ramping VUs / 25s (`POST /api/v1/retrieval/search` rotating `hybrid`/`dense`/`sparse`, `top_k=5`, `candidate_k=24`) | **403 reqs** | **0.00%** | 21.02 ms | **105.62 ms** | 152.76 ms | **167.63 ms** | **182.64 ms** | 1.85 s | **15.96 req/s** |
| `agent_run.js` | 2 VUs x 2 iterations (**4 agent runs**, `POST` + poll `GET`) | **104 HTTP reqs** (4 runs) | **0.00%** | 5.96 ms | 17.83 ms *(HTTP)* / **38.32 s** *(e2e iter)* | 973.95 ms | **1.21 s** *(HTTP)* / **46.05 s** *(e2e iter)* | 2.62 s | 2.66 s *(HTTP)* / 46.05 s *(e2e)* | 1.36 HTTP req/s |
| `chat_optional.js` | 1 VU x 2 iterations (`POST /api/v1/gateway/chat/stream`, Ollama `gemma4:12b-mlx`, 60s client timeout) | **2 SSE requests** | **50.00%** *(1 cold-start >60s timeout)* | 31.48 s | 51.31 s | 1m07s | 1m09s | 1m10s | 1m11s | 0.018 req/s |

## 3. Threshold Compliance & Observations

- **`health.js`**: Passed all thresholds (`p95 = 25.15 ms < 500 ms`, `failed = 0.00%`). Confirms FastAPI middleware (`X-Correlation-ID` + memory rate-limit lookup + PostgreSQL `SELECT 1` health checks) sustains >540 req/s on 1 worker.
- **`retrieval.js`**: Passed all thresholds (`p95 = 167.63 ms < 3000 ms`, `failed = 0.00%`). Warm queries (`hybrid`/`dense`/`sparse`) sustain ~16 req/s on 6 VUs with tight tail behavior (`p99 = 182.64 ms`); `max = 1.85 s` reflects initial query warmup / synchronous embedding + Qdrant RPC + BM25 scoring.
- **`agent_run.js`**: 4/4 runs accepted (`202`) and reached terminal completion within ~30.6s–46.1s per end-to-end research workflow.
- **`chat_optional.js`**: Both iterations received SSE `data:` chunks; iteration 2 completed in `31.48 s` (200 OK), whereas cold iteration 1 exceeded `k6`'s `60s` client timeout while Ollama loaded `gemma4:12b-mlx` into unified memory.

## 4. Identified Bottlenecks & Limitations

1. **Local LLM Synthesis Latency**: End-to-end `agent_run.js` (~38s median) and `chat_optional.js` (~31.5s warm) are bound almost entirely by local `gemma4:12b-mlx` generation in Ollama on an 8-core Apple M2 rather than FastAPI or Qdrant. Cloud providers or smaller quantized local models directly reduce tail latency.
2. **Single-Worker Retrieval Contention**: Running `uvicorn` with 1 worker serializes synchronous CPU-bound query embedding (`bge-m3` via Ollama/CPU) and BM25 scoring under higher concurrency (`max = 1.85 s`). Horizontal scaling of stateless API replicas behind a load balancer requires shared rate limiting (`RATE_LIMIT_BACKEND=redis`) and externalized job execution (`JOB_BACKEND=redis`), both added in Module 6.
3. **Long-Running Jobs vs. API Threads**: Without `JOB_BACKEND=redis`, agent runs and evaluation jobs share API worker process pools and memory. Offloading them to `finsight-worker` (`rq`) isolates API request latency from heavy background evaluations (such as CPU cross-encoder reranking).
4. **Measurement Scope**: Load tests ran on a single local Docker Desktop host (macOS VM overhead) against 11,712 chunks rather than a multi-node network topology; cloud-hosted latency/network hops are not represented here.
