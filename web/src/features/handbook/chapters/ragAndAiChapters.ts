import type { HandbookChapter } from '../handbookData'

export const RAG_AND_AI_CHAPTERS: HandbookChapter[] = [
  {
    id: 'retrieval-ingestion',
    number: '05',
    badge: 'DATA · HYBRID SEARCH',
    readMinutes: 7,
    title: 'Ingestion, Chunking & Hybrid Retrieval',
    subtitle:
      "Learn why financial documents break ordinary text splitters, how Dense vector search and BM25 lexical matching fix each other's blind spots, and walk through real Reciprocal Rank Fusion (RRF) math step by step.",
    realWorldProblem:
      'If you feed raw SEC 10-K HTML files into a generic fixed-character splitter (`chunk_size=1000`), Markdown/HTML revenue tables get sliced right between the column headers ("FY2024 | FY2023") and dollar numbers ("$391,035M"). Meanwhile, pure vector embeddings often rank narrative discussions above an exact ticker/quarter match.',
    analogy:
      'Vector search reads meaning like a human analyst ("cloud growth" matches "Intelligent Cloud revenue rose"). BM25 works like CTRL+F weighted by rarity ("Services gross margin FY2024 $391,035"). Hybrid RRF puts both judges on a single scoreboard, and a Cross-Encoder Reranker reads the top 24 finalists carefully line-by-line.',
    glossary: [
      {
        term: 'ProseChunker vs. TableChunker',
        meaning:
          'Dual ingestion pipeline: ProseChunker splits paragraphs within `tiktoken` token limits while resetting overlap on section changes; TableChunker keeps tables atomic and repeats column headers if an oversized table must split between rows.',
      },
      {
        term: 'Dense Vector (`bge-m3`, 1024-dim)',
        meaning:
          'Turns text into a 1,024-number coordinate vector via Ollama so semantically similar meanings land close together in Qdrant—even without shared exact keywords.',
      },
      {
        term: 'Sparse BM25 (Versioned Safe JSON)',
        meaning:
          'Classical statistical keyword scoring (`k1`, `b`) stored in a zero-pickle JSON snapshot (`11,712` records). Executes inside API memory in ~30 ms with zero Ollama dependency!',
      },
      {
        term: 'Reciprocal Rank Fusion (RRF)',
        meaning:
          'Merges dense ranks and sparse ranks using `score = 1 / (k + dense_rank) + 1 / (k + sparse_rank)` (`k=60`)—never needing fragile score calibration between cosine similarity and BM25.',
      },
      {
        term: 'Cross-Encoder Reranker (`bge-reranker-v2-m3`)',
        meaning:
          'Unlike bi-encoders (which embed query and chunk separately), a cross-encoder reads `[query + candidate_chunk]` together inside one transformer forward pass for much sharper ranking.',
      },
    ],
    steps: [
      {
        title: 'Parse Filings & Generate Deterministic SHA-256 Chunk IDs',
        detail:
          'HTML/XBRL loaders stamp ticker, form (`10-K`/`10-Q`), fiscal year, fiscal period, section, and chunk type (`prose` or `table`), ensuring Qdrant vectors and JSON BM25 share identical UUIDs (`snapshot_id: d207f41b63af1996`).',
        artifact: 'src/finsight/ingestion/chunkers.py',
      },
      {
        title: 'Extract Entities & Strip Reserved Filter Keys',
        detail:
          'Query analyzer infers tickers/years if mentioned, then `strip_reserved_filters()` removes any caller-supplied `tenant_id`, `visibility`, or `org_id` before enforcing tenant scope.',
        artifact: 'src/finsight/retrieval/filters.py',
      },
      {
        title: 'Retrieve Candidates (Dense, Sparse, Hybrid, or Reranked)',
        detail:
          'Fetch `candidate_k=24` passages from Qdrant and/or BM25, fuse with RRF, and optionally cross-encode top candidates down to `top_k=8`.',
        artifact: 'src/finsight/retrieval/hybrid_retriever.py',
      },
      {
        title: 'Expand Adjacent Parent Context (Optional)',
        detail:
          'When "Expand adjacent context" is checked, FinSight fetches neighboring `chunk_index ± 1` passages inside the same filing and tenant boundary so surrounding footnotes appear cleanly.',
        artifact: 'GET /api/v1/retrieval/corpus',
      },
    ],
    diagramIds: ['retrievalPipeline'],
    sections: [
      {
        heading: 'Zero-Pickle Security & 1-Click Offline Fallback',
        summary:
          'Two practical production hardenings sit inside the retrieval path so local development and cloud deployments remain safe and reliable.',
        bullets: [
          {
            label: 'Why We Replaced Python Pickle With JSON BM25',
            detail:
              'Loading untrusted `.pkl` files executes arbitrary Python code (`pickle`). FinSight writes an atomic, schema-verified JSON BM25 file and asserts 1:1 chunk-ID alignment against Qdrant (`validate_corpus.py`).',
            files: ['src/finsight/indexing/bm25_index.py', 'scripts/validate_corpus.py'],
          },
          {
            label: 'Weighted RRF, Canonical SEC Sections & Tenant-Scoped Cache',
            detail:
              'Hybrid retrieval applies financial synonym expansion (`expand_financial_query`) selectively on BM25, weights Dense embeddings (`1.45`) over Sparse (`0.55`) in RRF (`k=40`), normalizes curly quotes/truncated `Item N` section filters, caches query vectors + search snapshots per `tenant_id` epoch in Redis/memory (`GET /api/v1/retrieval/cache/stats`), and offers a sub-10ms `fast_table_aware` reranker normalizing Markdown financial tables.',
            files: [
              'src/finsight/retrieval/query_expansion.py',
              'src/finsight/retrieval/cache.py',
              'src/finsight/retrieval/reranker.py',
            ],
          },
          {
            label: 'Actionable HTTP 503 + Instant Switch to BM25',
            detail:
              'If Ollama (`127.0.0.1:11434`) is stopped, Dense/Hybrid searches cannot embed your query vector. FinSight returns clear instructions and offers a 1-click "Switch to BM25 (works without Ollama)" button right in the alert.',
            files: ['src/finsight/api/routes.py', 'web/src/features/retrieval/RetrievalPage.tsx'],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Choosing the Right Retrieval Mode Inside Retrieval Lab (`/retrieval`)',
      columns: ['Mode', 'How It Scores Passages', 'Requires Ollama?', 'Best Used For'],
      rows: [
        [
          'Dense',
          'Qdrant cosine similarity over 1024-dim bge-m3 vectors',
          'Yes (embedding)',
          'Conceptual / paraphrased financial strategy questions',
        ],
        [
          'BM25 (Sparse)',
          'Exact term & inverse-document frequency weighting',
          'No (100% offline)',
          'Exact tickers, dollar figures, line items, and fast local exploration',
        ],
        [
          'Hybrid (RRF)',
          'Reciprocal Rank Fusion of Dense + BM25 candidate lists',
          'Yes (embedding)',
          'Balanced recall when queries mix concepts + exact fiscal labels',
        ],
        [
          'Reranked',
          'Hybrid candidates re-scored jointly by bge-reranker-v2-m3',
          'Yes + CPU/GPU',
          'Highest Rank-1 precision when subtle wording distinctions matter',
        ],
      ],
    },
    workedExample: {
      title: 'Step-by-Step Reciprocal Rank Fusion (RRF) Calculation',
      explanation:
        'Suppose Chunk X ranks #1 in Dense and #5 in BM25, while Chunk Y ranks #8 in Dense but is missing from BM25 top candidates. Using standard constant k=60:',
      snippet: `# Formula: RRF(chunk) = 1 / (60 + dense_rank) + 1 / (60 + sparse_rank)

Chunk X (Dense rank 1, BM25 rank 5):
  1/(60+1) + 1/(60+5) = 0.01639 + 0.01538 = 0.03177  -> Wins Rank 1!

Chunk Y (Dense rank 8 only):
  1/(60+8) + 0         = 0.01471          = 0.01471  -> Drops below dual-confirmed evidence`,
    },
    tryIt: {
      title: 'Run an A vs B Experiment in `/retrieval`',
      actions: [
        'Navigate to Retrieval lab (`/retrieval`) from the left sidebar.',
        'Switch to Compare A vs B mode, select `BM25` on Side A and `Hybrid` or `Reranked` on Side B.',
        'Click one of the 4 Guided Presets (like Apple Services gross margin or NVIDIA data center) and inspect the green Up / red Down rank-shift badges!',
      ],
    },
    takeaways: [
      'Financial RAG needs table-aware chunking first—no prompt engineering rescues a table cut in half.',
      'RRF fusion merges semantic and keyword rankings cleanly without incompatible raw-score scales.',
      'All 11,712 chunks (`6,681` tables + `5,031` prose) are inspectable inside Retrieval Lab -> Corpus Explorer.',
    ],
  },
  {
    id: 'evaluation-benchmarks',
    number: '06',
    badge: 'METRICS · QUALITY GATES',
    readMinutes: 6,
    title: 'Evaluation & Retrieval Benchmark Metrics',
    subtitle:
      'Stop tuning RAG by vibes! Master Recall@K, Mean Reciprocal Rank (MRR), and nDCG@K with real worked numbers, learn our 0–3 human grading workflow, and inspect our 4-mode benchmark results.',
    realWorldProblem:
      'Most AI projects tune prompts or top-k blindly after checking 2 cherry-picked questions. Then a code change silently breaks table retrieval on quarterly filings without anyone noticing.',
    analogy:
      'Imagine coaching an archer blindly in the dark. Recall@10 checks "did at least your target arrows hit the board?", MRR asks "how early did you land the first bullseye?", and nDCG@10 checks "did you put the highest-value 3-point bullseyes at Rank 1 and Rank 2 instead of Rank 9?"',
    glossary: [
      {
        term: 'Qrel (Query Relevance Judgment)',
        meaning:
          'A verified human or passage-checked label pairing `(query_id, chunk_id)` with an integer relevance grade (`0` = irrelevant, `1` = marginal context, `2` = strong supporting, `3` = direct exact evidence).',
      },
      {
        term: 'Recall@K',
        meaning:
          'Fraction of ALL known relevant chunks for a query that appear somewhere in the top K results. Measures coverage (did we miss crucial facts?).',
      },
      {
        term: 'MRR (Mean Reciprocal Rank)',
        meaning:
          'Average of `1 / rank_of_first_relevant_chunk` across queries. Putting a relevant passage at Rank 1 scores `1.0`, Rank 2 scores `0.5`, Rank 4 scores `0.25`.',
      },
      {
        term: 'nDCG@10 (Normalized Discounted Cumulative Gain)',
        meaning:
          'Order-sensitive score (`0.0` to `1.0`) rewarding graded relevance (`0..3`) cleanly near the very top ranks, divided by the best possible ideal ordering (IDCG).',
      },
      {
        term: 'reviewed_no_relevant',
        meaning:
          'An explicit review status proving human/verified inspection found zero truly relevant passages in the candidates—preventing unanswerable questions from polluting retrieval quality metrics.',
      },
    ],
    steps: [
      {
        title: 'Inspect Candidates Per Benchmark Query',
        detail:
          'Open Evaluation review (`/evaluation`), pick one of the 13 curated queries (`eval_001`..`eval_013`), and load retrieved candidates in any mode (with 1-click BM25 fallback if offline).',
        artifact: 'src/finsight/evaluation/review.py',
      },
      {
        title: 'Grade 0–3 in Draft vs Finalize Status',
        detail:
          'Draft saves stay isolated (`draft_qrel_count`) and NEVER alter published benchmark metrics until you explicitly save a finalized review (`reviewed_evidence` or `reviewed_no_relevant`).',
        artifact: 'src/finsight/evaluation/dataset.py',
      },
      {
        title: 'Run Single-Flight 4-Mode Benchmark Job',
        detail:
          'Launch an async benchmark across Dense, Sparse, Hybrid, and Reranked with fixed `candidate_k=24`. Single-flight locking (`HTTP 409` if already active) prevents duplicate CPU load.',
        artifact: 'src/finsight/evaluation/runner.py',
      },
      {
        title: 'Compare Quality vs Latency Tradeoffs',
        detail:
          'Inspect per-query slices, latency percentiles, and rank deltas before accepting any retrieval change into production.',
        artifact: 'data/evaluation/reports/latest.json',
      },
    ],
    sections: [
      {
        heading: 'What Our 13-Query / 219-Qrel Benchmark Actually Revealed',
        summary:
          'Running all 4 modes side-by-side over the identical 11,712-chunk corpus surfaced an important real insight: no single aggregate metric crowns one universal winner.',
        bullets: [
          {
            label:
              'Why Reranked Wins MRR (0.7857) Yet Sits Behind Dense on Recall@10 (0.5238 vs 0.7267)',
            detail:
              'Cross-encoder reranking is brilliant at lifting the #1 exact answer to Rank 1, but because it can only re-order the `candidate_k=24` Hybrid pool it received, any chunk Dense found outside that hybrid window is capped. Meanwhile CPU cross-encoding costs ~58 seconds vs ~111 ms Dense!',
            files: ['docs/guides/ADVANCED_RETRIEVAL.md'],
          },
          {
            label: 'Interactive Playground & Live Qrel Preview',
            detail:
              'Test Recall@5, MRR, and nDCG@5 live inside `/evaluation` by reordering simulated passages (`↑`/`↓`) or toggling 0–3 grades via pure TypeScript math matching `src/finsight/evaluation/metrics.py`, then inspect per-query cross-mode failures in our 21 KB compacted benchmark report.',
            files: [
              'src/finsight/evaluation/metrics.py',
              'web/src/features/evaluation/metricsMath.ts',
            ],
          },
          {
            label: 'Canonical Section Normalization & Faithfulness Fact-Checking',
            detail:
              'To close generation hallucination blind spots alongside `eval_007` section-filter mismatches, `evaluate_faithfulness()` (`POST /api/v1/evaluation/faithfulness`) audits every claim sentence against cited chunks—normalizing SEC scales (`$391.0B` vs `391,035 in millions`)—paired with an interactive Faithfulness & Numeric Fact-Check Sandbox in `/evaluation` and CI gate `scripts/eval_gate.py`.',
            files: [
              'src/finsight/evaluation/faithfulness.py',
              'web/src/features/evaluation/components/FaithfulnessSandbox.tsx',
              'scripts/eval_gate.py',
            ],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Measured 4-Mode Benchmark on 13 Reviewed Queries / 219 Qrels (Zero Errors)',
      columns: ['Mode', 'Recall@5', 'Recall@10', 'MRR', 'nDCG@10', 'Median Latency'],
      rows: [
        ['Dense (bge-m3 Qdrant)', '0.4096', '0.7267 (Best)', '0.7273', '0.4391 (Best)', '111.2 ms'],
        ['Sparse (BM25 Offline)', '0.3264', '0.4337', '0.5530', '0.2289', '31.1 ms (Fastest)'],
        ['Hybrid (Dense + BM25 RRF)', '0.3429', '0.5063', '0.6768', '0.3050', '128.1 ms'],
        [
          'Reranked (Cross-Encoder)',
          '0.3377',
          '0.5238',
          '0.7857 (Best)',
          '0.3338',
          '57,983.5 ms (CPU)',
        ],
      ],
    },
    workedExample: {
      title: 'Hand-Calculating Recall@3, MRR & nDCG@3 on One Real Query',
      explanation:
        'Imagine a query has 2 known Grade-3 evidence chunks in the entire corpus, and your retriever returns 3 results graded `[0, 3, 2]`:',
      snippet: `# Returned ranks: [Rank 1: Grade 0, Rank 2: Grade 3, Rank 3: Grade 2]

1) Recall@3 = (relevant found in top 3) / (total known relevant = 2)
            = 2 / 2 = 1.00  (100% coverage)

2) Reciprocal Rank = 1 / (first relevant rank = 2)
                   = 1 / 2 = 0.50

3) DCG@3  = (2^0-1)/log2(2) + (2^3-1)/log2(3) + (2^2-1)/log2(4)
          = 0 + 7/1.585 + 3/2.0 = 4.416 + 1.500 = 5.916
   IDCG@3 = (ideal ordering [3, 2, 0]) = 7/1.0 + 3/1.585 + 0 = 8.893
   nDCG@3 = 5.916 / 8.893 = 0.665`,
    },
    tryIt: {
      title: 'Experiment inside the Evaluation Learning Lab (`/evaluation`)',
      actions: [
        'Use the Interactive Metric Playground at the top of `/evaluation`: pick "Buried Answer (#4)", reorder Rank #4 up to Rank #1, and watch MRR leap from 0.250 to 1.000.',
        'Pick `eval_001` in Human Review (switching to BM25 if Ollama is offline) and watch the Live Score Preview calculate Recall@5, MRR, and nDCG@10 as you assign 0–3 grades.',
        'Switch between `Recall@5`, `Recall@10`, `MRR`, and `nDCG@10` in the 4-Mode Benchmark Visualizer, filter per-query rows, and click `"Inspect & grade ↑"` to jump directly to any failing query.',
      ],
    },
    takeaways: [
      'A cross-encoder reranker improves top-rank precision (MRR), never missing-candidate recall.',
      'Draft qrels remain cleanly quarantined until explicitly finalized—zero accidental benchmark contamination.',
      'Always read Recall@K, MRR, nDCG, and latency side-by-side instead of optimizing one number blindly.',
    ],
  },
  {
    id: 'ai-gateway-chat',
    number: '07',
    badge: 'LLM · STREAMING SSE',
    readMinutes: 5,
    title: 'Multi-Provider AI Gateway & Grounded Chat',
    subtitle:
      'Discover how FinSight talks to local Ollama, OpenAI, Anthropic, and Google Gemini through one standardized adapter interface, streams Server-Sent Events (SSE) token-by-token, and handles retries without double-billing timeouts.',
    realWorldProblem:
      'Hardcoding OpenAI SDK calls straight inside FastAPI routes locks you into one vendor, blocks the HTTP response for 30 seconds until an entire paragraph finishes, and risks double-charging users if you blindly retry timed-out provider calls.',
    analogy:
      'Think of the AI Gateway like a universal power adapter + live news ticker: you plug in Ollama locally for privacy OR flip a config flag to OpenAI/Anthropic/Gemini cleanly, while evidence arrives immediately followed by live streaming words over one open SSE pipe.',
    glossary: [
      {
        term: 'Provider Adapter Pattern',
        meaning:
          'Each vendor (`ollama.py`, `openai.py`, `anthropic.py`, `gemini.py`) translates standard `ChatRequest` inputs into vendor calls and emits normalized `ChatResponse` / `StreamEvent` objects.',
      },
      {
        term: 'SSE (Server-Sent Events)',
        meaning:
          'One lightweight HTTP `text/event-stream` response that pushes structured JSON events (`evidence`, `delta`, `citations`, `done`, `error`) to the browser in real time—simpler and more firewall-friendly than WebSockets.',
      },
      {
        term: 'UsageProvenance',
        meaning:
          'Honest accounting label distinguishing provider-reported token counts from local estimates or missing telemetry (`reported` vs `estimated` vs `unavailable`).',
      },
      {
        term: 'Uncertain Timeout Handling',
        meaning:
          'If a cloud LLM call times out mid-flight, the vendor may STILL bill your request. FinSight records `ErrorCategory` honestly and refuses silent automatic retries on uncertain timeouts.',
      },
    ],
    steps: [
      {
        title: 'Retrieve Grounded Evidence Before Prompting LLM',
        detail:
          'When calling POST /api/v1/gateway/chat/stream, FinSight retrieves top passages first and emits an `evidence` SSE frame immediately—or abstains cleanly if zero passages match.',
        artifact: 'src/finsight/api/services.py',
      },
      {
        title: 'Select Provider & Stream Normalized Deltas',
        detail:
          'Gateway loads configured provider + YAML model pricing (`configs/pricing.yaml`), lazily importing third-party SDKs only when selected.',
        artifact: 'src/finsight/llm/gateway.py',
      },
      {
        title: 'Emit Citations & Attempt Telemetry (`citations`, `done`)',
        detail:
          'After the last `delta`, FinSight validates every inline `[ID chunk_id]` against retrieved chunks, attaches cost estimates, and emits the closing `done` metadata event.',
        artifact: 'web/src/features/ai-gateway/AiGatewayPage.tsx',
      },
      {
        title: 'Support Instant Browser Cancel (`AbortController`)',
        detail:
          'Clicking Stop closes the stream cleanly on client and server without hanging worker threads.',
        artifact: 'web/src/shared/api/client.ts',
      },
    ],
    sections: [
      {
        heading: 'Zero-Secret Provider Catalog & Fail-Safe Retry Policy',
        summary:
          'Learners and security auditors can inspect active model availability at runtime without any API key ever leaving the server process.',
        bullets: [
          {
            label: 'Safe GET /api/v1/gateway/providers Endpoint',
            detail:
              'Reports `configured: true/false`, default models, and fallback configuration per provider—never exposing `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GOOGLE_API_KEY` values.',
            files: ['src/finsight/llm/config.py', 'configs/pricing.yaml'],
          },
          {
            label: 'Categorized Fallback (`AI_MAX_ATTEMPTS` & `AI_FALLBACK_PROVIDER`)',
            detail:
              'Retries bounded to safe deterministic failures (e.g., transient connection/5xx before token emission) and switches cleanly to configured fallback, recording every attempt trace.',
            files: ['src/finsight/llm/types.py'],
          },
          {
            label: 'Interactive Gateway Lab (`/gateway`)',
            detail:
              'Test failover policies, double-billing timeout guards, real `pricing.yaml` token costs, live SSE wire frames, and clickable citation audits completely offline via `gatewaySim.ts`.',
            files: [
              'web/src/features/ai-gateway/AiGatewayPage.tsx',
              'web/src/features/ai-gateway/gatewaySim.ts',
            ],
          },
        ],
      },
    ],
    comparisonTable: {
      caption: 'Supported LLM Adapters & Local-First Privacy Tradeoffs',
      columns: ['Provider', 'Env Keys Required', 'Where Filing Text Goes', 'Notes'],
      rows: [
        [
          'Ollama (Default)',
          'OLLAMA_BASE_URL, GENERATION_MODEL',
          '100% Local Machine',
          'Zero external data egress; works with MLX/Metal GPU on macOS',
        ],
        [
          'OpenAI',
          'OPENAI_API_KEY, OPENAI_MODEL',
          'OpenAI API',
          'Optional extra (`pip install -e .[openai]`); tracked against pricing.yaml',
        ],
        [
          'Anthropic',
          'ANTHROPIC_API_KEY, ANTHROPIC_MODEL',
          'Anthropic API',
          'Optional extra (`pip install -e .[anthropic]`); normalized SSE deltas',
        ],
        [
          'Google Gemini',
          'GOOGLE_API_KEY, GEMINI_MODEL',
          'Google GenAI API',
          'Optional extra (`pip install -e .[gemini]`); supports fallback routing',
        ],
      ],
    },
    workedExample: {
      title: 'Live `text/event-stream` Wire Format From `/api/v1/gateway/chat/stream`',
      explanation:
        'Each SSE chunk carries a `data:` JSON frame so the UI renders retrieved source cards IMMEDIATELY before the first generated word arrives:',
      snippet: `data: {"type": "evidence", "results": [{"chunk_id": "aapl-10k-42", "ticker": "AAPL", "score": 0.89}]}

data: {"type": "delta", "text": "Apple Services net sales grew "}
data: {"type": "delta", "text": "year over year [ID aapl-10k-42]."}

data: {"type": "citations", "cited_ids": ["aapl-10k-42"], "citation_coverage": 1.0}

data: {"type": "done", "provider": "ollama", "model": "gemma4:12b-mlx", "latency_ms": 1420, "estimated_cost_usd": 0.0}`,
    },
    tryIt: {
      title: 'Explore the AI Gateway Learning Lab (`/gateway`)',
      actions: [
        'Test `Rate Limit -> Safe Fallback` vs `Timeout (Double-Billing Guard)` in the offline Policy Simulator and compare real USD query costs in the Token & Cost Estimator.',
        'Click `Load offline demo stream` (or run a live query when signed in) to inspect the discrete `retrieval` -> `text` -> `complete` SSE Wire Frame Timeline.',
        'Click any verified citation chip (`✓ chunk_id`) below the grounded response to scroll directly to its supporting SEC filing passage.',
      ],
    },
    takeaways: [
      'One adapter boundary lets you switch between local Ollama and cloud APIs with zero UI changes.',
      'SSE pushes retrieved evidence first so analysts can read sources while tokens stream.',
      'Retries distinguish safe pre-flight failures from uncertain billed timeouts.',
    ],
  },
]
