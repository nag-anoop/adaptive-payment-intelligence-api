#!/usr/bin/env bash
set -euo pipefail

alembic upgrade head
python scripts/seed_demo_data.py
uvicorn app.main:app --host 0.0.0.0 --port 8000
