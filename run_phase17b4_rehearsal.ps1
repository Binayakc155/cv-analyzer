$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $PSScriptRoot).Path
& (Join-Path $root 'setup_phase17b4_rehearsal.ps1')
$env:BACKEND_API_BASE_URL = 'http://127.0.0.1:8004'
$env:NEXT_PUBLIC_API_BASE_URL = 'http://127.0.0.1:8004'
$env:FRONTEND_ORIGIN = 'http://127.0.0.1:13004'
$env:CORS_ORIGINS = 'http://127.0.0.1:13004'
$env:SUPABASE_AUTH_SITE_URL = 'http://127.0.0.1:13004'
$env:GOOGLE_OAUTH_ENABLED = 'false'
$env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED = 'false'
$env:PYTHONPATH = $root
$env:APP_ENV = 'rehearsal'
$logRoot = Join-Path $root '.tmp\phase17b4-live'
New-Item -ItemType Directory -Force -Path $logRoot | Out-Null
$backendOut = Join-Path $logRoot 'backend.stdout.log'
$backendErr = Join-Path $logRoot 'backend.stderr.log'
$frontendOut = Join-Path $logRoot 'frontend.stdout.log'
$frontendErr = Join-Path $logRoot 'frontend.stderr.log'
Remove-Item -LiteralPath $backendOut,$backendErr,$frontendOut,$frontendErr -Force -ErrorAction SilentlyContinue
foreach ($port in @(8004,13004)) {
  $listener = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
  if ($listener) { throw "Dedicated rehearsal port $port is already in use; stop only the previous rehearsal process, then retry." }
}

Write-Output 'Starting isolated Phase 17B-4 application processes.'
$py = Join-Path $root '.venv\Scripts\python.exe'
$backend = Start-Process powershell.exe -WorkingDirectory $root -PassThru -WindowStyle Hidden -RedirectStandardOutput $backendOut -RedirectStandardError $backendErr -ArgumentList @('-NoProfile','-Command',"& '$py' -m uvicorn app.main:app --host 127.0.0.1 --port 8004")
$frontend = Start-Process powershell.exe -WorkingDirectory (Join-Path $root 'frontend') -PassThru -WindowStyle Hidden -RedirectStandardOutput $frontendOut -RedirectStandardError $frontendErr -ArgumentList @('-NoProfile','-Command',"& npm.cmd run dev -- --hostname 127.0.0.1 --port 13004")

function Wait-Ready([string]$Uri, [int]$TimeoutSeconds) {
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    try { $response = Invoke-WebRequest -Uri $Uri -UseBasicParsing -TimeoutSec 3; if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) { return $true } } catch {}
    Start-Sleep -Seconds 1
  }
  return $false
}

$backendReady = Wait-Ready 'http://127.0.0.1:8004/health' 30
$frontendReady = Wait-Ready 'http://127.0.0.1:13004' 45
Write-Output "Backend process PID $($backend.Id); ready=$backendReady"
Write-Output "Frontend process PID $($frontend.Id); ready=$frontendReady"
Write-Output "Sanitized logs: $logRoot"
if ($backendReady) {
  try {
    $db = Invoke-WebRequest -Uri 'http://127.0.0.1:8004/health/database' -UseBasicParsing -TimeoutSec 10
    $dbReady = (($db.Content | ConvertFrom-Json).status -eq 'ok')
  } catch { $dbReady = $false }
} else { $dbReady = $false }
Write-Output "Backend database readiness=$dbReady"
if (-not $backendReady -or -not $frontendReady -or -not $dbReady) {
  Write-Output 'Startup failed. Recent sanitized diagnostics follow.'
  foreach ($log in @($backendErr,$backendOut,$frontendErr,$frontendOut)) {
    if (Test-Path -LiteralPath $log) {
      Write-Output "--- $([IO.Path]::GetFileName($log)) ---"
      Get-Content -LiteralPath $log -Tail 30 | ForEach-Object { $_ -replace '(?i)(password|secret|token|api[_-]?key|authorization)\s*[:=].*','$1=[REDACTED]' -replace '(?i)postgres(?:ql)?://[^\s]+','postgresql://[REDACTED]' }
    }
  }
  throw 'Phase 17B-4A startup readiness failed.'
}
Write-Output 'Both rehearsal application endpoints are ready.'
