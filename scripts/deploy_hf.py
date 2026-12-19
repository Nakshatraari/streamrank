#!/usr/bin/env python3
"""Deploy StreamRank to a Hugging Face Docker Space.

Usage:
    HF_TOKEN=hf_... python scripts/deploy_hf.py [--space USER/streamrank]
    python scripts/deploy_hf.py --stage-only   # build + inspect staging dir only

The token needs write access. If Docker Spaces are paywalled for the
account, space creation fails with a payment/permission error; the
script reports that clearly so the Render fallback can be used instead.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGE = ROOT / ".hf-space-stage"

FRONTMATTER = """---
title: StreamRank
emoji: 🎬
colorFrom: purple
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---

"""

# Files the Space image build needs (Dockerfile.hf COPYs these paths).
INCLUDE = [
    "requirements.txt",
    "pyproject.toml",
    "LICENSE",
    "src",
    "static",
    "docs",
    "artifacts/metrics.json",
    "artifacts/benchmarks.md",
]


def build_stage() -> Path:
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    for rel in INCLUDE:
        src = ROOT / rel
        dst = STAGE / rel
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    # Spaces build ./Dockerfile; ours is the HF variant (port 7860, UID 1000).
    shutil.copy2(ROOT / "Dockerfile.hf", STAGE / "Dockerfile")
    # Space README: frontmatter for the builder + the project README body.
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    (STAGE / "README.md").write_text(FRONTMATTER + readme, encoding="utf-8")
    return STAGE


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--space", default=None, help="Space id, e.g. USER/streamrank (default: <token user>/streamrank)")
    ap.add_argument("--stage-only", action="store_true", help="Build the staging dir and exit")
    ap.add_argument("--wait-minutes", type=int, default=25, help="How long to poll the Space build")
    args = ap.parse_args()

    stage = build_stage()
    files = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
    print(f"Staged {len(files)} files in {stage}")
    if args.stage_only:
        for f in files:
            print(" ", f)
        return 0

    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_TOKEN")
    if not token:
        print("ERROR: set HF_TOKEN (write-access token) in the environment.", file=sys.stderr)
        return 2

    from huggingface_hub import HfApi
    from huggingface_hub.utils import HfHubHTTPError

    api = HfApi(token=token)
    me = api.whoami()
    username = me["name"]
    space_id = args.space or f"{username}/streamrank"
    print(f"Authenticated as {username}; target Space: {space_id}")

    try:
        api.create_repo(
            repo_id=space_id,
            repo_type="space",
            space_sdk="docker",
            private=False,
            exist_ok=True,
        )
    except HfHubHTTPError as e:
        msg = str(e)
        print(f"ERROR: Space creation failed: {msg}", file=sys.stderr)
        if any(s in msg.lower() for s in ("402", "payment", "pro", "subscription", "paid")):
            print("Docker Spaces appear paywalled for this account -> use the Render fallback.", file=sys.stderr)
        return 3

    api.upload_folder(
        folder_path=str(stage),
        repo_id=space_id,
        repo_type="space",
        commit_message="Deploy StreamRank (Docker Space)",
    )
    print("Upload complete; Space is building (installs CPU PyTorch, trains deployment model).")

    deadline = time.time() + args.wait_minutes * 60
    url = f"https://{space_id.replace('/', '-').lower()}.hf.space"
    while time.time() < deadline:
        info = api.get_space_runtime(repo_id=space_id)
        stage_name = getattr(info, "stage", str(info))
        print(f"  runtime stage: {stage_name}")
        if stage_name == "RUNNING":
            print(f"LIVE: {url}")
            print(f"Space page: https://huggingface.co/spaces/{space_id}")
            return 0
        if stage_name in {"BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR", "NO_APP_FILE"}:
            print(f"ERROR: Space entered {stage_name}; check build logs at https://huggingface.co/spaces/{space_id}?logs=build", file=sys.stderr)
            return 4
        time.sleep(30)
    print(f"Still building after {args.wait_minutes} min; check https://huggingface.co/spaces/{space_id}")
    return 5


if __name__ == "__main__":
    raise SystemExit(main())
