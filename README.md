# FinSight — Financial Research Intelligence Platform

FinSight is an evolving portfolio project for researching public-company filings with evidence-backed answers. The project is being developed in six staged modules, starting with retrieval quality and progressing toward provider reliability, controlled workflows, tenant security, observability, and deployment.

> **Current state:** this repository contains an early implementation, not a production-ready platform. Retrieval, ingestion, and UI components exist, while significant API, graph, citation, evaluation, and security paths remain incomplete. See [the execution plan](docs/EXECUTION_PLAN.md) and [current state](docs/CURRENT_STATE.md) before relying on any capability.

## Product goal

Help financial analysts find, compare, and calculate facts from company filings, while showing the evidence and calculation behind each answer. FinSight is an analyst research aid, not an investment adviser or an execution/trading system.

Initial scope: public SEC filings for a curated company set. Private-document ingestion, real-time market data, production multi-tenant hosting, and investment recommendations are out of scope until explicitly specified.

## Six modules

1. [Advanced Retrieval Engine](docs/EXECUTION_PLAN.md#module-1--advanced-retrieval-engine)
2. [Multi-Provider AI Gateway](docs/EXECUTION_PLAN.md#module-2--multi-provider-ai-gateway)
3. [Controlled Agent Runtime](docs/EXECUTION_PLAN.md#module-3--controlled-agent-runtime)
4. [Enterprise Backend](docs/EXECUTION_PLAN.md#module-4--enterprise-backend)
5. [AI Observability](docs/EXECUTION_PLAN.md#module-5--ai-observability)
6. [Production Infrastructure](docs/EXECUTION_PLAN.md#module-6--production-infrastructure)

Each module has a problem statement, bounded scope, learning outcomes, and evidence of completion. Modules are sequential; we will not add infrastructure or agents without a product need and a way to evaluate the result.

## Documentation

- [Business and product requirements](docs/PRODUCT_REQUIREMENTS.md)
- [Execution plan and module acceptance criteria](docs/EXECUTION_PLAN.md)
- [Module 1 detailed retrieval plan](docs/modules/MODULE_1_ADVANCED_RETRIEVAL.md)
- [Current implementation assessment](docs/CURRENT_STATE.md)
- [Industry landscape](docs/INDUSTRY_LANDSCAPE.md)
- [Portfolio and public showcase plan](docs/PORTFOLIO_SHOWCASE_PLAN.md)
- [Target architecture and repository structure](docs/ARCHITECTURE.md)
- [Architecture decision records](docs/adr/README.md)
- [Project blueprint](PROJECT_BLUEPRINT.md)
- [Agent workflow specification](AGENT_SPECIFICATIONS.md) (design intent; see current-state notes for implementation status)

## Repository structure

The current tree is documented separately from the proposed target tree in [Architecture](docs/ARCHITECTURE.md). The target is a modular monolith with a separate worker process when asynchronous ingestion is justified; it is not a commitment to microservices or Kubernetes.

## Development

Environment setup and run commands are being reconciled with the actual code as part of Module 1. The commands in older project notes may describe unfinished paths. Do not treat the application as production-ready or use real sensitive customer documents yet.

## Guiding principles

- Evidence before confident answers; abstain when sources are insufficient.
- Deterministic code for arithmetic, access control, and citation validation.
- Measure retrieval and answer quality on versioned, reviewed examples.
- Treat filing text and model output as untrusted input.
- Keep provider and storage integrations behind replaceable interfaces.
- Document tradeoffs and limitations instead of claiming production readiness.
