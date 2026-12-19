# StreamRank Guided Walkthrough

You asked for the system built end to end **and** for genuine understanding.
This walkthrough is the bridge: read it module by module, run the checkpoint
at the end of each section, and do not move on until you can answer the
checkpoint questions out loud. That is the difference between owning this
project in an interview and having watched it be built.

## 0. Run it first (15 min)

```bash
cd streamrank
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python -m streamrank.train          # trains + benchmarks everything
PYTHONPATH=src uvicorn streamrank.api:app --port 8000
# open http://localhost:8000  -> like/skip items and watch the feed react
```

Checkpoint: find `artifacts/benchmarks.md`. Which baseline is stronger, and
by how much does the two-tower beat it on Recall@100?

## 1. Data and honest evaluation — `data.py`, `metrics.py`, `baselines.py`

Concepts: implicit feedback, popularity bias in the generating process,
time-based splits, Recall@K vs NDCG@K vs coverage.

Why it matters: every later claim depends on this harness. A random split
would leak each user's future into training and inflate all metrics.

Checkpoint questions:
- Why does a random split leak in recommender systems but not (as badly) in
  image classification?
- Recall@100 can rise while NDCG@10 falls. What system change causes that?
- Why keep a popularity baseline forever, even after the model wins?

Experiment: in `data.py`, find the `0.7 * popularity` term in affinity.
That is the bias your models must learn *around*, not memorize.

## 2. ANN retrieval from scratch — `hnsw.py`, `ann.py`

Concepts: navigable small-world graphs, layered search, M and ef trade-offs,
recall vs QPS vs memory curves.

Read `_search_layer` first: it is a beam search that keeps the `ef` best
candidates seen so far. Then `add`: notice upper layers use ef=1 greedy
routing (cheap), layer 0 uses `ef_construction` (careful).

Checkpoint questions:
- Why does HNSW assign levels geometrically instead of uniformly?
- ef=10 vs ef=200 in the benchmark: what did recall gain, what did QPS lose?
- When would IVF-PQ beat HNSW in production? (Hint: memory at billion scale.)

Experiment: set `M=4` in `benchmark_ann` and re-run the benchmark. Predict
the recall change before you look.

## 3. Two-tower retrieval — `two_tower.py`

Concepts: factorized scoring `u·v`, precomputable item embeddings, in-batch
negatives, sampled-softmax bias, logQ correction, user-ID dropout.

The one-sentence version: the towers cannot see each other, so item vectors
can be indexed offline and serving becomes one user-tower call + ANN lookup.

Checkpoint questions:
- Why can't the two-tower use "user watched this genre yesterday" × "item is
  horror" as a feature? Where does that feature live instead?
- Popular items appear as in-batch negatives more often. What does the model
  learn to do to them, and how does subtracting logQ fix it?
- What does user-ID dropout buy at serving time? Which users need it?

Experiment: set `logq_correction=False` in `config.py`, retrain, compare
Recall@100 and coverage. Write the result in `docs/decisions.md`.

## 4. Ranking with attention — `ranking.py`

Concepts: DIN attention over behavior history, cross-features, multi-task
heads (engage + watch time), popularity-mixed negatives.

Checkpoint questions:
- Mean-pooling history vs DIN attention: construct a user where they rank
  the same candidate oppositely.
- Why train watch time at all if the feed is ordered by engagement?
- Why are pure-uniform negatives too easy, and what does the model learn
  instead of personalization?

## 5. Streaming features — `features.py`

Concepts: exponential decay, Bayesian-smoothed CTR, point-in-time joins,
training-serving skew.

Checkpoint questions:
- The offline builder snapshots features *before* applying each event.
  What leaks if you snapshot after?
- CTR smoothing uses a Beta prior (alpha=2, beta=8). What breaks with raw
  likes/views for a brand-new item?
- Trending uses a 6-hour half-life. What product behavior changes at 1 hour
  vs 7 days?

Experiment: like the same item repeatedly in the demo and watch
`trending_top5` in `/metrics`. Then explain why velocity decays instead of
counting forever.

## 6. Serving, reranking, experimentation — `serving.py`, `experiments.py`

Concepts: multi-source candidate generation, per-stage latency budgets,
MMR diversity, consistent-hashing A/B assignment, propensity logging + IPS,
Thompson-sampling exploration.

Checkpoint questions:
- Why merge trending and fresh candidates *before* ranking instead of
  blending final lists?
- MMR with lambda=1.0 vs 0.7: what user-visible failure does each produce?
- IPS weights are clipped at 20. What variance problem does clipping trade
  against bias?
- Why must A/B assignment be a hash of (experiment, user) rather than a
  coin flip per request?

Experiment: run `python -m streamrank.loadtest --engine --requests 300`.
Which stage owns p99? What would you optimize first at 100x traffic?

## 7. Scale-up discussion (interview rehearsal)

Be ready to answer, using this codebase as the starting point:
- Catalog grows 5K -> 500M items: what changes? (sharded ANN, IVF-PQ,
  embedding refresh pipelines, candidate-source quotas)
- Traffic grows 100x: what breaks first? (feature-store hot keys, ranker
  batching, index memory, logging volume)
- A new item goes viral in 10 minutes: trace its path through trending,
  the bandit, and the next training run.
- Offline NDCG improved but online CTR dropped: list four hypotheses and
  how IPS/A-B data distinguishes them.

## Ownership checklist

- [ ] I can draw the architecture from memory and label every stage's budget
- [ ] I can explain logQ correction without notes
- [ ] I have run one ablation (logQ off, or M changed) and logged the result
- [ ] I can state my three headline numbers and exactly how each was measured
- [ ] I have read every file in `src/streamrank/` at least once
