<##
.SYNOPSIS
  URI-file based Supabase Phase 16A-3 setup launcher for Windows.

.DESCRIPTION
  Reads the administrator URI only from the ignored .env.cloud.admin file,
  passes the file path (never the URI) to Python, and relies on Python to
  enforce the configured session-pooler target and TLS verify-full CA.
  The URI file is removed only after runtime-role provisioning succeeds.
#>

[CmdletBinding()]
param(
    [switch]$OverwriteRuntimeFile
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$adminUriFile = Join-Path $projectRoot ".env.cloud.admin"
$caPath = Join-Path $projectRoot ".tmp\phase16a3-supabase\prod-ca-2021.crt"

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Project virtual-environment Python was not found."
}
if (-not (Test-Path -LiteralPath $adminUriFile -PathType Leaf)) {
    throw "Create .env.cloud.admin from .env.cloud.admin.example and paste the URI there."
}
if (-not (Test-Path -LiteralPath $caPath -PathType Leaf)) {
    throw "The complete Supabase CA certificate was not found at the expected local path."
}

$arguments = @(
    "-m", "scripts.interactive_cloud_setup",
    "--non-interactive",
    "--admin-uri-file", $adminUriFile,
    "--ca-path", $caPath
)
if ($OverwriteRuntimeFile) {
    $arguments += "--overwrite-runtime-file"
}

& $python @arguments
exit $LASTEXITCODE
