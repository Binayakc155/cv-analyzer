$ErrorActionPreference = 'Stop'

$projectUrl = 'https://webmgxidfqqiviconzhg.supabase.co'
$jwksUrl = "$projectUrl/auth/v1/.well-known/jwks.json"
$envCandidates = @('.env.cloud.oauth', '.env.supabase.restoration', 'frontend/.env.local')

function Get-EnvNames([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    return @(Get-Content -LiteralPath $Path | Where-Object { $_ -match '^\s*[A-Za-z_][A-Za-z0-9_]*\s*=' } | ForEach-Object { ($_ -split '=', 2)[0].Trim() })
}

Write-Output 'Supabase Auth restoration preflight (read-only).'
Write-Output 'Secrets are not displayed or recorded.'

$present = @{}
foreach ($file in $envCandidates) {
    foreach ($name in (Get-EnvNames $file)) { $present[$name] = $true }
}

$required = @('AUTH_PROVIDER_MODE', 'SUPABASE_PROJECT_REF', 'SUPABASE_URL', 'SUPABASE_ISSUER', 'SUPABASE_JWKS_URL', 'SUPABASE_PUBLISHABLE_KEY')
$missing = @($required | Where-Object { -not $present.ContainsKey($_) })
if ($missing.Count -gt 0) {
    Write-Output ('Missing configuration variable names: ' + ($missing -join ', '))
    Write-Output 'Add them to an ignored local environment file, then rerun this preflight.'
    exit 2
}

$jwksResponse = $null
try {
    $jwksResponse = Invoke-WebRequest -Uri $jwksUrl -UseBasicParsing -TimeoutSec 20
} catch {
    $category = if ($_.Exception.Message -match 'certificate|TLS|SSL') { 'tls' } elseif ($_.Exception.Message -match 'resolve|host|DNS') { 'dns' } else { 'connectivity' }
    Write-Output ("JWKS request failed; category={0}; exception={1}" -f $category, $_.Exception.GetType().Name)
    exit 3
}

if ($jwksResponse.StatusCode -ne 200) {
    Write-Output ("JWKS request returned HTTP {0}; category=http_response" -f $jwksResponse.StatusCode)
    exit 4
}

try {
    $jwks = $jwksResponse.Content | ConvertFrom-Json
    $keys = @($jwks.keys)
    $algorithms = @($keys | ForEach-Object { $_.alg } | Where-Object { $_ })
    if ($keys.Count -lt 1 -or ($algorithms -notcontains 'ES256')) {
        Write-Output 'JWKS structure invalid or no ES256 signing key was returned; category=jwks_validation'
        exit 5
    }
} catch {
    Write-Output ("JWKS JSON validation failed; category=jwks_validation; exception={0}" -f $_.Exception.GetType().Name)
    exit 5
}

Write-Output ("JWKS HTTPS check passed: HTTP {0}; signing_algorithms={1}" -f $jwksResponse.StatusCode, (($algorithms | Sort-Object -Unique) -join ','))
Write-Output 'The project root URL is not used as a health check; a 404 there is an expected HTTP response, not a connectivity failure.'

Write-Output 'Configuration names and Supabase HTTPS/JWKS connectivity are ready.'
Write-Output 'No authentication activation or cloud mutation was performed.'
