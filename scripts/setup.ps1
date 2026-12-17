# One-time setup on Windows: Python venv, dependencies, tests, and a .env with random secrets.
# Run from the project folder:
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
# Safe to run again: it keeps an existing .venv and never overwrites your API key.

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Say($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }
function Fail($msg) { Write-Host "ERROR: $msg" -ForegroundColor Red; exit 1 }

# ---- 1. Find Python 3.10+ ----
$py = $null
foreach ($cand in @(@("py", "-3.12"), @("py", "-3.11"), @("py", "-3.10"), @("py", "-3"), @("python"))) {
    $exe = $cand[0]; $args0 = @($cand | Select-Object -Skip 1)
    if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
    try { $v = & $exe @args0 -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null } catch { continue }
    if ($LASTEXITCODE -ne 0 -or -not $v) { continue }
    $parts = "$v".Trim().Split(".")
    if ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 10) { $py = $cand; Say "Python $v ($($cand -join ' '))"; break }
}
if (-not $py) { Fail "Python 3.10 or newer not found. Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this again." }

# ---- 2. Virtual environment + dependencies ----
$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
$linuxPy = Join-Path $Root ".venv/bin/python"          # (lets the script be tested on Linux)
if (-not (Test-Path $venvPy) -and (Test-Path $linuxPy)) { $venvPy = $linuxPy }
if (-not (Test-Path $venvPy)) {
    Say "Creating virtual environment (.venv)"
    $exe = $py[0]; $args0 = @($py | Select-Object -Skip 1)
    & $exe @args0 -m venv .venv
    if ($LASTEXITCODE -ne 0) { Fail "could not create .venv" }
    if (-not (Test-Path $venvPy) -and (Test-Path $linuxPy)) { $venvPy = $linuxPy }
}
Say "Installing dependencies (1-2 minutes the first time)"
& $venvPy -m pip install --quiet --upgrade pip
& $venvPy -m pip install --quiet -r requirements.txt
if ($LASTEXITCODE -ne 0) { Fail "pip install failed (see the messages above)" }

# ---- 3. Tests (offline, no API key needed) ----
Say "Running tests"
$env:PYTHONDONTWRITEBYTECODE = "1"
& $venvPy -m pytest -q -p no:cacheprovider
if ($LASTEXITCODE -ne 0) { Fail "some tests failed. Send the output above to Claude." }

# ---- 4. .env with random secrets (your API key is never touched) ----
function New-Secret([int]$bytes) {
    $b = New-Object byte[] $bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
    return (($b | ForEach-Object { $_.ToString("x2") }) -join "")
}
$envFile = Join-Path $Root ".env"
if (-not (Test-Path $envFile)) { Copy-Item (Join-Path $Root ".env.example") $envFile; Say "Created .env from .env.example" }
$lines = [System.IO.File]::ReadAllLines($envFile)
$changed = $false
for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match '^\s*(EXPERT_TOKEN|TESTER_ACCESS_CODE)\s*=\s*(.*)$') {
        $key = $Matches[1]; $val = ($Matches[2] -split '#')[0].Trim()
        if ($val -eq "" -or @("change-me", "changeme", "secret", "password", "test", "1234") -contains $val.ToLower()) {
            if ($key -eq "EXPERT_TOKEN") { $new = New-Secret 16 } else { $new = New-Secret 4 }
            $lines[$i] = "$key=$new"; $changed = $true
        }
    }
}
if ($changed) {
    [System.IO.File]::WriteAllLines($envFile, $lines, (New-Object System.Text.UTF8Encoding($false)))
    Say "Generated a random EXPERT_TOKEN and TESTER_ACCESS_CODE in .env"
}

$hasKey = $false
foreach ($l in $lines) { if ($l -match '^\s*ANTHROPIC_API_KEY\s*=\s*(\S+)' -and -not $Matches[1].StartsWith("#")) { $hasKey = $true } }

Write-Host ""
Write-Host "Setup OK." -ForegroundColor Green
if (-not $hasKey) {
    Write-Host "Next: open .env in Notepad and put your key after ANTHROPIC_API_KEY= (no quotes, no spaces):" -ForegroundColor Yellow
    Write-Host "   notepad .env"
}
if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue) -and -not (Test-Path "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe")) {
    Write-Host "For test sessions you also need cloudflared:" -ForegroundColor Yellow
    Write-Host "   winget install --id Cloudflare.cloudflared"
}
