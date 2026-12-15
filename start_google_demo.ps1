$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$oauth = Join-Path $root ".env.cloud.oauth"
$runtime = Join-Path $root ".env.cloud.runtime"
if (-not (Test-Path -LiteralPath $oauth)) { throw "Create .env.cloud.oauth from .env.cloud.oauth.example and fill only the local publishable key." }

foreach ($file in @($runtime, $oauth)) {
    if (-not (Test-Path -LiteralPath $file)) { continue }
    foreach ($line in Get-Content -LiteralPath $file) {
        if ($line -match '^\s*#' -or $line -notmatch '^\s*([^=]+)=(.*)$') { continue }
        $name = $Matches[1].Trim(); $value = $Matches[2].Trim().Trim('"')
        if ($name) { [Environment]::SetEnvironmentVariable($name, $value, "Process") }
    }
}
$env:AUTH_PROVIDER_MODE = "supabase"
$env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED = "true"
$env:GOOGLE_OAUTH_ENABLED = "true"
$env:BACKEND_API_BASE_URL = "http://127.0.0.1:8002"
$env:SUPABASE_OAUTH_CALLBACK_URL = "http://127.0.0.1:13002/auth/callback"
$env:NEXT_PUBLIC_SITE_URL = "http://127.0.0.1:13002"

Start-Process powershell.exe -ArgumentList @('-NoProfile','-NoExit','-Command',"Set-Location -LiteralPath '$root'; & .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002") -WindowStyle Normal
Start-Process powershell.exe -ArgumentList @('-NoProfile','-NoExit','-Command',"Set-Location -LiteralPath '$root\frontend'; & npm.cmd run dev -- --hostname 127.0.0.1 --port 13002") -WindowStyle Normal
Write-Host "Google demo starting at http://127.0.0.1:13002; offline demo remains on port 13001."
