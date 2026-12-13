# Target Architecture and Repository Structure

**Target:** modular monolith for API and domain logic, with a separate worker process when asynchronous ingestion is justified. This is a logical target, not the current implemented architecture.

## Logical architecture

```text
Analyst UI / API client
        |
        v
FastAPI application -- authentication / authorization (Module 4)
        |
        v
Application use cases
  |       |          |
  v       v          v
Retrieval AI gateway Workflow runtime
  |       |          |
  +-------+----------+
          |
          v
Response validation: citations, calculations, usage, trace
          |
          v
Qdrant / relational metadata DB / object storage (as justified)

Ingestion API/CLI ---> job queue (only when needed) ---> worker
```

### Architectural boundaries

- **API layer:** request/response validation, authentication hooks, and HTTP concerns. It should not contain retrieval or agent logic.
- **Application layer:** use cases such as `AnswerResearchQuestion`, `CompareFilings`, and `IngestFiling`; orchestrates domain and integration interfaces.
- **Domain layer:** financial concepts, source/period identity, calculation rules, citation/evidence types, policy decisions.
- **Retrieval:** ingestion, parsing, chunking, indexing, query plans, lexical/vector retrieval, fusion, reranking, and evaluation.
- **AI gateway:** provider adapters, model routing, streaming, normalized usage, timeouts, and fallback.
- **Workflow runtime:** explicit state and transitions, tools, permissions, limits, and recovery.
- **Persistence/integrations:** adapters for Qdrant, relational database, SEC APIs, model providers, and optional external search.
- **Observability:** trace/metric/log instrumentation with redaction and controlled retention.
- **Worker:** separate process for long-running ingestion/evaluation jobs if/when the API process should not execute them synchronously.

## Proposed target tree

```text
finsight-rag/
├── README.md
├── pyproject.toml
├── uv.lock                         # adopt a lockfile workflow in Module 6
├── .env.example
├── docker-compose.yml
├── docs/
│   ├── PRODUCT_REQUIREMENTS.md
│   ├── CURRENT_STATE.md
│   ├── ARCHITECTURE.md
│   ├── EXECUTION_PLAN.md
│   ├── adr/
│   └── modules/                    # focused specs as each module starts
├── configs/
│   ├── app.yaml
│   ├── models.yaml
│   └── prompts/                    # versioned prompt templates
├── data/
│   ├── raw/                        # ignored source files; do not commit filings by default
│   ├── processed/                  # ignored local artifacts
│   └── evaluation/                 # reviewed, distributable eval cases and metadata
├── src/finsight/
│   ├── api/                        # HTTP transport and schemas
│   ├── application/                # use cases, ports, orchestration
│   ├── domain/                     # entities, evidence, financial calculations, policies
│   ├── retrieval/                  # ingestion, parsing, chunking, indexes, retrieval, eval
│   ├── ai/                         # provider contracts, adapters, routing, usage
│   ├── workflows/                  # state machines, tool registry, permissions, limits
│   ├── persistence/                # storage adapters and repositories
│   ├── observability/              # tracing, metrics, redaction
│   ├── workers/                    # asynchronous jobs when needed
│   └── settings.py                 # validated configuration/secrets boundary
├── ui/                             # analyst client (Streamlit initially)
├── scripts/                        # thin CLI entrypoints
└── tests/
    ├── unit/
    ├── integration/
    ├── security/
    └── e2e/
```

The target layout groups code by cohesive capability and separates transport, application workflows, domain rules, and external adapters. It is intentionally a target: do not move modules en masse before Module 1 clarifies contracts. Keep the current tree working while extracting boundaries incrementally.

## Data and evidence model

Use stable identifiers at distinct levels:

- **Source document:** issuer CIK, accession number/source URI, form, filed date, report period, checksum, parser version.
- **Evidence unit:** document ID, section/table identity, page or HTML anchor when available, source span, normalized text, extraction/parser version.
- **Financial fact:** taxonomy/concept, value, unit, period start/end or instant, dimensions/context, source filing/accession, amendment status.
- **Retrieval run:** query, filter set, corpus/index version, embedder/reranker/model versions, candidate source IDs, ranks/scores, timings.
- **Answer claim:** claim text/value, cited evidence IDs, calculation expression/inputs when derived, verification status.

Do not use a fiscal year string alone as the period identity. Preserve exact filing/report dates and units; fiscal years and quarters vary by issuer.

## Security and trust boundaries

- Model-generated text never authorizes access or tool permissions.
- Tenant filtering must be enforced in authenticated server context and validated at storage boundaries.
- Retrieved filing text is untrusted data and must not be interpreted as system instructions.
- Do not pass filing contents to external search providers; send only minimized search queries when external search is enabled.
- Secrets belong in environment/secret stores, never source, prompts, logs, or serialized traces.
- Raw prompts, source text, and outputs require a deliberate retention policy and redaction plan before hosted deployment.

## Implemented provider boundary (Module 2)

The chat gateway is implemented in `src/finsight/llm/`. Current Ollama generation scripts call its LangChain-compatible wrapper; embeddings remain separate under `src/finsight/indexing/embeddings.py`. Provider SDKs are imported only when selected. OpenAI, Anthropic, and Gemini credentials are read from the configured environment variable and are never stored in YAML. Gateway logs record safe provider/model/attempt/timing metadata and omit prompt, completion, credential, and raw SDK error text. See the Module 2 guide for retry, streaming, pricing, and integration limitations.

## Architecture quality attributes

1. Reproducible evaluation and retrieval configuration.
2. Explainable provenance from answer to evidence.
3. Replaceable provider and storage adapters without rewriting product use cases.
4. Bounded workflow execution and explicit failure states.
5. Tenant isolation and auditability before real customer data.
6. Observable latency, cost, and quality without collecting unnecessary sensitive data.
