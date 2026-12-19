# Learning Roadmap

Read in phase order. Each item maps to something you will build and defend.

## Phase 0 — Foundations
- Covington et al., *Deep Neural Networks for YouTube Recommendations* (2016) — the two-stage funnel
- Meta Engineering, *Scaling the Instagram Explore recommendations system* — multi-stage ranking, Two Towers, ANN serving

## Phase 1 — ANN retrieval
- Malkov & Yashunin, *Efficient and robust approximate nearest neighbor search using HNSW graphs* (2016)
- Faiss documentation: IndexHNSWFlat, IVF-PQ — then benchmark against your own HNSW

## Phase 2 — Two-tower retrieval
- Huang et al., *Embedding-based Retrieval in Facebook Search* (2020) — production two-tower details
- Yi et al., *Sampling-Bias-Corrected Neural Modeling for Large Corpus Item Recommendations* (2019) — in-batch negative bias and correction

## Phase 3 — Ranking
- Zhou et al., *Deep Interest Network for Click-Through Rate Prediction* (2018) — attention over behavior history
- Cheng et al., *Wide & Deep Learning for Recommender Systems* (2016) — memorization vs. generalization

## Phase 4 — Streaming & feature stores
- Netflix Tech Blog, *In-House LLM Serving at Netflix* — serving-plane separation, candidate generation + feature fetching (architecture lessons transfer)
- Feature store concepts: online/offline consistency, point-in-time joins, training-serving skew

## Phase 5 — Experimentation & scale
- Propensity logging and Inverse Propensity Scoring for unbiased offline evaluation
- Bandit exploration for cold start; consistent-hashing A/B assignment
- Load testing methodology: p50/p99, saturation point, bottleneck analysis
