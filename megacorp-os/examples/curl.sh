#!/usr/bin/env bash
set -e
URL="${API_URL:-http://127.0.0.1:5679}"
curl -sS -X POST "$URL/api/founder" \
  -H "Content-Type: application/json" \
  -d @$(dirname $0)/founder.json | jq .
