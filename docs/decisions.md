# Decision Log

Write each decision in your own words as we make it. This file becomes interview prep:
what we chose, what we rejected, what measurement settled it, what breaks at 100× scale.

## Template

### YYYY-MM-DD — Decision title
- **Context:**
- **Options considered:**
- **Decision:**
- **Evidence (benchmarks):**
- **Trade-offs / what breaks at scale:**

---

### 2026-12-17 — Project #1 direction: two-stage real-time recommendation platform
- **Context:** First of three FAANG-level resume projects; must teach ML systems + serving + streaming with measurable outcomes.
- **Options considered:** (a) StreamRank recommender, (b) distributed LLM inference platform, (c) distributed vector search engine.
- **Decision:** Recommend (a) first; (b) and (c) become Projects #2/#3. Pending Nakshatra's confirmation.
- **Evidence:** Meta Instagram Explore multi-stage ranking + Two Towers; Netflix unified serving/candidate generation/feature fetching; Google/YouTube two-stage lineage.
- **Trade-offs:** Less GPU-infra depth than (b) initially; mitigated by from-scratch HNSW and load-tested serving.

### 2026-12-17 — Build end to end now, with walkthrough for ownership
- **Context:** Nakshatra asked Muse to build StreamRank end to end, superseding the docs-first phase-by-phase plan, while keeping the goal of genuinely understanding the system.
- **Decision:** Implement the full system (data, HNSW, two-tower, ranker, feature store, serving, API, tests, benchmarks) and pair it with `docs/walkthrough.md` checkpoints, this decision log, and interview prep. Ownership is earned by working the checkpoints and running ablations, not by typing every line.
- **Trade-offs:** Faster to a complete, measurable system; risk of shallow familiarity mitigated by checkpoint questions and required ablation experiments.

### 2026-12-17 — Synthetic catalog by default, MovieLens loader included
- **Context:** Need reproducible training/benchmarks without a 250MB download gating the first run.
- **Options considered:** (a) MovieLens-only, (b) synthetic-only, (c) synthetic default + MovieLens loader.
- **Decision:** (c). The synthetic generator encodes latent genre preferences, item quality, and explicit popularity bias, so models face real signal and real bias; the loader swaps in MovieLens with the same schema/splits/metrics.
- **Trade-offs:** Synthetic metrics prove system correctness and relative gains, not real-world CTR. Resume claims must describe the setup honestly and ideally be re-run on MovieLens before external use.

### 2026-12-17 — logQ correction for in-batch negatives
- **Context:** In-batch sampled softmax over-samples popular items as negatives.
- **Decision:** Subtract log sampling probability from logits (Yi et al. 2019), behind a config flag for ablation.
- **Evidence:** To be measured: retrain with `logq_correction=False`, compare Recall@100 + coverage, record here.
- **Trade-offs:** Correction adds variance for rare items; smoothing (+1 counts) bounds it.

### 2026-12-17 — HNSW from scratch, FAISS as comparator
- **Context:** Retrieval latency/recall is a headline claim; calling FAISS alone would hide the mechanism.
- **Decision:** Implement HNSW (Malkov & Yashunin) in pure Python/NumPy; benchmark exact vs scratch HNSW vs FAISS across ef values.
- **Trade-offs:** Python HNSW loses on raw QPS to optimized C++; wins on explainability. Production choice at scale would be FAISS/sharded IVF-PQ — the benchmark curve is the evidence for that conversation.

### 2026-12-17 — Validation checkpoint selection after temporal overfitting
- **Context:** A longer/hotter two-tower run (30 epochs, dim 96, temperature 0.05) cut training loss from 5.02 to 3.58 but *lowered* future-period Recall@100 from 0.111 to 0.087. Training loss and future recall diverged — classic temporal overfitting.
- **Decision:** Select the shipped checkpoint by validation Recall@100 (evaluated every 5 epochs on the validation time slice, exact search), restoring the best epoch instead of the last. Reverted to dim 64 / temperature 0.07.
- **Evidence:** Final run reports `two_tower_best_val_recall@100` and `two_tower_best_epoch` in `artifacts/metrics.json`; test metrics are computed once, after selection, on the untouched test slice.
- **Trade-offs:** Validation selection spends the val slice on model choice (it can no longer give an unbiased estimate); the test slice remains the honest final number.

### 2026-12-17 — Ranker cross-feature parity (skew bug found by A/B readout)
- **Context:** With the early-stopped two-tower, treatment (ranker + MMR) scored *below* control (retrieval order): NDCG@10 0.0142 vs 0.0166, despite higher coverage. Diagnosis: ranker cross-features included retrieval_score/CTR/trending columns that were zero-filled in training, so their weights were untrained; serving fed real values into random weights.
- **Decision:** Ranker cross-features are now only genre_match, retrieval_score, popularity, quality, recent_similarity — each computed in training with the trained two-tower exactly as serving computes it. Dynamic CTR/trending signals enter via candidate generation instead. MMR lambda raised 0.7 -> 0.85 to reduce the relevance cost of diversity.
- **Evidence:** A/B readout in `artifacts/benchmarks.md` (treatment vs control rows) before/after the fix.
- **Trade-offs:** Ranker cannot yet use live CTR/trending as cross-features; adding them correctly requires point-in-time features for sampled negatives too (roadmap item), not just positives.

### 2026-12-17 — Retrieval hard negatives for the ranker: tried, rejected
- **Context:** After the skew fix, treatment still trailed control slightly (NDCG@10 0.0155 vs 0.0166). Hypothesis: ranker trained against popularity/uniform negatives never learns to discriminate within the retrieval distribution, so we added retrieval top-100 hard negatives.
- **Result:** Treatment collapsed — Recall@100 0.0752 vs control 0.1532. Diagnosis: retrieval top-k is dense with *false negatives* (items the user likes but hasn't reached yet); labeling them click=0 teaches the ranker to demote what retrieval correctly surfaces, and the retrieval_score cross-feature becomes anti-correlated with the label.
- **Decision:** Revert to popularity+uniform negatives. The correct production fix is impression-based negatives (shown but not clicked) from propensity logs, which requires logged serving data — listed as roadmap work, not faked offline.
- **Evidence:** A/B rows in `artifacts/benchmarks.md` across the three runs (pre-fix 0.0142 NDCG, skew-fix 0.0155, hard-negatives 0.0066).

### 2026-12-17 — Point-in-time offline features via event replay
- **Context:** Training features computed with future information leak labels and inflate offline metrics.
- **Decision:** Offline builder replays events in timestamp order and snapshots features before applying each event, reusing online update logic.
- **Trade-offs:** Replay is O(events) sequential; at production scale this becomes a streaming join (Flink/Beam) with watermarks — same semantics, distributed execution.
