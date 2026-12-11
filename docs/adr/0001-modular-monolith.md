# ADR 0001: Start as a Modular Monolith

- Status: Accepted
- Date: 2026-12-12

## Context

FinSight is an early portfolio project with incomplete end-to-end workflows. Premature service separation would add deployment and operational work before boundaries or scaling needs are known.

## Decision

Build API, application use cases, domain rules, retrieval, AI gateway, and workflows as clear modules in one deployable application. Introduce a separate worker process when long-running ingestion/evaluation requires independent execution. Extract services only in response to measured ownership, scaling, reliability, or security needs.

## Consequences

- Simpler local development and debugging.
- Interfaces and dependency boundaries still need discipline to prevent a monolith from becoming tightly coupled.
- Separate worker deployment may be justified before microservices.
- Kubernetes is not a baseline requirement.

## Revisit when

Measured workload or independent operational/security requirements justify a separately deployed component.
