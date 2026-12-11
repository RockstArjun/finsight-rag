# Industry Landscape: Financial Research AI

**Reviewed:** 2026-12-12. Product descriptions below summarize vendor-published material and are not independent quality assessments.

## Existing products in the problem space

| Product | Publicly described overlap with FinSight | Important distinction |
|---|---|---|
| AlphaSense | Generative financial research over filings, transcripts, structured financial data, premium research, and internal content; inline citations and multi-step research workflows. | Broad commercial content and research platform, including licensed/premium data and enterprise workflows. |
| Bloomberg Terminal / Bloomberg AI | Financial research workflow across connected financials, transcripts, filings, news, analytics, and cited AI answers. | Integrated data, analytics, research, and professional network ecosystem. |
| Quartr Pro / Quartr API | Public-company IR material, filings, transcripts, presentations, AI chat, and source traceability; API exposes structured IR datasets. | Strong focus on first-party IR/event material and broad public-company coverage. |

Vendor descriptions: [AlphaSense financial research platform](https://www.alpha-sense.com/solutions/financial-research-platform/), [AlphaSense financial data integration](https://help.alpha-sense.com/hc/en-us/articles/48564174120595-Financial-Data-Integration-into-Generative-Search), [Bloomberg equity analyst workflow](https://professional.bloomberg.com/institutions/equity-analyst), [Quartr Pro](https://quartr.com/products/quartr-pro), [Quartr API](https://quartr.com/products/quartr-api).

## What this means for FinSight

The broad product concept is validated, but it is not novel by itself. Commercial platforms already offer natural-language research, financial/document search, comparisons, and citations. Their advantages include scale, licensed data, coverage, distribution, and established workflows. FinSight should not claim to replace them or match their coverage.

FinSight can stand out as an **open, inspectable engineering project** by publishing:

- a repeatable retrieval benchmark and honest failure analysis;
- source-level traceability and deterministic calculations;
- a clear comparison of unstructured filing retrieval with structured SEC XBRL facts;
- observable provider failure/fallback behavior and usage accounting;
- tests that demonstrate bounded tools, tenant isolation, and prompt-injection defenses;
- documented tradeoffs, limitations, and reproducible local deployment.

The portfolio's differentiator is the quality of its engineering evidence and learning trail, not a larger feature checklist.

## Product positioning

Initial positioning: **a learning and research prototype for evidence-backed analysis of a curated set of public-company filings**. It should be compared against commercial tools to understand user expectations, not presented as a production alternative. A plausible longer-term product niche would require user discovery—for example, a private/local deployment, a transparent benchmark harness, or a focused workflow not served well by existing systems. We should not select that niche without analyst interviews or another source of user evidence.

## Questions to answer through discovery

1. Which analyst task is most painful: locating a fact, tracing a narrative change, comparing periods, or validating a calculation?
2. Which source coverage and data permissions are necessary for that task?
3. What level of citation granularity lets an analyst verify an answer quickly?
4. Is local/on-prem processing a real requirement for the intended user, or only an implementation preference?
5. What does the analyst currently use, and what would make them trust or reject FinSight?
