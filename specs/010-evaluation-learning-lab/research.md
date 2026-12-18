# Research & Design Decisions: Evaluation Learning Lab

## 1. Pure TypeScript Metrics Mirror vs. Backend Preview API
- **Decision**: Port `src/finsight/evaluation/metrics.py` (`recall_at_k`, `reciprocal_rank`, `ndcg_at_k`) to pure TypeScript in `web/src/features/evaluation/metricsMath.ts` rather than adding a round-trip API endpoint for slider/reorder recalculations.
- **Rationale**: Each reorder or grade click in `MetricPlayground` or candidate grading updates UI bars immediately at 60fps (`0 ms` network latency) and works cleanly offline in unit tests or unauthenticated sandboxes. Automated tests verify exact numeric parity with Python (`0.6652` for the Handbook worked example `[0, 3, 2]`).

## 2. Backend Projection of `data/evaluation/reports/latest.json`
- **Decision**: Summarize `latest.json` inside `services.evaluation_report()` rather than modifying the offline benchmark runner output format on disk.
- **Rationale**: `data/evaluation/reports/latest.json` is `3.7 MB` on disk because CLI benchmark tools store 24 full filing chunk texts per query across 4 modes (`13 * 4 * 24 = 1,248` chunks). Keeping the full raw JSON file on disk preserves offline CLI auditability while projecting lightweight query summaries (`~15 KB`) over HTTP cuts network transfer by **>99.5%**.

## 3. GPU-Composited `scaleX` Bars vs. Heavy Chart Libraries
- **Decision**: Build horizontal metric comparison bars using Framer Motion `motion.div` animating `scaleX` (`transformOrigin: 'left'`) + CSS grid instead of installing Chart.js or Recharts.
- **Rationale**: Zero additional npm bundle weight, zero `npm audit` supply-chain surface, true GPU-composited `transform` animations per `AGENTS.md` §4, and straightforward accessibility (`aria-label`, text values, `#1 Best` badges).

## 4. Handling Unretrieved Relevant Chunks in Playground nDCG@5
- **Decision**: When `totalRelevantInCorpus` exceeds the count of positive grades currently visible in the 5-slot strip, the ideal ranking (`IDCG@5`) accounts for those unretrieved corpus-relevant chunks using Grade `3` (maximum direct answer), identical to constructing full corpus qrels passed to `ndcg_at_k`.
- **Rationale**: Matches true retrieval behavior: if a query has 3 relevant passages in the corpus and top-5 only retrieved 1 of them, nDCG@5 cannot score `1.0` simply because the other 2 were missed!
