#!/usr/bin/env sh
set -eu

pip install -r requirements.txt
npm install
npm run build

# KA requests routinely exceed Gunicorn's default 30s timeout, which surfaces as 502s.
exec gunicorn backend.main:app -w 2 -k uvicorn.workers.UvicornWorker --bind "0.0.0.0:${DATABRICKS_APP_PORT}" --timeout 180
