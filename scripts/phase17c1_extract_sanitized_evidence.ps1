<##
Read only the non-sensitive acceptance fields from the two protected Phase 17C-1
evidence files. This script intentionally does not print native command output,
database rows, connection strings, passwords, tokens, or Auth identities.

Run from an authorized Windows PowerShell account in the repository root:

  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\phase17c1_extract_sanitized_evidence.ps1
##>
[CmdletBinding()]
param(
    [string]$ProjectRoot = "",
    [string]$BackupEvidencePath = "",
    [string]$RehearsalEvidencePath = ""
)

if ([string]::IsNullOrWhiteSpace($ProjectRoot)) {
    $scriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
    $ProjectRoot = Split-Path -Parent $scriptDirectory
}

if ([string]::IsNullOrWhiteSpace($BackupEvidencePath)) {
    $BackupEvidencePath = Join-Path $ProjectRoot ".tmp\phase17c1-backup\20261217044854\host_evidence_v1.json"
}
if ([string]::IsNullOrWhiteSpace($RehearsalEvidencePath)) {
    $RehearsalEvidencePath = Join-Path $ProjectRoot ".tmp\phase17c1-e2e\20261217044805\rehearsal_evidence_v1.json"
}

function Read-Evidence([string]$Path, [string]$Label) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "${Label}_evidence_missing_or_inaccessible"
    }
    try {
        return Get-Content -LiteralPath $Path -Raw -ErrorAction Stop | ConvertFrom-Json
    } catch {
        throw "${Label}_evidence_read_failed:$($_.Exception.GetType().Name)"
    }
}

function Get-Field($Object, [string]$Name) {
    if ($null -eq $Object) { return $null }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function Get-BackupSummary($Backup) {
    if ($null -eq $Backup) { return @() }
    $items = @()
    foreach ($item in @($Backup)) {
        $files = @()
        foreach ($fileProperty in @((Get-Field $item "files").PSObject.Properties)) {
            $file = $fileProperty.Value
            $files += [ordered]@{
                name = $fileProperty.Name
                size_bytes = Get-Field $file "size_bytes"
                sha256 = Get-Field $file "sha256"
            }
        }
        $items += [ordered]@{
            label = Get-Field $item "label"
            restore_list_verified = Get-Field $item "restore_list_verified"
            files = $files
        }
    }
    return $items
}

$backupEvidence = Read-Evidence $BackupEvidencePath "backup"
$rehearsalEvidence = Read-Evidence $RehearsalEvidencePath "rehearsal"

$backupSummary = [ordered]@{
    phase = Get-Field $backupEvidence "phase"
    status = Get-Field $backupEvidence "status"
    project_ref = Get-Field $backupEvidence "project_ref"
    cloud_mutations_performed = Get-Field $backupEvidence "cloud_mutations_performed"
    production_inventory = Get-Field $backupEvidence "production_inventory"
    local_inventory = Get-Field $backupEvidence "local_inventory"
    isolated_restore_inventory = Get-Field $backupEvidence "isolated_restore_inventory"
    backups = Get-BackupSummary (Get-Field $backupEvidence "backups")
    restore_database_removed = Get-Field $backupEvidence "restore_database_removed"
    credentials_printed = Get-Field $backupEvidence "credentials_printed"
    raw_database_rows_recorded = Get-Field $backupEvidence "raw_database_rows_recorded"
    raw_auth_records_recorded = Get-Field $backupEvidence "raw_auth_records_recorded"
}

$compatibility = Get-Field $rehearsalEvidence "postgresql19_to_17_compatibility"
$rehearsalSummary = [ordered]@{
    phase = Get-Field $rehearsalEvidence "phase"
    mode = Get-Field $rehearsalEvidence "mode"
    status = Get-Field $rehearsalEvidence "status"
    database_host = Get-Field $rehearsalEvidence "database_host"
    database_port = Get-Field $rehearsalEvidence "database_port"
    source_version = Get-Field $rehearsalEvidence "source_version"
    restore_version = Get-Field $rehearsalEvidence "restore_version"
    source_rows_verification = Get-Field $rehearsalEvidence "source_rows_verification"
    restored_definition_verification = Get-Field $rehearsalEvidence "restored_definition_verification"
    archive_format = Get-Field $rehearsalEvidence "archive_format"
    archive_size_bytes = Get-Field $rehearsalEvidence "archive_size_bytes"
    archive_sha256 = Get-Field $rehearsalEvidence "archive_sha256"
    archive_checksum_reverified = Get-Field $rehearsalEvidence "archive_checksum_reverified"
    pg_dump_custom_completed = Get-Field $rehearsalEvidence "pg_dump_custom_completed"
    pg_dump_schema_completed = Get-Field $rehearsalEvidence "pg_dump_schema_completed"
    pg_restore_list_verified = Get-Field $rehearsalEvidence "pg_restore_list_verified"
    pg_restore_completed = Get-Field $rehearsalEvidence "pg_restore_completed"
    source_database_removed = Get-Field $rehearsalEvidence "source_database_removed"
    restore_database_removed = Get-Field $rehearsalEvidence "restore_database_removed"
    cleanup_errors = Get-Field $rehearsalEvidence "cleanup_errors"
    postgresql19_to_17_compatibility = $compatibility
    credentials_printed = Get-Field $rehearsalEvidence "credentials_printed"
    synthetic_records_only = Get-Field $rehearsalEvidence "synthetic_records_only"
    existing_databases_modified = Get-Field $rehearsalEvidence "existing_databases_modified"
}

[ordered]@{
    evidence_read = $true
    backup = $backupSummary
    rehearsal = $rehearsalSummary
    secrets_or_tokens_printed = $false
} | ConvertTo-Json -Depth 12
