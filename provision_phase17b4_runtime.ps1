$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $PSScriptRoot).Path
$adminFile = Join-Path $root '.env.cloud.rehearsal.admin.local'
$runtimeFile = Join-Path $root '.env.cloud.rehearsal.local'
$caPath = Join-Path $root 'evaluation\cloud_migration\supabase-ca.crt'
$psql = (Get-Command psql.exe -ErrorAction SilentlyContinue).Source
if (-not $psql) {
  $candidates = @(
    'C:\Program Files\PostgreSQL\17\bin\psql.exe',
    'C:\Program Files\PostgreSQL\16\bin\psql.exe',
    'C:\Program Files\PostgreSQL\15\bin\psql.exe'
  )
  $psql = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $psql) { throw 'psql.exe is required on the host.' }
if (-not (Test-Path -LiteralPath $adminFile)) { throw 'Create .env.cloud.rehearsal.admin.local with REHEARSAL_ADMIN_DATABASE_URL locally.' }
if (-not (Test-Path -LiteralPath $runtimeFile)) { throw 'Missing .env.cloud.rehearsal.local.' }

function Read-EnvValue([string]$path, [string]$name) {
  foreach ($line in Get-Content -LiteralPath $path) {
    if ($line -match ('^\s*' + [regex]::Escape($name) + '\s*=\s*(.*)$')) { return $Matches[1].Trim().Trim('"') }
  }
  return ''
}
$adminUri = Read-EnvValue $adminFile 'REHEARSAL_ADMIN_DATABASE_URL'
if ([string]::IsNullOrWhiteSpace($adminUri) -or $adminUri.StartsWith('<')) { throw 'Missing administrator URI in protected rehearsal admin file.' }
$runtimeCa = Read-EnvValue $runtimeFile 'CLOUD_DATABASE_CA_PATH'
if ([string]::IsNullOrWhiteSpace($runtimeCa)) { $runtimeCa = $caPath }
if (-not (Test-Path -LiteralPath $runtimeCa)) { throw 'Trusted CA certificate was not found.' }

$bytes = New-Object byte[] 32
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
$runtimePassword = [Convert]::ToBase64String($bytes).Replace('+','-').Replace('/','_').TrimEnd('=') + 'aA1!'
$encodedPassword = [Uri]::EscapeDataString($runtimePassword)
$role = 'cv_analyzer_app'
$projectRef = 'klwxduuedqjeuiilorgm'
$env:PGSSLMODE = 'verify-full'
$env:PGSSLROOTCERT = (Resolve-Path -LiteralPath $runtimeCa).Path
$env:PGCONNSTRING = $adminUri
$sql = "select format('alter role %I with login password %L', '$role', '$runtimePassword');"
$alter = & $psql --no-psqlrc --tuples-only --no-align --dbname $env:PGCONNSTRING --command $sql 2>$null
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($alter)) { Remove-Item Env:PGCONNSTRING -ErrorAction SilentlyContinue; throw 'Administrator connection or role inspection failed.' }
$env:PGCONNSTRING = $adminUri
& $psql --no-psqlrc --tuples-only --no-align --dbname $env:PGCONNSTRING --command $alter *> $null
if ($LASTEXITCODE -ne 0) { Remove-Item Env:PGCONNSTRING -ErrorAction SilentlyContinue; throw 'Runtime role provisioning failed.' }
Remove-Item Env:PGCONNSTRING -ErrorAction SilentlyContinue

$uri = [Uri]$adminUri
$runtimeHost = $uri.Host
$runtimePort = if ($uri.Port -gt 0) { $uri.Port } else { 5432 }
$runtimeUser = $role
$poolerUser = "$role.$projectRef"
$runtimeDb = $uri.AbsolutePath.TrimStart('/')
$escapedCa = [Uri]::EscapeDataString((Resolve-Path $runtimeCa).Path)
$tlsQuery = 'sslmode=verify-full&sslrootcert=' + $escapedCa
$runtimeUri = ('postgresql://{0}:{1}@{2}:{3}/{4}?{5}' -f $poolerUser,$encodedPassword,$runtimeHost,$runtimePort,$runtimeDb,$tlsQuery)
$lines = Get-Content -LiteralPath $runtimeFile
$out = foreach ($line in $lines) {
  if ($line -match '^\s*CLOUD_DATABASE_URL\s*=') { "CLOUD_DATABASE_URL=$runtimeUri" }
  elseif ($line -match '^\s*CLOUD_DATABASE_USER\s*=') { "CLOUD_DATABASE_USER=$poolerUser" }
  elseif ($line -match '^\s*CLOUD_DATABASE_PASSWORD\s*=') { "CLOUD_DATABASE_PASSWORD=$runtimePassword" }
  elseif ($line -match '^\s*CLOUD_DATABASE_CA_PATH\s*=') { "CLOUD_DATABASE_CA_PATH=$((Resolve-Path $runtimeCa).Path)" }
  else { $line }
}
Set-Content -LiteralPath $runtimeFile -Value $out -Encoding utf8
$env:PGCONNSTRING = $runtimeUri
$probe = & $psql --no-psqlrc --tuples-only --no-align --dbname $env:PGCONNSTRING --command 'select current_user' 2>$null
$probeExit = $LASTEXITCODE
Remove-Item Env:PGCONNSTRING -ErrorAction SilentlyContinue
if ($probeExit -ne 0 -or ($probe -join '').Trim() -ne $role) { throw 'Restricted runtime TLS/database connectivity verification failed.' }
Remove-Variable runtimePassword,encodedPassword,adminUri,runtimeUri -ErrorAction SilentlyContinue
Write-Output 'Restricted rehearsal runtime role configured and TLS/database connectivity verified; credentials were not printed.'
Write-Output 'Run run_phase17b4_rehearsal.ps1 to verify TLS and application readiness.'
