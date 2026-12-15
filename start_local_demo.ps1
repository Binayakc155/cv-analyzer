$ErrorActionPreference = 'Stop'
$project = (Resolve-Path $PSScriptRoot).Path
$frontend = Join-Path $project 'frontend'
$logs = Join-Path $project '.tmp\demo'
New-Item -ItemType Directory -Force $logs | Out-Null

function Assert-Free([int]$port) {
  if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {
    throw "Demo port $port is already in use. Existing processes were not stopped."
  }
}

Assert-Free 13001

$backendReady = $false
try { $backendReady = (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8001/health -TimeoutSec 3).StatusCode -eq 200 } catch { }

$backendCommand = "Set-Location -LiteralPath '$project'; `$env:AUTH_PROVIDER_MODE='local'; `$env:DATABASE_TARGET='local'; `$env:EMAIL_AUTH_ENABLED='false'; `$env:AUTH_EMAIL_DELIVERY='mock'; & '$project\.venv\Scripts\python.exe' -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --log-level warning"
if (-not $backendReady) { Start-Process powershell.exe -WorkingDirectory $project -ArgumentList @('-NoProfile','-NoExit','-Command',$backendCommand) -RedirectStandardOutput (Join-Path $logs 'backend.out.log') -RedirectStandardError (Join-Path $logs 'backend.err.log') | Out-Null }

$frontendCommand = "Set-Location -LiteralPath '$frontend'; `$env:BACKEND_API_BASE_URL='http://127.0.0.1:8001'; `$env:AUTH_PROVIDER_MODE='local'; `$env:GOOGLE_OAUTH_ENABLED='false'; `$env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED='false'; `$env:NEXT_PUBLIC_EMAIL_AUTH_ENABLED='false'; `$env:SUPABASE_URL=''; `$env:SUPABASE_PUBLISHABLE_KEY=''; & npm.cmd run dev -- --hostname 127.0.0.1 --port 13001"
Start-Process powershell.exe -WorkingDirectory $frontend -ArgumentList @('-NoProfile','-NoExit','-Command',$frontendCommand) -RedirectStandardOutput (Join-Path $logs 'frontend.out.log') -RedirectStandardError (Join-Path $logs 'frontend.err.log') | Out-Null

Start-Sleep -Seconds 30
try { $null = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8001/health -TimeoutSec 5 } catch { throw 'Local demo backend did not become healthy. See .tmp\demo\backend.err.log.' }
try { $null = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:13001/health -TimeoutSec 10 } catch { throw 'Local demo frontend did not become healthy. See .tmp\demo\frontend.err.log.' }
Write-Output 'Local demo is ready: http://127.0.0.1:13001'
Write-Output 'Credentials: .env.demo.local'
