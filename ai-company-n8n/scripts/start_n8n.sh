#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."

export N8N_PORT="${N8N_PORT:-5678}"
export N8N_HOST="${N8N_HOST:-127.0.0.1}"
export N8N_PROTOCOL="${N8N_PROTOCOL:-http}"
export N8N_ENCRYPTION_KEY="${N8N_ENCRYPTION_KEY:-ai-company-100-secret-key-change-me}"
export WEBHOOK_URL="${WEBHOOK_URL:-http://127.0.0.1:5678/}"
export N8N_RUNNERS_ENABLED=true
export N8N_MCP_ENABLED=true
export N8N_LOG_LEVEL=info

echo "=========================================="
echo "🚀 AI Company (100 kişi) n8n başlıyor"
echo "   URL: http://$N8N_HOST:$N8N_PORT"
echo "=========================================="

mkdir -p ~/.n8n
npx n8n start
