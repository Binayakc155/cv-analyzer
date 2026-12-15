$ErrorActionPreference = 'Stop'

$root = (Resolve-Path $PSScriptRoot).Path
$frontend = Join-Path $root 'frontend'
$authEnv = Join-Path $root '.env.cloud.oauth'
$runtimeEnv = Join-Path $root '.env.cloud.runtime'
$backendPort = 8002
$frontendPort = 13002

function Import-ProcessEnv([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { throw "Missing required environment file: $Path" }
    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^\s*#' -or $line -notmatch '^\s*([^=]+)=(.*)$') { continue }
        $name = $Matches[1].Trim()
        $value = $Matches[2].Trim().Trim('"')
        if ($name) { [Environment]::SetEnvironmentVariable($name, $value, 'Process') }
    }
}

function RequireEnv([string]$Name) {
    $value = [Environment]::GetEnvironmentVariable($Name, 'Process')
    if ([string]::IsNullOrWhiteSpace($value)) { throw "Missing required configuration variable: $Name" }
}

function AssertPortFree([int]$Port) {
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($listener) { throw "Port $Port is already in use. Stop only the intended demo process, then retry." }
}

Write-Output 'Supabase Auth demo startup.'
Write-Output 'Secrets are loaded only into child-process environment variables and are never printed.'

Import-ProcessEnv $runtimeEnv
Import-ProcessEnv $authEnv

$env:AUTH_PROVIDER_MODE = 'supabase'
$env:DATABASE_TARGET = 'local'
$env:GOOGLE_OAUTH_ENABLED = 'false'
$env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED = 'false'
$env:BACKEND_API_BASE_URL = "http://127.0.0.1:$backendPort"
$env:NEXT_PUBLIC_API_BASE_URL = "http://127.0.0.1:$backendPort"
$env:NEXT_PUBLIC_SITE_URL = "http://127.0.0.1:$frontendPort"
$env:SUPABASE_AUTH_SITE_URL = "http://127.0.0.1:$frontendPort"

foreach ($name in @('AUTH_PROVIDER_MODE','SUPABASE_PROJECT_REF','SUPABASE_URL','SUPABASE_ISSUER','SUPABASE_JWKS_URL','SUPABASE_PUBLISHABLE_KEY','DATABASE_TARGET','CLOUD_DATABASE_CA_PATH')) { RequireEnv $name }
if ($env:AUTH_PROVIDER_MODE -ne 'supabase') { throw 'AUTH_PROVIDER_MODE must be supabase in this launcher.' }
if ($env:DATABASE_TARGET -ne 'local') { throw 'This launcher requires the local PostgreSQL application database.' }
if ($env:GOOGLE_OAUTH_ENABLED -ne 'false' -or $env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED -ne 'false') { throw 'Google OAuth must remain disabled.' }
if ($env:SUPABASE_URL -notmatch '^https://') { throw 'SUPABASE_URL must use HTTPS.' }
if ($env:SUPABASE_ISSUER -ne "$($env:SUPABASE_URL.TrimEnd('/'))/auth/v1") { throw 'SUPABASE_ISSUER does not match SUPABASE_URL.' }
if ($env:SUPABASE_JWKS_URL -ne "$($env:SUPABASE_ISSUER.TrimEnd('/'))/.well-known/jwks.json") { throw 'SUPABASE_JWKS_URL does not match SUPABASE_ISSUER.' }
if (-not (Test-Path -LiteralPath $env:CLOUD_DATABASE_CA_PATH)) { throw 'CLOUD_DATABASE_CA_PATH does not point to a readable certificate.' }

try {
    $jwksResponse = Invoke-WebRequest -Uri $env:SUPABASE_JWKS_URL -UseBasicParsing -TimeoutSec 20
    if ($jwksResponse.StatusCode -ne 200) { throw "JWKS returned HTTP $($jwksResponse.StatusCode)." }
    $jwks = $jwksResponse.Content | ConvertFrom-Json
    $keys = @($jwks.keys)
    if ($keys.Count -lt 1 -or -not (@($keys | ForEach-Object alg) -contains 'ES256')) { throw 'No ES256 signing key was returned by Supabase.' }
} catch {
    throw "Supabase JWKS preflight failed: $($_.Exception.GetType().Name)."
}

AssertPortFree $backendPort
AssertPortFree $frontendPort

$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Python virtual environment is missing.' }
if (-not (Test-Path -LiteralPath (Join-Path $frontend 'node_modules'))) { throw 'Frontend dependencies are missing.' }

$backend = Start-Process powershell.exe -WorkingDirectory $root -PassThru -WindowStyle Normal -ArgumentList @('-NoProfile','-NoExit','-Command',"& '$python' -m uvicorn app.main:app --host 127.0.0.1 --port $backendPort")
$frontendProcess = Start-Process powershell.exe -WorkingDirectory $frontend -PassThru -WindowStyle Normal -ArgumentList @('-NoProfile','-NoExit','-Command',"& npm.cmd run dev -- --hostname 127.0.0.1 --port $frontendPort")

Start-Sleep -Seconds 8
Write-Output "Backend process started: PID $($backend.Id)"
Write-Output "Frontend process started: PID $($frontendProcess.Id)"
Write-Output "URL: http://127.0.0.1:$frontendPort"
Write-Output 'Provider: Supabase Auth; Google OAuth: disabled; local authentication fallback: disabled in this process.'
