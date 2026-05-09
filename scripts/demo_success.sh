#!/usr/bin/env bash
set -eu

SERVER_URL="${SERVER_URL:-http://localhost:8000}"

python scripts/reset_device.py
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server "$SERVER_URL"
python -m client.ota_client.main upgrade --server "$SERVER_URL" --target-slot A
python -m client.ota_client.main status
