$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $PSScriptRoot).Path
$envFile = Join-Path $root '.env.cloud.rehearsal.local'
$frontend = Join-Path $root 'frontend'
$python = Join-Path $root '.venv\Scripts\python.exe'
$backendPort = 8004
$frontendPort = 13004

if (-not (Test-Path -LiteralPath $envFile)) { throw 'Missing .env.cloud.rehearsal.local. Copy the example and fill it locally.' }
if (-not (Test-Path -LiteralPath $python)) { throw 'Missing Python virtual environment.' }

foreach ($line in Get-Content -LiteralPath $envFile) {
  if ($line -match '^\s*#' -or $line -notmatch '^\s*([^=]+)=(.*)$') { continue }
  $name = $Matches[1].Trim(); $value = $Matches[2].Trim().Trim('"')
  if ($name) { [Environment]::SetEnvironmentVariable($name, $value, 'Process') }
}

function Require([string]$Name) {
  $value = [Environment]::GetEnvironmentVariable($Name, 'Process')
  if ([string]::IsNullOrWhiteSpace($value) -or $value.StartsWith('<')) { throw "Missing or placeholder configuration: $Name" }
}
foreach ($name in @('AUTH_PROVIDER_MODE','DATABASE_TARGET','SUPABASE_PROJECT_REF','SUPABASE_URL','SUPABASE_ISSUER','SUPABASE_JWKS_URL','SUPABASE_PUBLISHABLE_KEY','CLOUD_DATABASE_URL','CLOUD_DATABASE_CA_PATH')) { Require $name }
if ($env:AUTH_PROVIDER_MODE -ne 'supabase') { throw 'AUTH_PROVIDER_MODE must be supabase.' }
if ($env:DATABASE_TARGET -ne 'cloud') { throw 'DATABASE_TARGET must be cloud for this rehearsal.' }
if ($env:SUPABASE_PROJECT_REF -ne 'klwxduuedqjeuiilorgm') { throw 'Wrong rehearsal project reference.' }
if ($env:SUPABASE_URL -notmatch '^https://') { throw 'SUPABASE_URL must use HTTPS.' }
if (-not (Test-Path -LiteralPath $env:CLOUD_DATABASE_CA_PATH)) { throw 'CLOUD_DATABASE_CA_PATH is not readable.' }
try {
  $dbUri = [Uri]$env:CLOUD_DATABASE_URL
  if ($dbUri.Scheme -notmatch '^postgres(?:ql)?$' -or [string]::IsNullOrWhiteSpace($dbUri.Host) -or $dbUri.Host -in @('localhost','127.0.0.1','::1')) { throw 'invalid rehearsal database host' }
  if ($dbUri.Query -notmatch '(?i)sslmode=verify-full') { throw 'sslmode=verify-full is required' }
} catch { throw 'CLOUD_DATABASE_URL must be a non-loopback PostgreSQL URI.' }
$env:DATABASE_URL = $env:CLOUD_DATABASE_URL
if ($env:GOOGLE_OAUTH_ENABLED -ne 'false' -or $env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED -ne 'false') { throw 'Google OAuth must remain disabled.' }

$jwks = Invoke-WebRequest -Uri $env:SUPABASE_JWKS_URL -UseBasicParsing -TimeoutSec 20
if ($jwks.StatusCode -ne 200) { throw "JWKS preflight failed with HTTP $($jwks.StatusCode)." }
$parsed = $jwks.Content | ConvertFrom-Json
if (-not (@($parsed.keys | ForEach-Object alg) -contains 'ES256')) { throw 'No ES256 signing key returned.' }

Write-Output 'Phase 17B-4 rehearsal environment validated; secrets were not printed.'
Write-Output 'Run the host-side live runner only after reviewing the isolated credentials.'
Write-Output "Frontend target: http://127.0.0.1:$frontendPort"
Write-Output "Backend target: http://127.0.0.1:$backendPort"
