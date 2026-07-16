$ErrorActionPreference = "Stop"

# =======================================================
# 🚀 MEGACORP AI COMPANY — n8n launcher (Windows PowerShell)
# =======================================================

$env:N8N_PORT = if ($env:N8N_PORT) { $env:N8N_PORT } else { "5678" }
$env:N8N_HOST = if ($env:N8N_HOST) { $env:N8N_HOST } else { "127.0.0.1" }
$env:N8N_PROTOCOL = "http"
$env:WEBHOOK_URL = if ($env:WEBHOOK_URL) { $env:WEBHOOK_URL } else { "http://$($env:N8N_HOST):$($env:N8N_PORT)/" }
$env:N8N_ENCRYPTION_KEY = if ($env:N8N_ENCRYPTION_KEY) { $env:N8N_ENCRYPTION_KEY } else { "megacorp-ai-company-secret" }

# Full local execution: Execute Command node'unun tüm komutları çalıştırmasına izin ver
$env:N8N_RUNNERS_ENABLED = "true"
$env:N8N_MCP_ENABLED = "true"
$env:N8N_BLOCK_ENV_ACCESS_IN_NODE = "false"
$env:NODE_FUNCTION_ALLOW_EXTERNAL = "*"
$env:NODE_TLS_REJECT_UNAUTHORIZED = "0"
$env:N8N_LOG_LEVEL = "info"
$env:N8N_DEFAULT_LOCALE = "tr"

# Proje ve log klasörlerini oluştur
$projectsDir = "$PSScriptRoot\..\projects"
$logsDir = "$PSScriptRoot\..\logs"
$credentialsDir = "$PSScriptRoot\..\credentials"

if (-not (Test-Path -Path $projectsDir)) {
    New-Item -ItemType Directory -Path $projectsDir | Out-Null
}

if (-not (Test-Path -Path $logsDir)) {
    New-Item -ItemType Directory -Path $logsDir | Out-Null
}

if (-not (Test-Path -Path $credentialsDir)) {
    New-Item -ItemType Directory -Path $credentialsDir | Out-Null
}

Write-Host "======================================================="
Write-Host "🚀 MEGACORP AI — 1000+ AI employee company"
Write-Host "   UI: http://$($env:N8N_HOST):$($env:N8N_PORT)"
Write-Host "   Workflows: 101"
Write-Host "   Roles:     95 unique (1024+ simulated headcount)"
Write-Host "======================================================="

# n8n'i başlat
npx n8n start