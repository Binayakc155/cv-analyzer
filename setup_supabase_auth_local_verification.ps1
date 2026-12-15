$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Output 'Supabase Auth local PostgreSQL verification preflight.'
Write-Output 'No credentials, tokens or database contents are displayed.'

function Read-DotEnv([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return }
    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$') {
            $name = $Matches[1]; $value = $Matches[2].Trim()
            if ($value.StartsWith('"') -and $value.EndsWith('"')) { $value = $value.Substring(1, $value.Length - 2) }
            if ($value.StartsWith("'") -and $value.EndsWith("'")) { $value = $value.Substring(1, $value.Length - 2) }
            if ($value.Length -gt 0) { [Environment]::SetEnvironmentVariable($name, $value, 'Process') }
        }
    }
}

Read-DotEnv (Join-Path $root '.env')
$oauthFile = Join-Path $root '.env.cloud.oauth'
Read-DotEnv $oauthFile
$adminFile = Join-Path $root '.env.cloud.auth-admin'

$env:AUTH_PROVIDER_MODE = 'supabase'
$env:DATABASE_TARGET = 'local'
$env:GOOGLE_OAUTH_ENABLED = 'false'
$env:NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED = 'false'

if ($env:SUPABASE_PROJECT_REF -and $env:SUPABASE_PROJECT_REF -ne 'webmgxidfqqiviconzhg') { throw 'configuration: unexpected Supabase project reference.' }
$env:SUPABASE_PROJECT_REF = 'webmgxidfqqiviconzhg'
if ($env:SUPABASE_URL -ne 'https://webmgxidfqqiviconzhg.supabase.co') { throw 'configuration: SUPABASE_URL must target the approved project.' }
if (-not $env:SUPABASE_PUBLISHABLE_KEY -and -not $env:NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY) { throw 'configuration: publishable Supabase key is missing; configure it locally without using an admin key in frontend variables.' }
if (-not $env:DATABASE_URL) { throw 'configuration: DATABASE_URL is missing.' }
if ($env:CLOUD_DATABASE_URL) { throw 'database_target: CLOUD_DATABASE_URL is set; unset it for this local-only verification.' }
if ($env:DATABASE_URL -notmatch '(?i)(localhost|127\.0\.0\.1|::1)') { throw 'database_target: selected DATABASE_URL is not local; no cloud database connection is permitted.' }

$issuer = "$($env:SUPABASE_URL)/auth/v1"
$jwks = "$issuer/.well-known/jwks.json"
try {
    $response = Invoke-WebRequest -Uri $jwks -UseBasicParsing -TimeoutSec 20
} catch {
    throw "connectivity: JWKS HTTPS request failed in this PowerShell host ($($_.Exception.GetType().Name)); retry from normal Windows PowerShell if this managed runner blocks outbound network access."
}
if ($response.StatusCode -ne 200) { throw "connectivity: JWKS returned HTTP $($response.StatusCode)." }
$jwksObject = $response.Content | ConvertFrom-Json
$keys = @($jwksObject.keys)
if ($keys.Count -eq 0 -or -not ($keys | Where-Object { $_.alg -eq 'ES256' })) { throw 'connectivity: JWKS did not contain an ES256 signing key.' }
Write-Output 'JWKS HTTPS check passed: HTTP 200; ES256 signing key present.'

$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'environment: .venv Python executable is missing.' }
$check = @'
from app.database.session import SessionLocal
from sqlalchemy import text
s = SessionLocal()
try:
    exists = bool(s.execute(text("select exists(select 1 from information_schema.tables where table_schema='public' and table_name='supabase_identity_links')")).scalar())
    if not exists:
        raise SystemExit('migration: public.supabase_identity_links is missing')
    rows = s.execute(text('select count(*) from public.supabase_identity_links')).scalar()
    print(f'LOCAL_MAPPING_TABLE=present; mapping_rows={rows}')
finally:
    s.close()
'@
$encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($check))
& $python -c "import base64;exec(base64.b64decode('$encoded'))"
if ($LASTEXITCODE -ne 0) { throw 'database: local migration/table verification failed.' }

if (-not (Test-Path -LiteralPath $adminFile)) {
    throw 'credential_missing: create .env.cloud.auth-admin locally from .env.cloud.auth-admin.example using a newly rotated server-only key.'
}
Read-DotEnv $adminFile
$adminKey = $env:SUPABASE_AUTH_ADMIN_KEY
if (-not $adminKey) { throw 'credential_missing: SUPABASE_AUTH_ADMIN_KEY is empty.' }
if ($adminKey -notmatch '^(sb_secret_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)$') { throw 'credential_format: unsupported Auth Admin key format.' }

Write-Output 'Local target and Supabase Auth configuration are ready.'
Write-Output 'Live Auth fixture tests are not run by this preflight; use the replacement key only after local checks pass.'
