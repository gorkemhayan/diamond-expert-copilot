# Run the copilot on THIS computer and open it to testers with a free Cloudflare quick tunnel.
# The SQLite log stays on this disk (copilot.db) and is backed up to backups\ at every start.
#   powershell -ExecutionPolicy Bypass -File scripts\start_test_session.ps1
# Stop with Ctrl+C. Keep this window open for the whole session.

param([int]$Port = 8000)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Say($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }
function Fail($msg) { Write-Host "ERROR: $msg" -ForegroundColor Red; exit 1 }

$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) { $venvPy = Join-Path $Root ".venv/bin/python" }   # (lets the script be tested on Linux)
if (-not (Test-Path $venvPy)) { Fail "no .venv found. Run scripts\setup.ps1 first." }

# ---- 1. Load .env into this process (the app inherits it) ----
$envFile = Join-Path $Root ".env"
if (-not (Test-Path $envFile)) { Fail ".env not found. Run scripts\setup.ps1 first." }
# .env is parsed by Python (scripts\read_env.py): a PowerShell regex loop here lost the API key on a real machine.
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"
$envJson = & $venvPy (Join-Path $Root "scripts\read_env.py") $envFile
if ($LASTEXITCODE -ne 0 -or -not $envJson) { Fail "could not read .env (see the error above)" }
foreach ($p in ($envJson | Out-String | ConvertFrom-Json).PSObject.Properties) { Set-Item -Path "Env:$($p.Name)" -Value ([string]$p.Value) }
$placeholders = @("change-me", "changeme", "secret", "password", "test", "1234")
foreach ($k in @("EXPERT_TOKEN", "TESTER_ACCESS_CODE")) {
    $v = [Environment]::GetEnvironmentVariable($k)
    if (-not $v -or $placeholders -contains $v.ToLower()) { Fail "$k is missing or still a placeholder in .env. Run scripts\setup.ps1 (it generates one)." }
}
if (-not $env:ANTHROPIC_API_KEY) {
    Write-Host "WARNING: ANTHROPIC_API_KEY is empty: drafts come from the offline baseline and Turkish replies can't be translated." -ForegroundColor Yellow
}

# ---- 2. cloudflared ----
$cf = Get-Command cloudflared -ErrorAction SilentlyContinue
if ($cf) { $cf = $cf.Source } elseif (Test-Path "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe") { $cf = "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe" }
if (-not $cf) { Fail "cloudflared not found. Install it with:  winget install --id Cloudflare.cloudflared  (then open a NEW PowerShell window)" }

# ---- 3. Backup the database ----
$db = if ($env:COPILOT_DB) { $env:COPILOT_DB } else { "copilot.db" }
if (Test-Path $db) {
    New-Item -ItemType Directory -Force -Path backups | Out-Null
    $bk = "backups\copilot-$(Get-Date -Format 'yyyyMMdd-HHmmss').db"
    Copy-Item $db $bk
    Say "Backed up $db -> $bk"
}

# ---- 4. Keep Windows awake while this runs (a sleeping laptop drops the tunnel) ----
try {
    Add-Type -Namespace Win32 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);' -ErrorAction Stop
    [void][Win32.Power]::SetThreadExecutionState([uint32]2147483651)   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
    Say "Sleep is blocked while this window runs"
} catch { Write-Host "(could not block sleep: turn off sleep in Windows settings for the session)" -ForegroundColor Yellow }

New-Item -ItemType Directory -Force -Path logs | Out-Null
$app = $null; $tun = $null
try {
    # ---- 5. Start the app (localhost only; the tunnel is the only way in) ----
    Say "Starting the app on http://127.0.0.1:$Port"
    $app = Start-Process -FilePath $venvPy -ArgumentList @("-m", "uvicorn", "copilot.app:app", "--host", "127.0.0.1", "--port", "$Port") `
        -RedirectStandardOutput "logs\app.out.log" -RedirectStandardError "logs\app.err.log" -PassThru -NoNewWindow
    $ok = $false
    for ($i = 0; $i -lt 40; $i++) {
        Start-Sleep -Milliseconds 500
        if ($app.HasExited) { break }
        try { $h = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/health" -TimeoutSec 2; $ok = $true; break } catch { }
    }
    if (-not $ok) { Get-Content "logs\app.err.log" -Tail 30; Fail "the app did not start (log above, full log in logs\app.err.log)" }
    Say "App is up. Drafter: $($h.drafter), policy facts: $($h.facts)"

    # ---- 6. Start the tunnel and read its public address ----
    Say "Opening the Cloudflare tunnel (takes ~5-15 seconds)"
    $tun = Start-Process -FilePath $cf -ArgumentList @("tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:$Port") `
        -RedirectStandardOutput "logs\tunnel.out.log" -RedirectStandardError "logs\tunnel.err.log" -PassThru -NoNewWindow
    $url = $null
    for ($i = 0; $i -lt 60 -and -not $url; $i++) {
        Start-Sleep -Milliseconds 500
        if ($tun.HasExited) { break }
        foreach ($f in @("logs\tunnel.err.log", "logs\tunnel.out.log")) {
            if (Test-Path $f) {
                foreach ($m in @(Select-String -Path $f -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' -AllMatches)) {
                    foreach ($mm in $m.Matches) { if (-not $url -and $mm.Value -notmatch '^https://api\.') { $url = $mm.Value } }
                }
            }
        }
    }
    if (-not $url) { Get-Content "logs\tunnel.err.log" -Tail 30; Fail "no tunnel address (log above)" }

    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host " TESTER LINK (share this one):" -ForegroundColor Green
    Write-Host "   $url/?code=$($env:TESTER_ACCESS_CODE)"
    Write-Host ""
    Write-Host " YOUR EXPERT SCREEN (do not share):" -ForegroundColor Green
    Write-Host "   $url/expert"
    Write-Host "   expert token: in .env (EXPERT_TOKEN)"
    Write-Host "============================================================" -ForegroundColor Green
    Write-Host "Test the tester link on your phone with mobile data first. Ctrl+C here ends the session."
    try { Set-Clipboard -Value "$url/?code=$($env:TESTER_ACCESS_CODE)"; Write-Host "(tester link copied to clipboard)" } catch { }

    while (-not $app.HasExited -and -not $tun.HasExited) { Start-Sleep -Seconds 2 }
    if ($app.HasExited) { Write-Host "The app stopped. Last lines of logs\app.err.log:" -ForegroundColor Red; Get-Content "logs\app.err.log" -Tail 20 }
    if ($tun.HasExited) { Write-Host "The tunnel stopped. Last lines of logs\tunnel.err.log:" -ForegroundColor Red; Get-Content "logs\tunnel.err.log" -Tail 20 }
}
finally {
    foreach ($p in @($tun, $app)) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } }
    try { [void][Win32.Power]::SetThreadExecutionState([uint32]2147483648) } catch { }
    Write-Host "Session stopped. Data is in $db." -ForegroundColor Cyan
}
