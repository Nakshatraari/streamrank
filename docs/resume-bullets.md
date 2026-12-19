# StreamRank — Resume Bullets (fill from artifacts/benchmarks.md)

Rule: every number below must match `artifacts/metrics.json` from the run
you cite. If you re-run on MovieLens, update the numbers and the dataset
description. Never round a measured number into a stronger claim.

## Project line

**StreamRank — Real-Time Two-Stage Recommendation Platform** · Python, PyTorch, FastAPI, FAISS · [GitHub link]

## Bullets (choose 3-4, strongest first)

- Built a two-stage recommendation platform (PyTorch two-tower retrieval with logQ correction + DIN-style attention ranking) that improved Recall@100 from **0.114 to 0.154 (+36%)** and NDCG@10 from **0.012 to 0.017** over an item-item cosine baseline (2.8x a popularity baseline) on a time-based split over **2,000 users / 5,000 items / 90,000 interactions**, using validation-checkpoint selection to control temporal overfitting.
- Implemented an HNSW approximate-nearest-neighbor index from scratch and benchmarked it against exact search and FAISS across ef values (scratch HNSW: **0.995 Recall@100 at ef=800**); a catalog-scaling study showed exact search collapsing from 5,509 QPS at 5k items to **55 QPS at 200k**, where HNSW sustained **6,114 QPS at 0.955 recall**.
- Designed a streaming feature store with exponentially decayed online features and point-in-time-correct offline replay to eliminate training-serving skew; user actions are reflected in the next feed within **12.5 ms p50**, with per-stage latency observability (serving total **p50 13.3 ms / p99 67.6 ms** against an 80 ms budget; load test 19.8 RPS, p99 45.7 ms).
- Added consistent-hashing A/B experimentation and propensity-logged IPS offline evaluation over **403,000 logged impressions**, plus Thompson-sampling exploration for cold-start items; the A/B readout caught and helped fix a ranker training-serving skew (zero-filled cross-features), and a retrieval hard-negative experiment was rejected on measured evidence (false negatives halved treatment recall). Served via FastAPI with a live demo UI, Docker/Render deployment configs, GitHub Actions CI, and 14 automated tests.

## Honest framing notes

- Default metrics are on a reproducible synthetic catalog with known
  popularity bias; say "synthetic catalog" if asked, and re-run on
  MovieLens (`--movielens`) for real-data numbers before applications.
- Latency numbers are single-machine CPU measurements; describe them as
  such. The engineering claim is the per-stage budget discipline and the
  measured bottleneck analysis, not datacenter-scale throughput.
- Be ready to explain logQ correction, point-in-time joins, IPS clipping,
  and the HNSW ef trade-off — those are the bullets' depth charges.
