# StreamRank

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-CPU-EE4C2C?logo=pytorch&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-serving-009688?logo=fastapi&logoColor=white)
![Tests](https://img.shields.io/badge/tests-14%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)

**Real-time two-stage recommendation platform** — PyTorch two-tower retrieval over a from-scratch HNSW index, DIN-style attention ranking, a streaming feature store with point-in-time-correct offline features, and online experimentation (A/B + IPS + bandit exploration), served behind FastAPI with per-stage latency observability.

Built to recreate, at buildable scale, the architecture behind Instagram Explore/Reels, YouTube recommendations, and Netflix personalization: personalize from a large catalog in milliseconds, reflect user actions from seconds ago, and measure every claim.

![StreamRank demo preview](docs/assets/demo-preview.svg)

![Recall@100 benchmark](docs/assets/recall-chart.svg)

![ANN scaling crossover](docs/assets/ann-scaling.svg)

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

PYTHONPATH=src python -m streamrank.train          # train + benchmark end to end
PYTHONPATH=src uvicorn streamrank.api:app --port 8000
# Demo UI: http://localhost:8000  (like/watch/skip items, watch the feed react)

PYTHONPATH=src python -m streamrank.loadtest --engine --requests 300
bash scripts/verify.sh
```

Docker: `docker compose up --build` (trains serving artifacts at image build, serves on :8000, provisions Redis as the production swap-in for shared online features).

Use real data instead of the synthetic catalog:

```bash
PYTHONPATH=src python -m streamrank.train --movielens /path/to/ml-25m
```

## Live demo and deployment

<!-- LIVE_DEMO_URL: replace this line with the deployed URL once live. -->
**Live demo:** _deployment in progress — link lands here once the public URL is verified._

StreamRank is packaged as a Docker web service. The image trains full-size
serving artifacts at build time (`python -m streamrank.train --deployment`),
warms the model at startup, and exposes `/health` for platform health checks.
Measured serving footprint: **~366 MB RSS** after model load, so the demo
fits a 512 MB instance with headroom; thread counts are pinned to 1 in the
image for small-instance stability.

- **Render:** this repo includes `render.yaml`. In Render, create a Blueprint
  from the GitHub repo; Render builds the Dockerfile and deploys the web
  service with `/health` checks. Note: Render's free tier (512 MB, 0.1 CPU)
  spins down after 15 idle minutes, so the first click after a quiet spell
  waits ~1 minute for wake + model warmup — the screenshots and charts above
  show the demo instantly either way. A paid Starter instance removes the
  spin-down.
- **Hugging Face Spaces:** `Dockerfile.hf` + `docs/deploy-huggingface.md`
  adapt the same image to a Docker Space (port 7860, 2 vCPU / 16 GB on
  CPU Basic, sleeps after ~48 h idle). Check whether your account's plan
  allows Docker Spaces before choosing this route.
- **Fly.io:** `fly.toml` is included as an alternative. Set a unique Fly app
  name, then run `fly deploy`.
- **Local Docker:** `docker build -t streamrank . && docker run -p 8000:8000 streamrank`.

Deployment note: the online feature store is in-memory in v1, so run a single
replica for the public demo. The Redis service in `docker-compose.yml` marks
the production swap-in point for shared online features across replicas.

## API

| Endpoint | Purpose |
|---|---|
| `GET /` | Live demo UI |
| `GET /health` | Liveness + catalog size |
| `GET /ready` | Whether the recommendation engine is loaded |
| `GET /recommend/{user_id}?n=10` | Personalized feed with source, explanation, propensity, and latency breakdown |
| `POST /event` | Ingest `watch` / `like` / `skip` / `impression` events into the streaming feature store |
| `GET /metrics` | Per-stage latency, request/event counts, trending items |
| `GET /benchmarks` | Offline benchmark metrics JSON from training |

## Architecture

```mermaid
flowchart LR
    subgraph OFFLINE["Offline — no future leakage"]
        INT[Interactions] --> PIT[Point-in-time<br/>feature builder]
        PIT --> TT[Two-tower trainer<br/>logQ correction]
        PIT --> RT[Ranker trainer<br/>DIN attention]
        TT --> EMB[Item embeddings<br/>+ HNSW index]
    end
    subgraph ONLINE["Online — p99 budget 80 ms"]
        U[User] --> API[FastAPI]
        API --> CG[Candidate generation]
        CG --> ANN[HNSW ANN<br/>two-tower]
        CG --> TR[Trending<br/>stream]
        CG --> FR[Fresh items<br/>Thompson bandit]
        CG --> POP[Popularity<br/>fallback]
        ANN --> RK[DIN ranking<br/>multi-task]
        TR --> RK
        FR --> RK
        POP --> RK
        RK --> MMR[MMR rerank<br/>diversity]
        MMR --> FEED[Feed + explanations<br/>+ latency breakdown]
    end
    subgraph STREAM["Streaming + measurement"]
        EV[watch / like / skip] --> OFS[Online feature store<br/>decayed counters]
        OFS --> RK
        FEED --> LOG[Propensity-logged<br/>impressions]
        LOG --> IPS[IPS offline<br/>evaluation]
        API --> AB[Consistent-hashing A/B<br/>control vs treatment]
    end
    EMB --> ANN
```

```
OFFLINE   interactions ─► point-in-time feature builder ─► two-tower trainer ─┐
                          (no future leakage)                ranker trainer ─┤
                                                              item embeddings ▼
ONLINE    user ─► API ─► candidate generation ─► ranking ─► MMR rerank ─► feed
                          ├─ HNSW ANN (two-tower)   (DIN attention,   (diversity,
                          ├─ trending (stream)       multi-task)       filters)
                          ├─ fresh (bandit)
                          └─ popularity fallback
STREAM    events ─► online feature store (decayed counters, session genres,
                    trending velocity) ─► feeds ranking cross-features
MEASURE   propensity-logged impressions ─► IPS offline estimates
          consistent-hashing A/B ─► control (retrieval order) vs treatment (full ranker)
```

Key invariants: retrieval optimizes recall, ranking optimizes precision; online/offline features share definitions; every impression logs its propensity; item embeddings/index are versioned artifacts; every recommendation carries its source, explanation, and latency breakdown.

## What's implemented

| Component | File | Highlights |
|---|---|---|
| Data + evaluation | `data.py`, `metrics.py`, `baselines.py` | Time-based splits (no leakage), Recall@K / NDCG@K / coverage, popularity + item-item baselines, MovieLens loader |
| ANN index | `hnsw.py`, `ann.py` | HNSW from scratch (layered graph, beam search), benchmarked vs exact search and FAISS across ef values |
| Retrieval model | `two_tower.py` | User/item towers, in-batch negatives with logQ correction, user-ID dropout for cold users, history-before-target training rows |
| Ranking model | `ranking.py` | DIN attention over history, cross-features, multi-task heads (engage + watch time), popularity-mixed negatives |
| Feature store | `features.py` | Streaming online features with exponential decay + smoothed CTR; offline builder replays events point-in-time |
| Serving | `serving.py` | Multi-source candidates, per-stage latency budgets, MMR reranking, explanations, propensity logging |
| Experimentation | `experiments.py` | Consistent-hashing A/B, clipped IPS estimates, Thompson-sampling fresh-item bandit |
| API + demo | `api.py`, `static/index.html` | FastAPI endpoints, live demo UI with latency bars and feed reactions |
| Pipeline | `train.py`, `loadtest.py` | One-command training + generated benchmark report; HTTP/engine load tests |

## Benchmarks

Generated by the training pipeline into `artifacts/benchmarks.md` (never hand-typed): baseline vs two-tower vs full-pipeline Recall@K/NDCG@K/coverage on a time-based split, ANN recall/QPS/memory curves, per-stage serving p50/p99, streaming freshness, and IPS estimates. Headline numbers are summarized in `docs/resume-bullets.md`.

Full synthetic-catalog run (2,000 users, 5,000 items, 90,000 interactions):

| System | Recall@10 | Recall@100 | NDCG@10 | Coverage |
|---|---:|---:|---:|---:|
| Popularity baseline | 0.0070 | 0.0547 | 0.0060 | 0.024 |
| Item-item cosine baseline | 0.0132 | 0.1136 | 0.0123 | 0.999 |
| Two-tower retrieval | 0.0193 | **0.1544** | **0.0169** | 0.465 |
| Full pipeline — treatment | 0.0175 | 0.1502 | 0.0155 | **0.574** |

Serving on the warmed demo path measured **p50 13.3 ms / p99 67.6 ms** total
latency; streaming freshness measured **p50 12.5 ms**. ANN scaling showed
exact search falling to **55 QPS at 200,000 items**, while HNSW sustained
**6,114 QPS at 0.955 Recall@100**.

## Design decisions worth reading

`docs/decisions.md` logs each major choice with options, evidence, and scale trade-offs: two-stage funnel, logQ correction, HNSW vs IVF-PQ, DIN vs mean-pooled history, point-in-time features, MMR diversity, IPS clipping, bandit exploration. `docs/walkthrough.md` is a guided tour with checkpoint questions; `docs/interview-prep.md` rehearses the defense.

## Tech stack

Python · PyTorch · FAISS (benchmark comparator) · FastAPI · NumPy/Pandas · Docker · pytest

## Roadmap beyond v1

Sharded ANN + IVF-PQ for memory at scale · Redis-backed shared online features across replicas · model/index versioning with shadow deployment · sequence models (SASRec-style) for session intent · two-tower distillation for a lighter first-stage ranker
