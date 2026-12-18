# ADR 0003: Combine Filing Evidence with Structured Financial Facts

- Status: Proposed
- Date: 2026-12-12

## Context

Filing prose and tables are essential for explanations, but reliable numeric comparisons also require explicit periods, units, and concepts. SEC EDGAR exposes public submissions and extracted XBRL company facts.

## Decision

Evaluate a dual evidence path: use retrieval over filing text for narrative questions and use structured facts for supported numeric questions. Both paths must return filing provenance and exact period/unit metadata. Do not treat XBRL as universally complete or use it to replace narrative retrieval.

## Consequences

- Numeric answers can preserve structured units and temporal context.
- Fact normalization, taxonomy concepts, dimensions, amendments, and fiscal calendars require careful handling.
- Benchmarks should label structured fact versus narrative retrieval cases separately.

## Revisit when

The retrieval pipeline compares extraction quality, coverage, source provenance, and implementation cost on representative filings.
