# FinSight 2.0 — Business and Product Requirements

**Status:** Proposed product direction; requirements will be refined as modules are executed.
**Primary user:** financial analyst researching public-company disclosures.
**Product category:** evidence-backed financial research and filing intelligence.

## 1. Business problem

Analysts repeatedly search long 10-K, 10-Q, and 8-K filings to answer questions about reported figures, management explanations, risks, and changes across reporting periods or companies. Tables, fiscal calendars, terminology, and cross-document comparisons make this work slow. A plausible but unsupported number can be more harmful than no answer because it can flow into research and decision processes.

FinSight aims to reduce the time to locate and synthesize filing evidence while preserving a clear path from each answer back to its source. The product should help an analyst inspect evidence; it must not imply that an AI-generated answer is authoritative or make investment decisions for the user.

## 2. Users and jobs to be done

### Primary user: financial analyst

- Find a reported fact in a filing and see the exact source.
- Understand a narrative disclosure, such as a risk factor or management explanation.
- Compare the same metric across reporting periods or companies.
- Calculate a derived metric from cited inputs and inspect the formula.
- Identify when filings disagree, do not contain the requested information, or use different periods/definitions.

### Secondary user: platform operator (later modules)

- Configure model providers and limits.
- Manage organizations, users, roles, API credentials, and usage.
- Inspect failures, latency, quality, and audit events.

## 3. Product promise and boundaries

**Promise:** FinSight returns useful research answers with inspectable sources, period/entity context, and explicit uncertainty.

**Boundaries:**

- Initial product scope is public-company filings and associated structured SEC facts for a curated universe.
- FinSight is not a broker, investment adviser, trading system, or source of buy/sell recommendations.
- No claim of complete coverage, real-time market data, compliance certification, or production multi-tenant security until built and verified.
- Web search is optional and must be clearly identified as external evidence; filing content must not be sent to it.
- Private or customer documents should not be used until access isolation, retention, and deployment controls are implemented.

## 4. Business outcomes and measures

The first release should demonstrate measurable quality rather than promise business savings before a user study.

| Outcome | Initial measure | Evidence |
|---|---|---|
| Find relevant evidence | Recall@5/10, MRR, NDCG@10 | Versioned retrieval benchmark with judged source IDs |
| Answer from evidence | Citation correctness and claim support rate | Claim-to-source review set and error analysis |
| Handle numeric questions | Calculation correctness and source coverage | Deterministic calculation cases with cited inputs |
| Handle unknowns safely | Unsupported-answer abstention rate | Out-of-corpus and ambiguous-query cases |
| Operate reliably | Success/failure rate, latency by stage, provider fallback outcome | Traces and failure-injection scenarios |
| Protect customer boundaries (later) | Cross-tenant denial tests and audit coverage | Security test report |

Targets will be set after establishing a baseline; do not claim improvement without comparable runs and a fixed dataset/configuration.

## 5. Functional requirements

### Research and retrieval

- Ingest supported filing sources with stable source identifiers and provenance.
- Preserve entity, form, filing date, fiscal period, section, and location metadata where available.
- Support entity, period, filing-type, and section constraints.
- Combine lexical and semantic retrieval; expose each candidate's provenance and ranking information for evaluation.
- Support query rewriting/decomposition only when it improves a defined class of query.
- Rerank candidates and retain traceable source spans.
- Retrieve table facts without losing headers, units, signs, or period labels.

### Answers and calculations

- Provide citations linked to source material, not just a bibliography.
- Distinguish reported values from computed values and show calculation inputs/formula.
- Identify the company, filing, period, units, and definition used.
- Abstain or ask a clarification when evidence is missing, conflicting, or ambiguous.
- Do not treat a model-generated relevance or faithfulness judgment as proof by itself; combine deterministic checks, evaluation, and review.

### Workflow and access (later modules)

- Bound model calls, tool calls, retries, time, and output size.
- Authorize tools server-side; do not let model output grant its own permissions.
- Require human confirmation before any future consequential or external side effect.
- Enforce organization and user access at every document/query boundary.
- Record auditable events without logging secrets or unnecessary sensitive content.

## 6. Non-functional requirements

- **Correctness:** deterministic arithmetic and schema validation for structured values.
- **Traceability:** record source/document version, retrieval configuration, model/provider identity, and prompt/config version for reproducible analysis.
- **Security:** treat user prompts, filings, retrieved text, and model outputs as untrusted; use least privilege and server-side authorization.
- **Privacy:** document what leaves the deployment boundary; local mode is the default until provider data handling is deliberately configured.
- **Reliability:** bounded retries/timeouts, explicit error states, and idempotent ingestion.
- **Performance:** measure end-to-end and per-stage latency before setting service objectives.
- **Maintainability:** modular monolith, typed contracts, dependency injection at integration boundaries, and ADRs for significant choices.
- **Accessibility/usability:** citations and uncertainty should be visible in the analyst workflow, not hidden in logs.

## 7. Product risks and mitigations

| Risk | Mitigation |
|---|---|
| Wrong or misaligned fiscal-period fact | Preserve filing period metadata, use XBRL where appropriate, require source inspection, evaluate period/entity confusion |
| Tables lose units or headers | Table-aware extraction and table-specific benchmark cases |
| Citation exists but does not support claim | Claim-level citation checks and sampled human review |
| Prompt injection in filing content | Treat retrieved content as data; restrict tools independently; test indirect injection |
| Provider timeout causes duplicate billing | Bounded retry policy, idempotency where supported, record attempts and uncertain outcomes |
| Tenant data leakage | Server-enforced tenant scope, isolation tests, audit trail before multi-tenant release |
| Metrics create false confidence | Publish dataset size, annotation method, versions, limitations, and failure cases |

## 8. Success definition

FinSight 2.0 is successful as a portfolio project when a reviewer can run a documented workflow, inspect source-grounded answers, reproduce a retrieval benchmark, observe provider/workflow failures, and verify security controls through tests and traces. It is not successful merely because it uses many frameworks or deploys a complex infrastructure stack.
