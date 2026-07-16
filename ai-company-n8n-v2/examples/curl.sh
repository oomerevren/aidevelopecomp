#!/usr/bin/env bash
set -e
URL="${N8N_URL:-http://127.0.0.1:5678}/webhook/founder"
echo "POST $URL"
curl -sS -X POST "$URL" -H "Content-Type: application/json" \
  -d @$(dirname $0)/example_request.json | jq .
