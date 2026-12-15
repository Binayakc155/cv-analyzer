<#
.SYNOPSIS
  Runs the Phase 16B-3 Supabase Auth acceptance workflow.

.DESCRIPTION
  Runs the file-based Auth Admin acceptance workflow. The credential is read
  by the child Python process from the dedicated ignored local environment
  file and is never a command-line argument, printed, or passed to frontend
  processes. The Python workflow removes the file only after acceptance and
  complete fictional-fixture cleanup.
#>

[CmdletBinding()]
param(
    [string]$RuntimeEnvironmentFile = ".env.cloud.runtime",
    [string]$AdminEnvironmentFile = ".env.cloud.auth-admin"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$runtimeFile = Join-Path $projectRoot $RuntimeEnvironmentFile
$adminFile = Join-Path $projectRoot $AdminEnvironmentFile

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Project virtual-environment Python was not found."
}
if (-not (Test-Path -LiteralPath $runtimeFile -PathType Leaf)) {
    throw "The existing ignored runtime environment file was not found."
}
if (-not (Test-Path -LiteralPath $adminFile -PathType Leaf)) {
    throw "The dedicated .env.cloud.auth-admin file was not found."
}

& $python -m scripts.phase16b3_auth_acceptance --runtime-env-file $runtimeFile --admin-env-file $adminFile
$exitCode = $LASTEXITCODE
if ($exitCode -ne 0) {
    $reportPath = Join-Path $projectRoot "reports\supabase_auth_phase16b3_verification_v1.json"
    $category = "unknown"
    if (Test-Path -LiteralPath $reportPath -PathType Leaf) {
        try {
            $report = Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
            if ($report.error_category) { $category = [string]$report.error_category }
        } catch { }
    }
    Write-Output "Phase 16B-3 stopped safely; failure category: $category. No credential was printed."
} else {
    Write-Output "Phase 16B-3 completed; see reports\supabase_auth_phase16b3_verification_v1.json. No credential was printed."
}
exit $exitCode
