# Phase 0 — Foundations & Data (Milestone 1)

Goal: an honest baseline table that every later phase must beat.

## Concepts to learn first (we'll go through these together)
- [ ] The recommendation funnel: retrieval (recall) vs. ranking (precision) vs. reranking
- [ ] Implicit feedback: clicks/watches/skips are noisy labels, not ratings
- [ ] Why random train/test splits leak in recommender systems (time-based splits)
- [ ] Metrics: Recall@K, NDCG@K, coverage — what each rewards and hides

## Setup tasks
- [ ] Confirm constraints: hours/week, recruiting timeline, machine/GPU access
- [ ] Python environment (3.11+), repo initialized, Docker Compose skeleton
- [ ] Download MovieLens 25M; inspect schemas (ratings, movies, tags, links)
- [ ] EDA notebook: user/item counts, sparsity, popularity distribution, time range

## Build tasks
- [ ] Time-based split: train < T, validation, test (document the cutoffs)
- [ ] Evaluation harness: Recall@10/50/100, NDCG@10, catalog coverage
- [ ] Baseline 1: global popularity (with time-decayed variant)
- [ ] Baseline 2: item-item cosine similarity from co-occurrence
- [ ] Record baseline table in README (measured, reproducible: seed + command)

## Design note (your words, ~1 page)
- [ ] "Why random train/test splits lie in recommendation systems" → add to `docs/decisions.md`

## Exit criteria
- [ ] Baselines reproduce from a clean checkout with one command
- [ ] You can explain, without notes: funnel stages, leakage, Recall@K vs NDCG@K
