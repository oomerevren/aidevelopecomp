#!/usr/bin/env bash
# Kurucu webhook'una örnek istek gönderir.
set -e
N8N_URL="${N8N_URL:-http://127.0.0.1:5678}"
curl -sS -X POST "$N8N_URL/webhook/founder-message" \
  -H "Content-Type: application/json" \
  -d @$(dirname $0)/example_request.json | jq .
