# start_bridge.ps1  (v2 - AgentRouter + Claude Opus 5)

# ── Concat ────────────────────────────────────────────────────────────────────
$env:CONCAT_API_TOKEN = "[REDACTED_SECRET]"
$env:CONCAT_PORT      = "7420"

# ── Modelo (Claude via AgentRouter) ──────────────────────────────────────────
# Obtene tu key en: https://ps.air-outer.com/console/token
$env:API_KEY  = "[REDACTED_SECRET]"
$env:BASE_URL = "https://agentrouter.org"
$env:MODEL    = "claude-haiku-3-5"

# ── Arranque ──────────────────────────────────────────────────────────────────
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$script = Join-Path $PSScriptRoot "concat_openai_bridge.py"

Write-Host "[start_bridge] Iniciando bridge Concat -> Claude Opus 5..." -ForegroundColor Cyan
& $python $script
