[CmdletBinding()]
param(
    [switch]$Start,
    [int]$BackendPort = 8002,
    [int]$FrontendPort = 13002
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $PSScriptRoot).Path
$frontend = Join-Path $root 'frontend'
$runtimeEnv = Join-Path $root '.env.cloud.runtime'
$authEnv = Join-Path $root '.env.cloud.oauth'
$python = Join-Path $root '.venv\Scripts\python.exe'

function Import-ProcessEnv([string]$PathValue) {
    if (-not (Test-Path -LiteralPath $PathValue -PathType Leaf)) { throw "missing_environment_file:$PathValue" }
    try {
        foreach ($line in Get-Content -LiteralPath $PathValue) {
            if ($line -match '^\s*#' -or $line -notmatch '^\s*([^=]+)=(.*)$') { continue }
            $name = $Matches[1].Trim(); $value = $Matches[2].Trim().Trim('"')
            if ($name) { [Environment]::SetEnvironmentVariable($name, $value, 'Process') }
        }
    } catch [System.UnauthorizedAccessException] {
        throw "protected_environment_file_access_denied:$PathValue"
    }
}

Import-ProcessEnv $runtimeEnv
Import-ProcessEnv $authEnv
$env:AUTH_PROVIDER_MODE = 'supabase'
$env:DATABASE_TARGET = 'cloud'
$env:STORAGE_BACKEND = 'supabase'
$env:GOOGLE_OAUTH_ENABLED = 'false'
$env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED = 'false'
$env:BACKEND_API_BASE_URL = "http://127.0.0.1:$BackendPort"
$env:NEXT_PUBLIC_API_BASE_URL = "http://127.0.0.1:$BackendPort"
$env:NEXT_PUBLIC_SITE_URL = "http://127.0.0.1:$FrontendPort"

foreach ($name in @('SUPABASE_PROJECT_REF','SUPABASE_URL','SUPABASE_ISSUER','SUPABASE_JWKS_URL','SUPABASE_PUBLISHABLE_KEY','CLOUD_DATABASE_CA_PATH','SUPABASE_STORAGE_SERVER_KEY')) {
    if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($name, 'Process'))) { throw "missing_runtime_configuration:$name" }
}
if ([string]::IsNullOrWhiteSpace($env:CLOUD_DATABASE_URL)) {
    foreach ($name in @('CLOUD_DATABASE_HOST','CLOUD_DATABASE_USER','CLOUD_DATABASE_PASSWORD','CLOUD_DATABASE_NAME')) {
        if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($name, 'Process'))) { throw "missing_runtime_configuration:$name" }
    }
} elseif ($env:CLOUD_DATABASE_URL -notmatch '(?i)(^|[?&])sslmode=verify-full(&|$)') {
    throw 'cloud_database_tls_verify_full_required'
}
if ($env:CLOUD_DATABASE_USER -and $env:CLOUD_DATABASE_USER -notmatch '^cv_analyzer_app(\.|$)') { throw 'scoped_runtime_role_required' }
if ($env:SUPABASE_PROJECT_REF -ne 'webmgxidfqqiviconzhg') { throw 'production_project_reference_mismatch' }
if ($env:SUPABASE_URL -notmatch '^https://') { throw 'supabase_url_must_use_https' }
if ($env:SUPABASE_ISSUER -ne "$($env:SUPABASE_URL.TrimEnd('/'))/auth/v1") { throw 'supabase_issuer_mismatch' }
if ($env:SUPABASE_JWKS_URL -ne "$($env:SUPABASE_ISSUER.TrimEnd('/'))/.well-known/jwks.json") { throw 'supabase_jwks_url_mismatch' }
if (-not (Test-Path -LiteralPath $env:CLOUD_DATABASE_CA_PATH -PathType Leaf)) { throw 'cloud_database_ca_missing' }
if ($env:GOOGLE_OAUTH_ENABLED -ne 'false' -or $env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED -ne 'false') { throw 'google_oauth_must_remain_disabled' }

Write-Output 'Hybrid production runtime configuration validated; secrets were not printed.'
Write-Output 'DATABASE_TARGET=cloud; Auth provider=Supabase; Storage backend=Supabase; Google OAuth=disabled.'
if (-not $Start) {
    Write-Output 'Preflight only. Re-run with -Start after migration approval and write-freeze completion.'
    exit 0
}

$backend = Start-Process powershell.exe -WorkingDirectory $root -PassThru -WindowStyle Normal -ArgumentList @('-NoProfile','-NoExit','-Command',"& '$python' -m uvicorn app.main:app --host 127.0.0.1 --port $BackendPort")
$frontendProcess = Start-Process powershell.exe -WorkingDirectory $frontend -PassThru -WindowStyle Normal -ArgumentList @('-NoProfile','-NoExit','-Command',"& npm.cmd run dev -- --hostname 127.0.0.1 --port $FrontendPort")
Write-Output "Hybrid processes started: backend PID $($backend.Id); frontend PID $($frontendProcess.Id)."
