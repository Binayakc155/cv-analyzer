[CmdletBinding()]
param(
    [switch]$RefreshCatalog
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot ".")).Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$manifest = Join-Path $root "evaluation\cloud_migration\security_manifest_20261211_11.json"
$extractor = Join-Path $root "scripts\phase17d_security_manifest.py"
$rehearsal = Join-Path $root "scripts\phase17d_security_rehearsal.py"
if (-not (Test-Path -LiteralPath $python)) { throw "python_virtual_environment_missing" }
if (-not (Test-Path -LiteralPath $rehearsal)) { throw "security_rehearsal_missing" }

if ($RefreshCatalog) {
    if (-not (Test-Path -LiteralPath $extractor)) { throw "security_catalog_extractor_missing" }
    & $python -m scripts.phase17d_security_manifest --source both --output $manifest
    if ($LASTEXITCODE -ne 0) { throw "security_catalog_extraction_blocked" }
} else {
    Write-Output "Using the completed read-only security manifest; cloud catalog extraction was not repeated."
}

& $python -m scripts.phase17d_security_rehearsal --manifest $manifest
if ($LASTEXITCODE -ne 0) { throw "security_rehearsal_blocked" }

Write-Output "Phase 17D disposable PostgreSQL 17 security rehearsal completed."
Write-Output "No production mutation was performed."
