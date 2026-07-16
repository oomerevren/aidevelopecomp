#!/usr/bin/env bash
# MEGACORP-AI OS v3 baslatir: DB init → Python API (5679) → Express Gateway (5680) → n8n (5678)
set -e
cd "$(dirname "$0")/.."
export MEGACORP_DB="${MEGACORP_DB:-$PWD/memory/megacorp.db}"
export MEGACORP_VECTOR_PATH="${MEGACORP_VECTOR_PATH:-$PWD/memory/vectors/chroma}"
export PROJECTS_DIR="${PROJECTS_DIR:-$PWD/projects}"
export PYTHONPATH="$PWD/os:${PYTHONPATH:-}"
mkdir -p projects logs memory memory/vectors/chroma

echo "==========================================="
echo "🏢 MEGACORP-AI OS v3 — Multi-Agent Isletim Sistemi"
echo "==========================================="
echo "Python API:      http://127.0.0.1:5679"
echo "Express Gateway: http://127.0.0.1:5680  (global error handler + rate limit + proxy)"
echo "n8n UI:          http://127.0.0.1:5678"
echo "DB backend:      ${MEGACORP_DB_BACKEND:-sqlite} (WAL enabled)"
echo "Vector DB:       ${MEGACORP_VECTOR_PATH} (persistent ChromaDB)"
echo "Projects:        $PROJECTS_DIR"
echo "==========================================="

python3 os/db_init.py

# Python engine API (port 5679)
python3 os/api.py > logs/api.log 2>&1 &
API_PID=$!
echo "[api] started PID=$API_PID (port 5679)"
sleep 2

# Express 5 Gateway (port 5680)
if [ -d server ] && [ -f server/package.json ]; then
  if [ ! -d server/node_modules ]; then
    echo "[gateway] Installing Express dependencies..."
    (cd server && npm install --no-audit --no-fund --silent) > logs/npm-gw.log 2>&1 || echo "[gateway] npm install failed, gateway skipped"
  fi
  if [ -d server/node_modules/express ]; then
    (cd server && node index.js) > logs/gateway.log 2>&1 &
    GW_PID=$!
    echo "[gateway] started PID=$GW_PID (port 5680, Express 5.2.1)"
  else
    echo "[gateway] Express not installed — skipping (logs/npm-gw.log bakiniz)"
  fi
fi

# n8n (opsiyonel)
if [ "$SKIP_N8N" != "1" ] && command -v npx >/dev/null 2>&1; then
  export N8N_PORT=5678 N8N_HOST=127.0.0.1 WEBHOOK_URL=http://127.0.0.1:5678/
  export N8N_ENCRYPTION_KEY=megacorp-ai-os-secret
  export N8N_MCP_ENABLED=true N8N_RUNNERS_ENABLED=true
  npx n8n start > logs/n8n.log 2>&1 &
  N8N_PID=$!
  echo "[n8n] started PID=$N8N_PID (port 5678)"
fi

echo ""
echo "Komutlar:"
echo "  POST founder (gw) : curl -X POST http://127.0.0.1:5680/api/founder -H 'Content-Type: application/json' -d @examples/founder.json"
echo "  POST founder (py) : curl -X POST http://127.0.0.1:5679/api/founder -H 'Content-Type: application/json' -d @examples/founder.json"
echo "  Memory search     : curl 'http://127.0.0.1:5679/api/memory/search?q=react'"
echo "  Vector health     : curl http://127.0.0.1:5679/api/health/vectors"
echo "  Projeler          : curl http://127.0.0.1:5679/api/projects"
echo "  Model kullanimi   : curl http://127.0.0.1:5679/api/models/usage"
echo "  Gateway health    : curl http://127.0.0.1:5680/api/health/gateway"
echo "  Loglar            : tail -f logs/api.log logs/gateway.log logs/n8n.log"
echo ""
echo "Calismak icin beklemede (Ctrl+C ile durdurun)..."
wait
