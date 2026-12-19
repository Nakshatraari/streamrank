# Deploying StreamRank to Hugging Face Spaces

Alternative to Render for the public demo link. CPU Basic Spaces provide
2 vCPU / 16 GB RAM and sleep after ~48 hours without visits — a gentler
cold-start profile for a PyTorch demo than a 512 MB / 0.1 CPU free web
service that sleeps after 15 minutes. StreamRank's measured serving
footprint is ~366 MB RSS, so either host fits; the difference is how the
first click after a quiet spell feels.

**Plan check first:** creating a Docker Space may require a paid plan
(PRO for personal accounts) depending on current Hugging Face policy.
Confirm at space-creation time; if Docker Spaces are paywalled for your
account, use the Render path in the README instead.

## Steps

1. Create a new Space: SDK **Docker** (blank template), hardware
   **CPU Basic**, visibility **Public**, name `streamrank`.
2. In the Space repo, the README must start with this frontmatter
   (the Space builder reads it; keep the project README content below it):

   ```yaml
   ---
   title: StreamRank
   emoji: 🎬
   colorFrom: purple
   colorTo: green
   sdk: docker
   app_port: 7860
   pinned: false
   ---
   ```

3. Push this repo's files to the Space repo, with `Dockerfile.hf`
   renamed to `Dockerfile` in the Space (Spaces build `./Dockerfile`).
   Keep `render.yaml` / `fly.toml` out of the Space push if you prefer a
   clean Space repo; they are harmless if included.
4. Wait for the Space build: it installs CPU PyTorch and trains the
   full-size deployment model at image build (~4 minutes of training),
   then serves on port 7860 with model warmup at startup.
5. Verify the live URL:
   - `GET /health` → `{"status": "ok", "items": 5000, ...}`
   - `GET /recommend/7?n=5` → recommendations with latency breakdown
   - Open `/` and like/skip an item; the feed should react.
6. Put the Space URL in the main README's **Live demo** line and on the
   resume next to the GitHub link.

## Notes

- Single replica only: the online feature store is in-memory in v1.
- The Space filesystem is ephemeral; that is fine — artifacts are baked
  into the image at build time, and runtime state (events, metrics) is
  demo-scoped by design.
- To redeploy after a code change, push to the Space repo; it rebuilds
  automatically.
