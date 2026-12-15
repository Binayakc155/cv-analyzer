$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $PSScriptRoot).Path
$frontend = Join-Path $root 'frontend'
$oauth = Join-Path $root '.env.cloud.oauth'
$runtime = Join-Path $root '.env.cloud.runtime'
if (-not (Test-Path -LiteralPath $runtime)) { throw 'Missing .env.cloud.runtime. Configure the scoped cloud runtime first.' }

foreach ($file in @($runtime, $oauth)) {
  if (-not (Test-Path -LiteralPath $file)) { continue }
  foreach ($line in Get-Content -LiteralPath $file) {
    if ($line -match '^\s*#' -or $line -notmatch '^\s*([^=]+)=(.*)$') { continue }
    $name = $Matches[1].Trim(); $value = $Matches[2].Trim().Trim('"')
    if ($name) { [Environment]::SetEnvironmentVariable($name, $value, 'Process') }
  }
}
$env:AUTH_PROVIDER_MODE = 'supabase'
$env:GOOGLE_OAUTH_ENABLED = 'false'
$env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED = 'false'
$env:BACKEND_API_BASE_URL = 'http://127.0.0.1:8002'
$env:NEXT_PUBLIC_SITE_URL = 'http://127.0.0.1:13002'
$env:SUPABASE_AUTH_SITE_URL = 'http://127.0.0.1:13002'
Start-Process powershell.exe -WorkingDirectory $root -ArgumentList @('-NoProfile','-NoExit','-Command',"`$env:AUTH_PROVIDER_MODE='supabase'; & '$root\.venv\Scripts\python.exe' -m uvicorn app.main:app --host 127.0.0.1 --port 8002") | Out-Null
Start-Process powershell.exe -WorkingDirectory $frontend -ArgumentList @('-NoProfile','-NoExit','-Command',"`$env:BACKEND_API_BASE_URL='http://127.0.0.1:8002'; `$env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED='false'; & npm.cmd run dev -- --hostname 127.0.0.1 --port 13002") | Out-Null
Start-Sleep -Seconds 8
Write-Host 'Cloud email/password demo: http://127.0.0.1:13002'
