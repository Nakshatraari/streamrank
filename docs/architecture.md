# StreamRank Architecture

## Online path (latency-budgeted)

| Stage | Budget | Implementation |
|---|---|---|
| Feature fetch | 10 ms | `OnlineFeatureStore.user_features` — session genres, recent items |
| Candidate generation | 20 ms | HNSW ANN (two-tower) + trending velocity + bandit fresh + popularity fallback, merged/deduped, seen items excluded |
| Ranking | 30 ms | DIN ranker over ~200-300 candidates with cross-features (treatment variant); retrieval-score ordering (control) |
| Reranking | 10 ms | MMR diversity over genre vectors; final top-N with explanations + propensities |
| Logging | async | Impression log with propensity, source, variant, rank — feeds IPS evaluation |

Measured per-stage p50/p99 ships with every response and aggregates in `/metrics`. Budgets are targets to verify against `artifacts/benchmarks.md`, not aspirations.

## Offline path

1. Interactions split by global time quantiles (train/val/test) — no future leakage.
2. `build_offline_features` replays events in order, snapshotting features before applying each event (point-in-time correctness), using the same update logic as the online store.
3. Two-tower training rows carry history strictly before each target event; in-batch negatives with logQ correction; user-ID dropout for cold-user robustness.
4. Ranker training mixes popularity-sampled and uniform negatives; multi-task loss (BCE engage + MSE watch time).
5. Artifacts: model weights, item embeddings, catalog, train interactions, `metrics.json`, generated `benchmarks.md`.

## Streaming path

Events (`watch`/`like`/`skip`) update decayed item counters (views/likes/velocity, 6h half-life), smoothed CTR (Beta prior), and user session state (recent items, decayed genre vector, 24h half-life). The next `recommend` call reads the updated store, so behavior changes are visible immediately; the training pipeline asserts a liked item disappears from the next feed and measures event-to-visible latency.

## Failure modes designed against

- **Training-serving skew:** shared feature definitions + point-in-time offline replay.
- **Popularity collapse:** logQ correction, mixed negatives, coverage metric, diversity reranking.
- **Cold start:** content features in the item tower, user-ID dropout, bandit exploration slot, popularity/trending fallbacks.
- **Feedback-loop blindness:** propensity logging + IPS; A/B by consistent hashing.
- **Silent latency regressions:** per-stage timing on every request; load test in engine and HTTP modes.

## Scale-up path (what changes at 100x)

Shard the ANN index (and evaluate IVF-PQ for memory), batch ranker scoring, cache stable user embeddings, move online features to shared Redis with pipelined reads, stream item-embedding refresh instead of full rebuilds, sample impression logging, and add candidate-source quotas. Order of work is decided by which stage owns p99 in the load test.
