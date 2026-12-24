[CmdletBinding()]
param(
    [switch]$PlanOnly,
    [switch]$ApproveProductionExecution,
    [switch]$ConfirmProductionTarget,
    [switch]$ConfirmDatabaseTarget,
    [switch]$ConfirmNoAuthMutations,
    [switch]$ConfirmQuarantineDisposition,
    [switch]$Preflight,
    [switch]$IncludeStorage,
    [string]$SourceEnv = ".env",
    [string]$TargetEnv = ".env.cloud.admin",
    [string]$TargetSupplementalEnv = ".env.cloud.runtime",
    [string]$SourceRoot = ".",
    [string]$ProjectRef = "webmgxidfqqiviconzhg"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($ProjectRef -ne "webmgxidfqqiviconzhg") {
    throw "phase17d_production_project_mismatch"
}

$root = (Resolve-Path (Join-Path $PSScriptRoot ".." )).Path
$packageValidator = Join-Path $root "scripts\phase17d_validate_package.py"
$jsonbAdapter = Join-Path $root "scripts\phase17d_migration_adapters.py"
$securityManifest = Join-Path $root "evaluation\cloud_migration\security_manifest_20261211_11.json"
$executor = Join-Path $root "scripts\phase17d_production_migration.py"
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) { throw "python_virtual_environment_missing" }
if (-not (Test-Path -LiteralPath $jsonbAdapter)) { throw "phase17d_jsonb_adapter_missing" }
if (-not (Test-Path -LiteralPath $securityManifest)) { throw "phase17d_security_manifest_missing" }
if (-not (Test-Path -LiteralPath $executor)) { throw "phase17d_executor_missing" }

function Resolve-ProjectFile([string]$PathValue) {
    if ([System.IO.Path]::IsPathRooted($PathValue)) { return $PathValue }
    return (Join-Path $root $PathValue)
}

$sourcePath = Resolve-ProjectFile $SourceEnv
$targetPath = Resolve-ProjectFile $TargetEnv
$targetSupplementalPath = Resolve-ProjectFile $TargetSupplementalEnv
if (-not (Test-Path -LiteralPath $sourcePath -PathType Leaf)) { throw "source_environment_file_missing:$SourceEnv" }
if (-not (Test-Path -LiteralPath $targetPath -PathType Leaf)) { throw "target_environment_file_missing:$TargetEnv" }
if ($IncludeStorage -and -not (Test-Path -LiteralPath $targetSupplementalPath -PathType Leaf)) { throw "target_supplemental_environment_file_missing:$TargetSupplementalEnv" }

& $python $packageValidator
if ($LASTEXITCODE -ne 0) { throw "phase17d_package_validation_failed" }

if ($Preflight) {
    $preflightArgs = @('-m','scripts.phase17d_production_migration','--source-env',$sourcePath,'--target-env',$targetPath,'--source-root',(Resolve-ProjectFile $SourceRoot),'--project-ref',$ProjectRef,'--preflight')
    if (Test-Path -LiteralPath $targetSupplementalPath -PathType Leaf) { $preflightArgs += @('--supplemental-target-env',$targetSupplementalPath) }
    & $python @preflightArgs
    if ($LASTEXITCODE -ne 0) { throw "phase17d_read_only_preflight_failed" }
    exit 0
}

if ($PlanOnly -or (-not $ApproveProductionExecution)) {
    Write-Output "Phase 17D plan validation completed; no production mutation was performed."
    Write-Output "Business merge JSONB adaptation: scripts.phase17d_migration_adapters.adapt_jsonb"
    Write-Output "Security manifest: evaluation/cloud_migration/security_manifest_20261211_11.json"
    Write-Output "The migration remains approval-gated. Use -ApproveProductionExecution and -ConfirmProductionTarget only after the consolidated package is approved."
    exit 0
}

if (-not $ConfirmProductionTarget) {
    throw "explicit_production_target_confirmation_required"
}
if (-not $ConfirmDatabaseTarget) { throw "explicit_production_database_confirmation_required" }
if (-not $ConfirmNoAuthMutations) { throw "explicit_no_auth_mutations_confirmation_required" }
if (-not $ConfirmQuarantineDisposition) { throw "explicit_quarantine_disposition_confirmation_required" }
$env:ALLOW_PRODUCTION_MIGRATION = "true"
$args = @(
    "-m", "scripts.phase17d_production_migration",
    "--source-env", $sourcePath,
    "--target-env", $targetPath,
    "--supplemental-target-env", $targetSupplementalPath,
    "--source-root", (Resolve-ProjectFile $SourceRoot),
    "--project-ref", $ProjectRef,
    "--execute",
    "--confirm-project",
    "--confirm-database",
    "--confirm-no-auth-mutations"
    "--approve-quarantine"
)
if ($IncludeStorage) { $args += "--include-storage" }
& $python @args
if ($LASTEXITCODE -ne 0) { throw "phase17d_production_executor_failed" }
