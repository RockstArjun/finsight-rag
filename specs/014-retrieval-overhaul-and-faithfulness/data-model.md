# Data Models & Caching Contracts: Spec 014

## 1. Faithfulness Evaluation Result Schema
- `faithfulness_score` (`float`, `0.0..1.0`): weighted ratio of `supported` claims to total factual claims (`1.0` when all claims supported or explicit abstention with zero unsupported claims).
- `numeric_accuracy` (`float`, `0.0..1.0`): fraction of numeric mentions in non-abstaining answer sentences whose normalized magnitude matches at least one number in its cited evidence chunks (`1.0` if no numbers appear).
- `citation_coverage` (`float`, `0.0..1.0`): propagated from `validate_citations()`.
- `claims` (`list[ClaimAudit]`):
  - `sentence` (`str`)
  - `status`: `"supported" | "numeric_mismatch" | "invalid_citation" | "uncited"`
  - `cited_ids` (`list[str]`)
  - `unknown_ids` (`list[str]`)
  - `numeric_mentions` (`list[str]`)
  - `mismatched_numbers` (`list[str]`)
- `hallucinated_numbers` (`list[str]`): flat sorted/ordered list of raw numeric tokens from `mismatched_numbers`.
- `abstention_detected` (`bool`): whether the answer explicitly refuses/states evidence is insufficient.

## 2. Tenant-Scoped Cache Key Invariants
- **Embedding cache key**: `finsight:emb:{embed_model_id}:{sha256(normalized_query)}` (embeddings are pure functions of query text + model, containing zero tenant data).
- **Search cache key**: `finsight:search:v1:{tenant_id_or___public__}:{snapshot_id}:{tenant_epoch}:{mode}:{top_k}:{candidate_k}:{expand_context}:{sha256(canonical_filters)}:{sha256(normalized_query)}`.
- **Invalidation**: `invalidate_tenant(org_id)` increments `tenant_epoch` (both in local memory and Redis `INCR finsight:search:epoch:{org_id}`) whenever private documents are created or deleted for `org_id`.
