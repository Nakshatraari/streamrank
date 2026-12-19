FROM python:3.12-slim

# Thread counts pinned to 1: the demo targets small instances (512 MB /
# fractional CPU), where PyTorch thread pools add memory and contention
# without helping single-request latency. Measured RSS after model load
# is ~366 MB with these settings.
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    STREAMRANK_WARMUP=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    PORT=8000

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu

COPY pyproject.toml README.md ./
COPY src ./src
COPY static ./static
COPY docs ./docs
COPY artifacts/metrics.json artifacts/benchmarks.md ./artifacts/
RUN pip install --no-cache-dir -e .

# Train serving artifacts at image build so the deployed demo starts ready.
# TRAIN_MODE=quick is used by CI for a faster image-build smoke test;
# production deployments use the default full-size deployment training.
ARG TRAIN_MODE=deployment
RUN if [ "$TRAIN_MODE" = "quick" ]; then \
      python -m streamrank.train --quick; \
    else \
      python -m streamrank.train --deployment; \
    fi

RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f\"http://127.0.0.1:{os.getenv('PORT','8000')}/health\", timeout=4).read()" || exit 1

CMD ["sh", "-c", "uvicorn streamrank.api:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
