# Run the full evaluation with the real Claude API on THIS computer:
# every set (questions, questions_tr, conversations, holdout, attacks) x (baseline, Haiku, Sonnet).
#   powershell -ExecutionPolicy Bypass -File scripts\run_full_eval.ps1
# Spend cap: the run stops before going over $MaxUsd (default 1.00). Expected cost: about $0.40-0.60.
# Result: eval\results\SUMMARY_<date>.md plus one report per set.
# Only some models: -Drafters "baseline,sonnet"

param([double]$MaxUsd = 1.00, [string]$Drafters = "baseline,haiku,sonnet")
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Say($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }
function Fail($msg) { Write-Host "ERROR: $msg" -ForegroundColor Red; exit 1 }

$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) { $venvPy = Join-Path $Root ".venv/bin/python" }
if (-not (Test-Path $venvPy)) { Fail "no .venv found. Run scripts\setup.ps1 first." }

$envFile = Join-Path $Root ".env"
if (-not (Test-Path $envFile)) { Fail ".env not found. Run scripts\setup.ps1 first." }
# .env is parsed by Python (scripts\read_env.py): a PowerShell regex loop here lost the API key on a real machine.
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"
$envJson = & $venvPy (Join-Path $Root "scripts\read_env.py") $envFile
if ($LASTEXITCODE -ne 0 -or -not $envJson) { Fail "could not read .env (see the error above)" }
foreach ($p in ($envJson | Out-String | ConvertFrom-Json).PSObject.Properties) { Set-Item -Path "Env:$($p.Name)" -Value ([string]$p.Value) }
if (-not $env:ANTHROPIC_API_KEY) { Fail "ANTHROPIC_API_KEY is empty in .env. Paste your key there (never share it)." }
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONDONTWRITEBYTECODE = "1"

Say "1/3 Unit tests"
& $venvPy -m pytest -q -p no:cacheprovider
if ($LASTEXITCODE -ne 0) { Fail "tests failed, not spending API credit" }

Say "2/3 Checking the API key with one tiny Haiku call (costs a fraction of a cent)"
$check = @'
import anthropic, sys
try:
    r = anthropic.Anthropic().messages.create(model="claude-haiku-5-5", max_tokens=5,
                                              messages=[{"role": "user", "content": "Say OK"}])
    print("API OK, model answered:", "".join(b.text for b in r.content if b.type == "text").strip())
except anthropic.AuthenticationError:
    sys.exit("API key rejected (401). Create a new key in the Anthropic Console and paste it into .env.")
except anthropic.PermissionDeniedError as e:
    sys.exit(f"Key has no access to this model: {e}")
except anthropic.APIStatusError as e:
    sys.exit(f"API error {e.status_code}: {e.message}")
except anthropic.APIConnectionError:
    sys.exit("Could not reach api.anthropic.com (network / firewall / VPN?)")
'@
$check | & $venvPy -
if ($LASTEXITCODE -ne 0) { Fail "API check failed (see the message above)" }

Say "3/3 Full eval, spend cap `$$MaxUsd"
& $venvPy -m eval.run_all --max-usd $MaxUsd --drafters $Drafters
if ($LASTEXITCODE -ne 0) { Fail "eval run failed" }

$summary = Get-ChildItem (Join-Path $Root "eval\results") -Filter "SUMMARY_*.md" | Sort-Object LastWriteTime | Select-Object -Last 1
if ($summary) {
    Say "Done. Summary: $($summary.FullName)"
    try { Start-Process notepad.exe $summary.FullName } catch { }
}
