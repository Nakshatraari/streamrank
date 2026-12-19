# StreamRank Interview Prep

Short, defensible answers. Each one names the trade-off, because interviewers
are listening for trade-offs, not features.

## "Walk me through your project."
StreamRank is a real-time two-stage recommendation platform. A PyTorch
two-tower model produces user/item embeddings; item embeddings are indexed
in an HNSW ANN index I implemented from scratch and benchmarked against
FAISS. Serving merges ANN candidates with streaming trending and bandit
exploration candidates, ranks them with a DIN-style attention model with
multi-task heads, and reranks for diversity with MMR. A streaming feature
store updates user/item features on every event with exponential decay, and
the offline feature builder replays events point-in-time so training and
serving features match. Every impression is logged with its propensity for
IPS evaluation, and ranking changes ship behind consistent-hashing A/B
assignment. All quality and latency claims are in a generated benchmark
report: baselines vs retrieval vs full pipeline, ANN recall/QPS curves, and
per-stage p50/p99 latency.

## "Why two stages instead of one big model?"
Scoring the full catalog with a deep model per request is O(catalog) neural
evaluations -- seconds of latency and enormous compute. Two-tower retrieval
factorizes scoring into u·v, so item vectors are precomputed and indexed;
serving is one user-tower call plus an ANN lookup (~ms). The ranker then
spends its budget only on hundreds of candidates, where cross-features and
attention are affordable. Retrieval optimizes recall; ranking optimizes
precision. Merging them sacrifices both.

## "What's the weakness of two-tower retrieval?"
No user-item cross-features: the user tower cannot condition on the
candidate. Mitigations: rich history encoding in the user tower, multiple
candidate sources (trending, fresh, popularity) so retrieval recall is not
solely the ANN's responsibility, and a ranker that sees cross-features.

## "How did you handle popularity bias in training?"
In-batch negatives over-sample popular items as negatives, teaching the
model to suppress them. I apply the logQ correction (subtract log sampling
probability from logits, Yi et al. 2019) and mix popularity-sampled with
uniform negatives in ranker training so the model must learn personalization
beyond popularity. Coverage is reported alongside recall to catch
popularity collapse.

## "How do you know a ranking change actually helps?"
Three layers: offline metrics on a time-based split (never random --
leakage), IPS estimates from propensity-logged impressions to correct for
logging-policy bias, and A/B assignment by consistent hashing so users stay
in one variant. Offline gains that don't survive IPS/A-B don't ship.

## "How does the system handle cold start?"
New users: user-ID dropout during training teaches the user tower to work
from history alone; genre preferences and popularity/trending sources fill
the feed until history exists. New items: content features (genres) give
the item tower a meaningful embedding before any interactions, and a
Thompson-sampling bandit budgets exploration impressions so fresh items can
earn history without flooding the feed.

## "Where is latency spent, and what would you optimize at 100x?"
Per-stage p50/p99 is recorded on every request (feature fetch, candidate
generation, ranking, reranking). At 100x: shard the ANN index and move to
IVF-PQ for memory, batch ranker scoring, cache user embeddings for stable
users, move feature reads to a shared Redis with pipelining, and sample
impression logging. The first bottleneck to verify is whichever stage owns
p99 in the load test -- measure before optimizing.

## "What breaks first at 500M items?"
Index memory and embedding freshness. HNSW graph overhead per vector stops
being free; IVF-PQ or sharded HNSW with product quantization becomes
necessary, trading recall for memory. Item embedding refresh becomes a
streaming pipeline problem (new/updated items must enter the index without
full rebuilds), and candidate-source quotas must be managed explicitly so
one source cannot starve the others.

## "Tell me about a design decision you reversed or would revisit."
Candidate answers (pick the one you have actually experimented with):
logQ correction on/off ablation; MMR lambda tuning after seeing
near-duplicate feeds; efSearch chosen from the recall/QPS curve rather than
defaulted; CTR smoothing prior chosen after new items showed 100% CTR on
one like. Log your real ablation in `docs/decisions.md` and use that.
