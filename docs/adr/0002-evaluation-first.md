# ADR 0002: Make Retrieval Evaluation the First Delivery Milestone

- Status: Accepted
- Date: 2026-12-12

## Context

Retrieval, chunking, BM25, hybrid fusion, and reranking components exist, but the current evaluation set and runner do not yet establish repeatable measured quality. Downstream agent and provider work would be difficult to assess without a baseline.

## Decision

The retrieval layer first stabilizes metadata and corpus identity, expands the judged dataset, and compares vector, lexical, hybrid, and reranked retrieval using fixed metrics and error analysis.

## Consequences

- Some planned features wait until the baseline exists.
- Dataset annotation and source provenance require focused effort.
- We can reject complexity that does not improve measured quality or analyst usefulness.

## Revisit when

The benchmark reveals a more urgent foundational issue, such as source licensing, unsupported document formats, or a broken ingestion contract.
