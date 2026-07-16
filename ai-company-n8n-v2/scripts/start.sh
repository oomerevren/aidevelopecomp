#!/usr/bin/env bash
# =======================================================
# 🚀 MEGACORP AI COMPANY — n8n launcher (local, full access)
# =======================================================
set -e
cd "$(dirname "$0")/.."
export N8N_PORT="${N8N_PORT:-5678}"
export N8N_HOST="${N8N_HOST:-127.0.0.1}"
export N8N_PROTOCOL=http
export WEBHOOK_URL="${WEBHOOK_URL:-http://$N8N_HOST:$N8N_PORT/}"
export N8N_ENCRYPTION_KEY="${N8N_ENCRYPTION_KEY:-megacorp-ai-company-secret}"
# Full local execution: Execute Command node'unun tum komutlari calistirmasina izin ver
export N8N_RUNNERS_ENABLED=true
export N8N_MCP_ENABLED=true
export N8N_BLOCK_ENV_ACCESS_IN_NODE=false
export NODE_FUNCTION_ALLOW_EXTERNAL=*
export NODE_TLS_REJECT_UNAUTHORIZED=0
export N8N_LOG_LEVEL=info
export N8N_DEFAULT_LOCALE=tr
# AI modelleri icin opsiyonel: yerelde Ollama kullanmak isterseniz OPENAI_API_BASE'i degistirin
# export OPENAI_API_KEY=sk-xxx
mkdir -p ~/.n8n logs projects/{code,docs,designs,infrastructure,db,tests}
echo "======================================================="
echo "🚀 MEGACORP AI — 1000+ AI employee company"
echo "   UI: http://$N8N_HOST:$N8N_PORT"
echo "   Workflows: 101"
echo "   Roles:     95 unique (1024+ simulated headcount)"
echo "======================================================="
exec npx n8n start
