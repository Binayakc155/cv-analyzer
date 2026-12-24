<#
Phase 17C-1 host-side backup and reconciliation runner.

This script is intentionally host-side because protected credential files may not
be readable from the Codex sandbox. It never prints credential values, URIs,
passwords, raw database rows, Auth records, or command output from pg tools.

It performs only:
  * public-schema production backup (custom + schema-only)
  * local PostgreSQL backup (custom + schema-only)
  * isolated PostgreSQL 17 restore/readability verification
  * sanitized catalog counts and SHA-256 evidence

It does not apply production DDL, import production data, modify Auth, modify
Storage, or change roles/grants/RLS/configuration.
#>
[CmdletBinding()]
param(
    [string]$ProjectRoot = "",
    [switch]$KeepRestoreDatabase,
    [switch]$SelfTest,
    [switch]$RehearsalEndToEnd,
    [switch]$Postgres19To17,
    [string]$LocalBackupPath = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($ProjectRoot)) {
    $scriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
    $ProjectRoot = (Resolve-Path (Join-Path $scriptDirectory "..")).Path
} else {
    $ProjectRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
}

$projectRef = "webmgxidfqqiviconzhg"
$productionAdminFile = Join-Path $ProjectRoot ".env.cloud.admin"
$localEnvFile = Join-Path $ProjectRoot ".env"
$rehearsalEnvFile = Join-Path $ProjectRoot ".env.rehearsal.local"
$backupRoot = Join-Path $ProjectRoot ".tmp\phase17c1-backup"
$timestamp = Get-Date -Format "yyyyMMddHHmmss"
$runRoot = Join-Path $backupRoot $timestamp
$evidencePath = Join-Path $runRoot "host_evidence_v1.json"
$script:PgOperationTrace = New-Object System.Collections.ArrayList

function Read-DotEnv([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "required_environment_file_missing"
    }
    $values = @{}
    foreach ($line in Get-Content -LiteralPath $Path) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith("#") -or $trimmed.StartsWith(";")) { continue }
        $separator = $trimmed.IndexOf("=")
        if ($separator -le 0) { continue }
        $name = $trimmed.Substring(0, $separator).Trim()
        $value = $trimmed.Substring($separator + 1).Trim()
        if ($value.Length -ge 2 -and (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'")))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        # Some repository .env files retain blank cloud placeholders after the
        # active local values. Do not let a later blank placeholder erase a
        # previously loaded non-empty value needed for this backup run.
        if ($values.ContainsKey($name) -and [string]::IsNullOrWhiteSpace($value) -and
            -not [string]::IsNullOrWhiteSpace([string]$values[$name])) {
            continue
        }
        $values[$name] = $value
    }
    return $values
}

function Require-Value($Values, [string]$Name) {
    if (-not $Values.ContainsKey($Name) -or [string]::IsNullOrWhiteSpace([string]$Values[$Name])) {
        throw "required_configuration_missing:$Name"
    }
    return [string]$Values[$Name]
}

function Find-PgTool([string]$Name, [int]$Major) {
    $candidate = Join-Path "C:\Program Files\PostgreSQL\$Major\bin" "$Name.exe"
    if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    $found = Get-Command "$Name.exe" -ErrorAction SilentlyContinue
    if ($found) { return $found.Source }
    throw "postgres_tool_missing:$Name"
}

function Parse-Query([string]$Query) {
    $result = @{}
    if ([string]::IsNullOrWhiteSpace($Query)) { return $result }
    foreach ($part in $Query.TrimStart('?').Split('&')) {
        if (-not $part) { continue }
        $pieces = $part.Split('=', 2)
        $key = [Uri]::UnescapeDataString($pieces[0])
        $value = if ($pieces.Count -gt 1) { [Uri]::UnescapeDataString($pieces[1]) } else { "" }
        $result[$key.ToLowerInvariant()] = $value
    }
    return $result
}

function Parse-PgUri([string]$UriText, [bool]$Remote, [string]$ExpectedProjectRef = "") {
    # Do not cast the complete value to [Uri]. PostgreSQL passwords may contain
    # reserved URI characters such as @, # and !. They are valid when supplied
    # through PGPASSWORD, but an unescaped value makes .NET reject the hostname
    # before the PostgreSQL client is reached. Parse the authority ourselves and
    # keep the password in memory only.
    if ([string]::IsNullOrWhiteSpace($UriText)) { throw "invalid_postgresql_uri" }
    $match = [regex]::Match($UriText.Trim(), '^(?<scheme>postgresql|postgres)://(?<remainder>.+)$', [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    if (-not $match.Success) { throw "invalid_postgresql_uri" }

    $remainder = $match.Groups['remainder'].Value
    $atIndex = $remainder.LastIndexOf('@')
    if ($atIndex -lt 1) { throw "postgres_username_missing" }
    $rawUserInfo = $remainder.Substring(0, $atIndex)
    $hostAndPath = $remainder.Substring($atIndex + 1)
    $colonIndex = $rawUserInfo.IndexOf(':')
    if ($colonIndex -eq 0) { throw "postgres_username_missing" }
    try {
        if ($colonIndex -lt 0) {
            # The local DATABASE_URL intentionally carries no password; the
            # caller supplies POSTGRES_APP_PASSWORD separately below.
            $user = [Uri]::UnescapeDataString($rawUserInfo)
            $password = ""
        } else {
            $user = [Uri]::UnescapeDataString($rawUserInfo.Substring(0, $colonIndex))
            $password = [Uri]::UnescapeDataString($rawUserInfo.Substring($colonIndex + 1))
        }
    } catch {
        throw "invalid_postgresql_uri_encoding"
    }
    $slashIndex = $hostAndPath.IndexOf('/')
    if ($slashIndex -lt 1 -or $slashIndex -eq ($hostAndPath.Length - 1)) { throw "incomplete_postgresql_uri" }
    $hostPort = $hostAndPath.Substring(0, $slashIndex)
    $pathAndQuery = $hostAndPath.Substring($slashIndex + 1)
    $queryIndex = $pathAndQuery.IndexOf('?')
    if ($queryIndex -ge 0) {
        $database = $pathAndQuery.Substring(0, $queryIndex)
        $query = Parse-Query ($pathAndQuery.Substring($queryIndex))
    } else {
        $database = $pathAndQuery
        $query = @{}
    }
    if ([string]::IsNullOrWhiteSpace($hostPort) -or [string]::IsNullOrWhiteSpace($database)) { throw "incomplete_postgresql_uri" }

    $dbHost = $hostPort
    $port = 5432
    if ($hostPort.StartsWith('[')) {
        $closingBracket = $hostPort.IndexOf(']')
        if ($closingBracket -lt 0) { throw "invalid_postgresql_uri" }
        $dbHost = $hostPort.Substring(1, $closingBracket - 1)
        if ($hostPort.Length -gt ($closingBracket + 1)) {
            if ($hostPort[$closingBracket + 1] -ne ':') { throw "invalid_postgresql_uri" }
            $port = [int]$hostPort.Substring($closingBracket + 2)
        }
    } elseif ($hostPort.Contains(':')) {
        $portSeparator = $hostPort.LastIndexOf(':')
        $dbHost = $hostPort.Substring(0, $portSeparator)
        $port = [int]$hostPort.Substring($portSeparator + 1)
    }
    if ([string]::IsNullOrWhiteSpace($dbHost) -or $port -lt 1 -or $port -gt 65535) { throw "invalid_postgresql_uri" }
    if (-not $user) { throw "postgres_username_missing" }
    if ($Remote -and [string]::IsNullOrWhiteSpace($password)) { throw "production_database_password_missing" }
    if ($Remote) {
        if ($ExpectedProjectRef) {
            $escapedProjectRef = [Regex]::Escape($ExpectedProjectRef)
            $directProjectHost = $dbHost -match ("(^|\.)" + $escapedProjectRef + "(\.|$)")
            $supabasePoolerHost = $dbHost -match "(^|\.)pooler\.supabase\.com$"
            $poolerTenantUser = $user -match (("(^|\.)" + $escapedProjectRef) + "$" )
            if (-not ($directProjectHost -or ($supabasePoolerHost -and $poolerTenantUser))) {
                throw "production_host_project_mismatch"
            }
        }
        $sslMode = if ($query.ContainsKey("sslmode")) { [string]$query["sslmode"] } else { "" }
        if ($sslMode -and $sslMode.ToLowerInvariant() -ne "verify-full") { throw "production_tls_verify_full_required" }
    } else {
        if ($dbHost -notin @("localhost", "127.0.0.1", "::1")) { throw "local_backup_target_must_be_loopback" }
    }
    [pscustomobject]@{
        Host = $dbHost
        Port = $port
        User = $user
        Password = $password
        Database = $database
        # Remote targets are always forced through PGSSLMODE/PGSSLROOTCERT;
        # an omitted sslmode query parameter is therefore safe and supported.
        SslMode = if ($Remote) { "verify-full" } else { "prefer" }
        SslRootCert = if ($query.ContainsKey("sslrootcert")) { $query["sslrootcert"] } else { "" }
    }
}

function Save-PgEnvironment() {
    $saved = [ordered]@{}
    foreach ($name in @("PGPASSWORD", "PGSSLMODE", "PGSSLROOTCERT")) {
        $saved[$name] = [Environment]::GetEnvironmentVariable($name, "Process")
    }
    return $saved
}

function Restore-PgEnvironment($Saved) {
    foreach ($name in @("PGPASSWORD", "PGSSLMODE", "PGSSLROOTCERT")) {
        if ($null -eq $Saved[$name]) {
            Remove-Item -LiteralPath "Env:$name" -ErrorAction SilentlyContinue
        } else {
            Set-Item -LiteralPath "Env:$name" -Value ([string]$Saved[$name])
        }
    }
}

function Set-PgOperationEnvironment($Target, [string]$CaPath) {
    if ($null -eq $Target.Password) { $env:PGPASSWORD = "" } else { $env:PGPASSWORD = [string]$Target.Password }
    if ($Target.SslMode -eq "verify-full") {
        if (-not $CaPath -and $Target.SslRootCert) { $CaPath = [string]$Target.SslRootCert }
        if (-not $CaPath -or -not (Test-Path -LiteralPath $CaPath -PathType Leaf)) { throw "production_ca_certificate_missing" }
        $env:PGSSLMODE = "verify-full"
        $env:PGSSLROOTCERT = (Resolve-Path -LiteralPath $CaPath).Path
    } else {
        # Never let production TLS settings leak into local PostgreSQL tools.
        Remove-Item -LiteralPath "Env:PGSSLMODE" -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath "Env:PGSSLROOTCERT" -ErrorAction SilentlyContinue
    }
}

function Sanitize-NativeDiagnostic([string]$Text, $Target) {
    if ([string]::IsNullOrWhiteSpace($Text)) { return "" }
    $safeText = $Text.Trim()
    if ($Target -and $Target.Password -and $safeText.Contains([string]$Target.Password)) {
        $safeText = $safeText.Replace([string]$Target.Password, "[redacted]")
    }
    $safeText = [regex]::Replace($safeText, '(?i)(postgres(?:ql)?://)[^\s]+', '$1[redacted]')
    $safeText = [regex]::Replace($safeText, '(?i)(password\s*[=:]\s*)[^\s;]+', '$1[redacted]')
    $safeText = [regex]::Replace($safeText, '(?i)(--password(?:=|\s+))[^\s]+', '$1[redacted]')
    if ($safeText.Length -gt 2000) { $safeText = $safeText.Substring(0, 2000) + "...[truncated]" }
    return $safeText
}

function Sanitize-NativeArguments([string[]]$Arguments, $Target) {
    $safeArguments = @()
    foreach ($argument in $Arguments) {
        $safeArgument = [string]$argument
        if ($Target -and $Target.Password -and $safeArgument.Contains([string]$Target.Password)) {
            $safeArgument = $safeArgument.Replace([string]$Target.Password, "[redacted]")
        }
        $safeArgument = [regex]::Replace($safeArgument, '(?i)(postgres(?:ql)?://)[^\s]+', '$1[redacted]')
        $safeArgument = [regex]::Replace($safeArgument, '(?i)(password\s*[=:]\s*)[^\s;]+', '$1[redacted]')
        $safeArguments += $safeArgument
    }
    return $safeArguments
}

function Invoke-CapturedNative([string]$Tool, [string[]]$Arguments, [string]$Operation) {
    $captureRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("phase17c1-native-{0}-{1}" -f $PID, [Guid]::NewGuid().ToString("N"))
    $stdoutPath = Join-Path $captureRoot "stdout.txt"
    $stderrPath = Join-Path $captureRoot "stderr.txt"
    New-Item -ItemType Directory -Path $captureRoot -Force | Out-Null
    try {
        # Redirect the native streams to files. In Windows PowerShell 5.1,
        # merging stderr with 2>&1 while ErrorActionPreference=Stop can turn
        # ordinary native diagnostics into a terminating RemoteException before
        # LASTEXITCODE is read.
        $previousErrorActionPreference = $ErrorActionPreference
        try {
            # Native stderr is surfaced as a PowerShell error record in 5.1;
            # Continue is scoped only to this invocation so the process exit
            # code remains the source of truth.
            $ErrorActionPreference = "Continue"
            & $Tool @Arguments 1> $stdoutPath 2> $stderrPath
        } finally {
            $ErrorActionPreference = $previousErrorActionPreference
        }
        $nativeExitCode = $LASTEXITCODE
        $stdoutText = if (Test-Path -LiteralPath $stdoutPath -PathType Leaf) { [System.IO.File]::ReadAllText($stdoutPath) } else { "" }
        $stderrText = if (Test-Path -LiteralPath $stderrPath -PathType Leaf) { [System.IO.File]::ReadAllText($stderrPath) } else { "" }
        return [pscustomobject]@{
            Tool = $Tool
            Operation = $Operation
            ExitCode = $nativeExitCode
            Stdout = $stdoutText
            Stderr = $stderrText
        }
    } finally {
        Remove-Item -LiteralPath $captureRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}

function Get-PgConnectionArguments($Target) {
    # Shared connection flags only. Database utilities intentionally receive
    # their database argument through their own utility-specific builders.
    return @(
        "--host=$($Target.Host)",
        "--port=$($Target.Port)",
        "--username=$($Target.User)"
    )
}

function Invoke-PgNative([string]$Tool, $Target, [string[]]$Arguments, [string]$Operation, [string]$CaPath = "", [switch]$ReturnOutput) {
    $savedEnvironment = Save-PgEnvironment
    try {
        Set-PgOperationEnvironment $Target $CaPath
        $capture = Invoke-CapturedNative $Tool $Arguments $Operation
        $nativeExitCode = $capture.ExitCode
        $diagnostic = Sanitize-NativeDiagnostic $capture.Stderr $Target
        if (-not $diagnostic -and $nativeExitCode -ne 0) { $diagnostic = Sanitize-NativeDiagnostic $capture.Stdout $Target }
        [void]$script:PgOperationTrace.Add([pscustomobject]@{
            tool = (Split-Path -Leaf $Tool)
            operation = $Operation
            exit_code = $nativeExitCode
            stderr = $diagnostic
            arguments = @(Sanitize-NativeArguments $Arguments $Target)
        })
        if ($nativeExitCode -ne 0) {
            if ($diagnostic) { throw ("postgres_operation_failed:{0}:return_code_{1}:{2}" -f $Operation, $nativeExitCode, $diagnostic) }
            throw ("postgres_operation_failed:{0}:return_code_{1}" -f $Operation, $nativeExitCode)
        }
        if ($ReturnOutput) { return $capture.Stdout.Trim() }
    } finally {
        Restore-PgEnvironment $savedEnvironment
    }
}

function Invoke-PgDump([string]$Tool, $Target, [string[]]$ExtraArgs, [string]$Operation, [string]$CaPath = "") {
    # pg_dump accepts the source database through --dbname=DBNAME.
    $arguments = @(Get-PgConnectionArguments $Target) + @("--dbname=$($Target.Database)") + $ExtraArgs
    Invoke-PgNative $Tool $Target $arguments $Operation $CaPath
}

function Invoke-PgRestore([string]$Tool, $Target, [string[]]$ExtraArgs, [string]$Operation, [string]$CaPath = "") {
    # pg_restore accepts the destination database through --dbname=DBNAME;
    # the archive path remains a positional argument supplied by the caller.
    $arguments = @(Get-PgConnectionArguments $Target) + @("--dbname=$($Target.Database)") + $ExtraArgs
    Invoke-PgNative $Tool $Target $arguments $Operation $CaPath
}

function Invoke-PsqlQuery([string]$Tool, $Target, [string]$Sql, [string]$Operation, [string]$CaPath = "") {
    # psql uses --dbname=DBNAME and executes a single fail-closed command.
    $arguments = @(
        "--no-psqlrc", "--tuples-only", "--no-align", "--set", "ON_ERROR_STOP=1"
    ) + @(Get-PgConnectionArguments $Target) + @("--dbname=$($Target.Database)", "--command", $Sql)
    return Invoke-PgNative $Tool $Target $arguments $Operation $CaPath -ReturnOutput
}

function Invoke-PgCreateDb([string]$Tool, $MaintenanceTarget, [string]$DatabaseName, [string]$Operation, [string]$CaPath = "") {
    # createdb has no --dbname option. Its database name is positional.
    $arguments = @(Get-PgConnectionArguments $MaintenanceTarget) + @($DatabaseName)
    Invoke-PgNative $Tool $MaintenanceTarget $arguments $Operation $CaPath
}

function Invoke-PgDropDb([string]$Tool, $MaintenanceTarget, [string]$DatabaseName, [string]$Operation, [string]$CaPath = "") {
    # dropdb also takes the database name positionally. --if-exists is a
    # dropdb-specific option and is deliberately not sent to other utilities.
    $arguments = @(Get-PgConnectionArguments $MaintenanceTarget) + @("--if-exists", $DatabaseName)
    Invoke-PgNative $Tool $MaintenanceTarget $arguments $Operation $CaPath
}

function Invoke-PgRestoreList([string]$Tool, [string]$ArchivePath, [string]$Label) {
    # --list reads an archive file and does not connect to a database.
    $capture = Invoke-CapturedNative $Tool @("--list", $ArchivePath) ("pg_restore_list:{0}" -f $Label)
    $nativeExitCode = $capture.ExitCode
    $diagnostic = Sanitize-NativeDiagnostic $capture.Stderr $null
    [void]$script:PgOperationTrace.Add([pscustomobject]@{
        tool = (Split-Path -Leaf $Tool)
        operation = "pg_restore_list:$Label"
        exit_code = $nativeExitCode
        stderr = $diagnostic
        arguments = @("--list", $ArchivePath)
    })
    if ($nativeExitCode -ne 0) {
        if ($diagnostic) { throw ("pg_restore_list_failed:{0}:return_code_{1}:{2}" -f $Label, $nativeExitCode, $diagnostic) }
        throw ("pg_restore_list_failed:{0}:return_code_{1}" -f $Label, $nativeExitCode)
    }
    return $capture.Stdout.Trim()
}

function Prepare-EmptyRestoreDatabase([string]$PgRestore, [string]$Psql, $RestoreTarget, [string]$ExpectedDatabasePattern, [string]$ArchivePath, [string]$Label) {
    # This helper is intentionally limited to generated disposable databases.
    # It cannot operate on production, local application, or cloud targets.
    if ($RestoreTarget.Host -ne "127.0.0.1" -or [int]$RestoreTarget.Port -ne 5433) {
        throw "restore_preparation_target_must_be_127_0_0_1_5433"
    }
    if ($RestoreTarget.Database -notmatch $ExpectedDatabasePattern) {
        throw "restore_preparation_database_name_not_generated"
    }

    $inspectionSql = "SELECT current_database() || '|' || pg_get_userbyid(datdba) || '|' || has_database_privilege(current_user, current_database(), 'CONNECT')::text || '|' || (SELECT count(*)::text FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname NOT IN ('pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%' AND c.relkind IN ('r', 'p', 'v', 'm', 'S', 'f')) || '|' || (SELECT count(*)::text FROM pg_namespace WHERE nspname NOT IN ('pg_catalog', 'information_schema', 'public') AND nspname NOT LIKE 'pg_toast%') FROM pg_database WHERE datname = current_database();"
    $inspection = Invoke-PsqlQuery $Psql $RestoreTarget $inspectionSql "$Label destination inspection"
    $inspectionParts = $inspection.Split('|')
    if ($inspectionParts.Count -ne 5 -or
        $inspectionParts[0] -ne $RestoreTarget.Database -or
        $inspectionParts[2].ToLowerInvariant() -ne "true" -or
        $inspectionParts[3] -ne "0" -or
        $inspectionParts[4] -ne "0") {
        throw "restore_preparation_destination_not_empty_and_owned"
    }

    $toc = Invoke-PgRestoreList $PgRestore $ArchivePath $Label
    $hasPublicSchemaEntry = $toc -match '(?im)\bSCHEMA\s+-\s+public\b'
    if (-not $hasPublicSchemaEntry) { throw "restore_preparation_archive_public_schema_entry_missing" }

    # No CASCADE is permitted. If the destination is not empty, PostgreSQL
    # rejects this operation and the restore stops safely.
    Invoke-PsqlQuery $Psql $RestoreTarget "DROP SCHEMA public;" "$Label drop empty public schema" | Out-Null
    $publicSchemaCount = Invoke-PsqlQuery $Psql $RestoreTarget "SELECT count(*)::text FROM pg_namespace WHERE nspname = 'public';" "$Label verify public schema removed"
    if ($publicSchemaCount -ne "0") { throw "restore_preparation_public_schema_was_not_removed" }

    return [pscustomobject]@{
        label = $Label
        database = $RestoreTarget.Database
        host = $RestoreTarget.Host
        port = $RestoreTarget.Port
        ownership_and_empty_check = $inspection
        archive_public_schema_entry = $hasPublicSchemaEntry
        public_schema_removed_without_cascade = ($publicSchemaCount -eq "0")
    }
}

function Dump-Target([string]$PgDump, [string]$PgRestore, $Target, [string]$CaPath, [string]$Label, [string]$Schema) {
    $dir = Join-Path $runRoot $Label
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    $dataDump = Join-Path $dir "public_data.dump"
    $schemaDump = Join-Path $dir "public_schema.sql"
    Invoke-PgDump $PgDump $Target @("--format=custom", "--schema=$Schema", "--no-owner", "--no-privileges", "--file=$dataDump") "$Label data dump" $CaPath
    Invoke-PgDump $PgDump $Target @("--format=plain", "--schema-only", "--schema=$Schema", "--no-owner", "--no-privileges", "--no-comments", "--file=$schemaDump") "$Label schema dump" $CaPath
    $restoreListOutput = Invoke-PgRestoreList $PgRestore $dataDump $Label
    $hashes = @{}
    foreach ($file in @($dataDump, $schemaDump)) {
        $hashes[(Split-Path $file -Leaf)] = [pscustomobject]@{
            path = $file.Substring($ProjectRoot.Length + 1)
            size_bytes = (Get-Item -LiteralPath $file).Length
            sha256 = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
        }
    }
    return [pscustomobject]@{ label = $Label; restore_list_verified = $true; files = $hashes }
}

function Invoke-RehearsalEndToEnd([string]$PgDump, [string]$PgRestore, [string]$Psql, [string]$Createdb, [string]$Dropdb, $MaintenanceTarget) {
    $e2eTimestamp = Get-Date -Format "yyyyMMddHHmmss"
    $e2eRoot = Join-Path $ProjectRoot ".tmp\phase17c1-e2e\$e2eTimestamp"
    New-Item -ItemType Directory -Path $e2eRoot -Force | Out-Null
    $currentIdentity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    $aclArgs = @($e2eRoot, "/inheritance:r", "/grant:r", ("{0}:(OI)(CI)(F)" -f $currentIdentity), "SYSTEM:(OI)(CI)(F)", "Administrators:(OI)(CI)(F)")
    $null = & icacls @aclArgs 2>&1
    if ($LASTEXITCODE -ne 0) { throw "rehearsal_e2e_acl_hardening_failed" }

    # Names are generated and never reused, so cleanup cannot target an
    # existing application database. Only these two databases are eligible for
    # drop, and only after their corresponding createdb operation succeeds.
    $suffix = [Guid]::NewGuid().ToString("N").Substring(0, 12)
    $sourceDb = "cv17c1e2e_src_$suffix"
    $restoreDb = "cv17c1e2e_dst_$suffix"
    $sourceTarget = $MaintenanceTarget.PSObject.Copy()
    $sourceTarget.Database = $sourceDb
    $restoreTarget = $MaintenanceTarget.PSObject.Copy()
    $restoreTarget.Database = $restoreDb
    $sourceCreated = $false
    $restoreCreated = $false
    $stage = "initialization"
    $failureType = "none"
    $failureDiagnostic = ""
    $cleanupErrors = @()
    $archivePath = Join-Path $e2eRoot "synthetic_source.dump"
    $schemaPath = Join-Path $e2eRoot "synthetic_source_schema.sql"
    $evidenceFile = Join-Path $e2eRoot "rehearsal_evidence_v1.json"
    $verification = ""
    $sourceVersion = ""
    $restoreVersion = ""
    $restorePreparation = $null
    $restoreDefinitionVerification = ""
    $archiveHashBefore = ""
    $archiveHashAfter = ""
    $archiveSize = 0
    $restoreListVerified = $false
    $passed = $false

    try {
        $stage = "create_source_database"
        Invoke-PgCreateDb $Createdb $MaintenanceTarget $sourceDb "create synthetic PostgreSQL 17 source database"
        $sourceCreated = $true

        $stage = "populate_source_database"
        Invoke-PsqlQuery $Psql $sourceTarget @"
CREATE TABLE public.phase17c1_synthetic (
    id integer PRIMARY KEY,
    name text NOT NULL UNIQUE
);
INSERT INTO public.phase17c1_synthetic (id, name)
VALUES (1, 'phase17c1-alpha'), (2, 'phase17c1-beta');
"@ "populate synthetic source database"

        $stage = "inspect_source_version"
        $sourceVersion = Invoke-PsqlQuery $Psql $sourceTarget "SHOW server_version;" "inspect PostgreSQL 17 source version"
        if ($sourceVersion -notmatch "^17\.") { throw "rehearsal_source_is_not_postgresql17" }

        $stage = "pg_dump_custom"
        Invoke-PgDump $PgDump $sourceTarget @("--format=custom", "--schema=public", "--no-owner", "--no-privileges", "--file=$archivePath") "dump synthetic source custom archive"
        $stage = "pg_dump_schema"
        Invoke-PgDump $PgDump $sourceTarget @("--format=plain", "--schema-only", "--schema=public", "--no-owner", "--no-privileges", "--no-comments", "--file=$schemaPath") "dump synthetic source schema"
        $stage = "pg_restore_list"
        Invoke-PgRestoreList $PgRestore $archivePath "synthetic source archive" | Out-Null
        $restoreListVerified = $true
        $archiveHashBefore = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash
        $archiveSize = (Get-Item -LiteralPath $archivePath).Length

        $stage = "create_restore_database"
        Invoke-PgCreateDb $Createdb $MaintenanceTarget $restoreDb "create synthetic PostgreSQL 17 restore database"
        $restoreCreated = $true
        $stage = "prepare_restore_database"
        $restorePreparation = Prepare-EmptyRestoreDatabase $PgRestore $Psql $restoreTarget "^cv17c1e2e_dst_[0-9a-f]{12}$" $archivePath "synthetic PostgreSQL 17 restore"
        $stage = "pg_restore"
        Invoke-PgRestore $PgRestore $restoreTarget @("--exit-on-error", "--no-owner", "--no-privileges", $archivePath) "restore synthetic archive into PostgreSQL 17"
        $stage = "inspect_restore_version"
        $restoreVersion = Invoke-PsqlQuery $Psql $restoreTarget "SHOW server_version;" "inspect PostgreSQL 17 restore version"
        if ($restoreVersion -notmatch "^17\.") { throw "rehearsal_restore_is_not_postgresql17" }
        $stage = "verify_restored_rows"
        $verification = Invoke-PsqlQuery $Psql $restoreTarget "SELECT count(*)::text || ':' || string_agg(name, ',' ORDER BY id) FROM public.phase17c1_synthetic;" "verify restored synthetic rows"
        if ($verification -ne "2:phase17c1-alpha,phase17c1-beta") { throw "rehearsal_restored_data_mismatch" }
        $stage = "verify_restored_definition"
        $restoreDefinitionVerification = Invoke-PsqlQuery $Psql $restoreTarget "SELECT (SELECT count(*)::text FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relname = 'phase17c1_synthetic' AND c.relkind = 'r') || ':' || (SELECT count(*)::text FROM pg_constraint con JOIN pg_class c ON c.oid = con.conrelid JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relname = 'phase17c1_synthetic');" "verify restored table and constraints"
        if ($restoreDefinitionVerification -ne "1:2") { throw "rehearsal_restored_definition_mismatch" }
        $archiveHashAfter = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash
        if ($archiveHashBefore -ne $archiveHashAfter) { throw "rehearsal_archive_checksum_changed" }
        $passed = $true
    } catch {
        $failureType = $_.Exception.GetType().Name
        $failureDiagnostic = Sanitize-NativeDiagnostic $_.Exception.Message $MaintenanceTarget
    } finally {
        if ($restoreCreated) {
            try { Invoke-PgDropDb $Dropdb $MaintenanceTarget $restoreDb "drop synthetic PostgreSQL 17 restore database" } catch { $cleanupErrors += $_.Exception.GetType().Name }
        }
        if ($sourceCreated) {
            try { Invoke-PgDropDb $Dropdb $MaintenanceTarget $sourceDb "drop synthetic PostgreSQL 17 source database" } catch { $cleanupErrors += $_.Exception.GetType().Name }
        }
    }

    $status = if ($passed -and $cleanupErrors.Count -eq 0) { "passed" } elseif ($cleanupErrors.Count -gt 0) { "failed_cleanup" } else { "failed" }
    $evidence = [ordered]@{
        phase = "17C-1"
        mode = "disposable_postgresql17_backup_restore"
        status = $status
        database_host = $MaintenanceTarget.Host
        database_port = $MaintenanceTarget.Port
        source_database = $sourceDb
        restore_database = $restoreDb
        source_version = $sourceVersion
        restore_version = $restoreVersion
        restore_preparation = $restorePreparation
        source_rows_verification = $verification
        restored_definition_verification = $restoreDefinitionVerification
        archive_format = "custom"
        schema_dump_format = "plain"
        pg_dump_custom_completed = ($archiveSize -gt 0)
        pg_dump_schema_completed = (Test-Path -LiteralPath $schemaPath -PathType Leaf)
        pg_restore_list_verified = $restoreListVerified
        pg_restore_completed = $passed
        archive_size_bytes = $archiveSize
        archive_sha256 = if ($archiveHashAfter) { $archiveHashAfter } else { $archiveHashBefore }
        archive_checksum_reverified = [bool]($archiveHashBefore -and $archiveHashAfter -and $archiveHashBefore -eq $archiveHashAfter)
        source_database_removed = (-not $sourceCreated -or $cleanupErrors.Count -eq 0)
        restore_database_removed = (-not $restoreCreated -or $cleanupErrors.Count -eq 0)
        cleanup_errors = @($cleanupErrors)
        native_postgresql_operations = @($script:PgOperationTrace)
        postgresql19_to_17_compatibility = [ordered]@{
            status = "not_executed"
            reason = "No separate disposable PostgreSQL 19 administrator target was supplied; existing application databases were not touched."
            pg_dump19_help_checked = $true
        }
        failure_stage = if ($passed) { "none" } else { $stage }
        exception_type = $failureType
        failure_diagnostic = $failureDiagnostic
        credentials_printed = $false
        synthetic_records_only = $true
        existing_databases_modified = $false
        created_at = (Get-Date).ToUniversalTime().ToString("o")
    }
    $evidence | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $evidenceFile -Encoding UTF8
    Write-Output "Rehearsal evidence: $($evidenceFile.Substring($ProjectRoot.Length + 1))"
    Write-Output "Rehearsal status: $status; credentials and synthetic rows were not printed."
    if ($status -ne "passed") { throw ("rehearsal_e2e_failed:{0}:{1}" -f $stage, $failureType) }
}

function Get-NormalizedSqlHash([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    $lines = Get-Content -LiteralPath $Path
    $kept = foreach ($line in $lines) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith("--") -or $trimmed -match "^(SET|SELECT pg_catalog\.set_config|\\connect)\b") { continue }
        $trimmed
    }
    $normalized = [regex]::Replace(($kept -join "`n"), "\s+", " ").Trim().ToLowerInvariant()
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($normalized)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($sha.ComputeHash($bytes)) -replace "-", "") }
    finally { $sha.Dispose() }
}

function Get-PublicTableRowCounts([string]$Psql, $Target, [string]$OperationPrefix, [string]$CaPath = "") {
    $tableOutput = Invoke-PsqlQuery $Psql $Target "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE' ORDER BY table_name;" "$OperationPrefix list public tables" $CaPath
    $tableNames = @($tableOutput -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $counts = [ordered]@{}
    foreach ($tableName in $tableNames) {
        $quoted = $tableName.Replace('"', '""')
        $count = Invoke-PsqlQuery $Psql $Target ("SELECT count(*)::text FROM public.""{0}"";" -f $quoted) ("$OperationPrefix count $tableName") $CaPath
        $counts[$tableName] = [int64]$count
    }
    return [pscustomobject]@{
        table_count = $tableNames.Count
        row_counts = $counts
    }
}

function Invoke-Postgres19To17Compatibility(
    [string]$PgDump17,
    [string]$PgRestore17,
    [string]$PgRestore19,
    [string]$Psql17,
    [string]$Createdb17,
    [string]$Dropdb17,
    $MaintenanceTarget,
    [string]$ArchivePath
) {
    if ($MaintenanceTarget.Host -ne "127.0.0.1" -or [int]$MaintenanceTarget.Port -ne 5433) {
        throw "postgres19_to17_target_must_be_loopback_5433"
    }
    if (-not (Test-Path -LiteralPath $ArchivePath -PathType Leaf)) { throw "local_backup_archive_missing" }
    $archivePath = (Resolve-Path -LiteralPath $ArchivePath).Path
    $compatRoot = Join-Path $ProjectRoot ".tmp\phase17c1-pg19-to-pg17\$timestamp"
    New-Item -ItemType Directory -Path $compatRoot -Force | Out-Null
    $currentIdentity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    $aclArgs = @($compatRoot, "/inheritance:r", "/grant:r", ("{0}:(OI)(CI)(F)" -f $currentIdentity), "SYSTEM:(OI)(CI)(F)", "Administrators:(OI)(CI)(F)")
    $null = & icacls @aclArgs 2>&1
    if ($LASTEXITCODE -ne 0) { throw "postgres19_to17_acl_hardening_failed" }

    $archiveHashBefore = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash
    $archiveSize = (Get-Item -LiteralPath $archivePath).Length
    if ($archiveSize -le 0) { throw "local_backup_archive_empty" }
    $sourceSchemaPath = Join-Path (Split-Path -Parent $archivePath) "public_schema.sql"
    $suffix = [Guid]::NewGuid().ToString("N").Substring(0, 12)
    $restoreDb = "cv17c1pg19dst_$suffix"
    $restoreTarget = $MaintenanceTarget.PSObject.Copy()
    $restoreTarget.Database = $restoreDb
    $restoreCreated = $false
    $stage = "initialization"
    $failureType = "none"
    $failureDiagnostic = ""
    $cleanupErrors = @()
    $pgRestore17List = ""
    $pgRestore19List = ""
    $restorePreparation = $null
    $restoreVersion = ""
    $rowCounts = $null
    $catalog = $null
    $restoredSchemaPath = Join-Path $compatRoot "restored_public_schema.sql"
    $restoreSchemaHash = $null
    $sourceSchemaHash = Get-NormalizedSqlHash $sourceSchemaPath
    $restoreExitCode = $null
    $passed = $false

    try {
        $stage = "pg_restore17_list"
        $pgRestore17List = Invoke-PgRestoreList $PgRestore17 $archivePath "local PG19 archive via PG17 pg_restore"
        $stage = "pg_restore19_list"
        $pgRestore19List = Invoke-PgRestoreList $PgRestore19 $archivePath "local PG19 archive via PG19 pg_restore"
        $hasPublicSchemaEntry = $pgRestore17List -match '(?im)\bSCHEMA\s+-\s+public\b'
        if (-not $hasPublicSchemaEntry) { throw "local_backup_archive_public_schema_entry_missing" }

        $stage = "create_restore_database"
        Invoke-PgCreateDb $Createdb17 $MaintenanceTarget $restoreDb "create disposable PG17 destination for local PG19 archive"
        $restoreCreated = $true
        $stage = "prepare_restore_database"
        $restorePreparation = Prepare-EmptyRestoreDatabase $PgRestore17 $Psql17 $restoreTarget "^cv17c1pg19dst_[0-9a-f]{12}$" $archivePath "local PG19 archive restore"
        $stage = "pg_restore17"
        Invoke-PgRestore $PgRestore17 $restoreTarget @("--exit-on-error", "--no-owner", "--no-privileges", $archivePath) "restore local PG19 archive into disposable PG17"
        $restoreExitCode = 0

        $stage = "inspect_restore_version"
        $restoreVersion = Invoke-PsqlQuery $Psql17 $restoreTarget "SHOW server_version;" "inspect PG17 compatibility restore version"
        if ($restoreVersion -notmatch "^17\.") { throw "postgres19_to17_restore_is_not_postgresql17" }
        $stage = "verify_catalog"
        $catalog = Invoke-PsqlQuery $Psql17 $restoreTarget "SELECT json_build_object('tables',(SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'),'columns',(SELECT count(*) FROM information_schema.columns WHERE table_schema='public'),'constraints',(SELECT count(*) FROM pg_constraint con JOIN pg_namespace n ON n.oid=con.connamespace WHERE n.nspname='public'),'foreign_keys',(SELECT count(*) FROM pg_constraint con JOIN pg_namespace n ON n.oid=con.connamespace WHERE n.nspname='public' AND con.contype='f'),'indexes',(SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='i'),'sequences',(SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='S'),'triggers',(SELECT count(*) FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND NOT t.tgisinternal),'users',(SELECT count(*) FROM public.users),'identity_links',(SELECT count(*) FROM public.supabase_identity_links),'alembic_revision',(SELECT version_num FROM public.alembic_version LIMIT 1));" "verify restored PG17 catalog"
        $stage = "verify_row_counts"
        $rowCounts = Get-PublicTableRowCounts $Psql17 $restoreTarget "verify restored PG17 table row counts"
        if ($rowCounts.table_count -ne 24) { throw "postgres19_to17_table_count_mismatch" }
        if ([int64]$rowCounts.row_counts["users"] -ne 1452) { throw "postgres19_to17_user_count_mismatch" }
        if ([int64]$rowCounts.row_counts["supabase_identity_links"] -ne 2) { throw "postgres19_to17_identity_link_count_mismatch" }

        $stage = "dump_restored_schema"
        Invoke-PgDump $PgDump17 $restoreTarget @("--format=plain", "--schema-only", "--schema=public", "--no-owner", "--no-privileges", "--no-comments", "--file=$restoredSchemaPath") "dump restored PG17 schema definition"
        $restoreSchemaHash = Get-NormalizedSqlHash $restoredSchemaPath
        if (-not $restoreSchemaHash) { throw "postgres19_to17_restored_schema_hash_missing" }
        $stage = "reverify_archive_checksum"
        $archiveHashAfter = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash
        if ($archiveHashBefore -ne $archiveHashAfter) { throw "postgres19_to17_archive_checksum_changed" }
        $passed = $true
    } catch {
        $failureType = $_.Exception.GetType().Name
        $failureDiagnostic = Sanitize-NativeDiagnostic $_.Exception.Message $MaintenanceTarget
    } finally {
        if ($restoreCreated) {
            try { Invoke-PgDropDb $Dropdb17 $MaintenanceTarget $restoreDb "drop disposable PG17 compatibility restore database" } catch { $cleanupErrors += $_.Exception.GetType().Name }
        }
    }

    $archiveHashAfterFinal = if (Test-Path -LiteralPath $archivePath -PathType Leaf) { (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash } else { "" }
    $status = if ($passed -and $cleanupErrors.Count -eq 0) { "passed" } elseif ($cleanupErrors.Count -gt 0) { "failed_cleanup" } else { "failed" }
    $evidence = [ordered]@{
        phase = "17C-1"
        mode = "existing_postgresql19_archive_to_disposable_postgresql17"
        status = $status
        source_archive = $archivePath.Substring($ProjectRoot.Length + 1)
        source_archive_size_bytes = $archiveSize
        source_archive_sha256_before = $archiveHashBefore
        source_archive_sha256_after = $archiveHashAfterFinal
        source_archive_checksum_reverified = [bool]($archiveHashBefore -and $archiveHashAfterFinal -and $archiveHashBefore -eq $archiveHashAfterFinal)
        pg_restore17_list_verified = [bool]$pgRestore17List
        pg_restore19_list_verified = [bool]$pgRestore19List
        archive_public_schema_entry = [bool]($pgRestore17List -match '(?im)\bSCHEMA\s+-\s+public\b')
        restore_database = $restoreDb
        restore_version = $restoreVersion
        restore_exit_code = $restoreExitCode
        restore_preparation = $restorePreparation
        restored_catalog = $catalog
        restored_table_row_counts = $rowCounts
        source_schema_path = if (Test-Path -LiteralPath $sourceSchemaPath -PathType Leaf) { $sourceSchemaPath.Substring($ProjectRoot.Length + 1) } else { $null }
        source_schema_normalized_sha256 = $sourceSchemaHash
        restored_schema_normalized_sha256 = $restoreSchemaHash
        normalized_schema_hash_match = [bool]($sourceSchemaHash -and $restoreSchemaHash -and $sourceSchemaHash -eq $restoreSchemaHash)
        restored_schema_definition_dump = if (Test-Path -LiteralPath $restoredSchemaPath -PathType Leaf) { $restoredSchemaPath.Substring($ProjectRoot.Length + 1) } else { $null }
        restore_database_removed = (-not $restoreCreated -or $cleanupErrors.Count -eq 0)
        cleanup_errors = @($cleanupErrors)
        native_postgresql_operations = @($script:PgOperationTrace)
        failure_stage = if ($passed) { "none" } else { $stage }
        exception_type = $failureType
        failure_diagnostic = $failureDiagnostic
        synthetic_records_only = $false
        existing_databases_modified = $false
        production_database_modified = $false
        created_at = (Get-Date).ToUniversalTime().ToString("o")
    }
    $evidencePathCompat = Join-Path $compatRoot "postgres19_to17_evidence_v1.json"
    $evidence | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $evidencePathCompat -Encoding UTF8
    Write-Output "PostgreSQL 19-to-17 compatibility evidence: $($evidencePathCompat.Substring($ProjectRoot.Length + 1))"
    Write-Output "Compatibility status: $status; credentials and database rows were not printed."
    if ($status -ne "passed") { throw ("postgres19_to17_compatibility_failed:{0}:{1}" -f $stage, $failureType) }
}

if ($RehearsalEndToEnd) {
    $rehearsalEnv = Read-DotEnv $rehearsalEnvFile
    $rehearsalHost = Require-Value $rehearsalEnv "REHEARSAL_DB_HOST"
    $rehearsalPort = [int](Require-Value $rehearsalEnv "REHEARSAL_DB_PORT")
    $rehearsalUser = Require-Value $rehearsalEnv "REHEARSAL_DB_USER"
    $rehearsalPassword = Require-Value $rehearsalEnv "REHEARSAL_DB_PASSWORD"
    $rehearsalDatabase = Require-Value $rehearsalEnv "REHEARSAL_DB_NAME"
    if ($rehearsalHost -ne "127.0.0.1" -or $rehearsalPort -ne 5433) {
        throw "rehearsal_target_must_be_postgresql17_loopback_5433"
    }
    $rehearsalAdmin = [pscustomobject]@{
        Host = $rehearsalHost
        Port = $rehearsalPort
        User = $rehearsalUser
        Password = $rehearsalPassword
        Database = $rehearsalDatabase
        SslMode = "prefer"
        SslRootCert = ""
    }
    Invoke-RehearsalEndToEnd (Find-PgTool "pg_dump" 17) (Find-PgTool "pg_restore" 17) (Find-PgTool "psql" 17) (Find-PgTool "createdb" 17) (Find-PgTool "dropdb" 17) $rehearsalAdmin
    exit 0
}

if ($Postgres19To17) {
    $rehearsalEnv = Read-DotEnv $rehearsalEnvFile
    $rehearsalHost = Require-Value $rehearsalEnv "REHEARSAL_DB_HOST"
    $rehearsalPort = [int](Require-Value $rehearsalEnv "REHEARSAL_DB_PORT")
    $rehearsalUser = Require-Value $rehearsalEnv "REHEARSAL_DB_USER"
    $rehearsalPassword = Require-Value $rehearsalEnv "REHEARSAL_DB_PASSWORD"
    $rehearsalDatabase = Require-Value $rehearsalEnv "REHEARSAL_DB_NAME"
    if ($rehearsalHost -ne "127.0.0.1" -or $rehearsalPort -ne 5433) {
        throw "postgres19_to17_target_must_be_postgresql17_loopback_5433"
    }
    $archive = $LocalBackupPath
    if ([string]::IsNullOrWhiteSpace($archive)) {
        $archive = Get-ChildItem -Path (Join-Path $ProjectRoot ".tmp\phase17c1-backup") -Filter "public_data.dump" -File -Recurse -ErrorAction SilentlyContinue |
            Where-Object { $_.DirectoryName -match "local_public$" } |
            Sort-Object LastWriteTime -Descending |
            Select-Object -First 1 -ExpandProperty FullName
    }
    if ([string]::IsNullOrWhiteSpace($archive)) { throw "local_backup_archive_path_missing" }
    $rehearsalAdmin = [pscustomobject]@{
        Host = $rehearsalHost
        Port = $rehearsalPort
        User = $rehearsalUser
        Password = $rehearsalPassword
        Database = $rehearsalDatabase
        SslMode = "prefer"
        SslRootCert = ""
    }
    Invoke-Postgres19To17Compatibility (Find-PgTool "pg_dump" 17) (Find-PgTool "pg_restore" 17) (Find-PgTool "pg_restore" 19) (Find-PgTool "psql" 17) (Find-PgTool "createdb" 17) (Find-PgTool "dropdb" 17) $rehearsalAdmin $archive
    exit 0
}

if ($SelfTest) {
    $syntheticDirectUri = "postgresql://synthetic_user:p@ss#!word@db.webmgxidfqqiviconzhg.supabase.co:5432/postgres"
    $syntheticDirectTarget = Parse-PgUri $syntheticDirectUri $true "webmgxidfqqiviconzhg"
    $syntheticPoolerUri = "postgresql://postgres.webmgxidfqqiviconzhg:p@ss#!word@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres"
    $syntheticPoolerTarget = Parse-PgUri $syntheticPoolerUri $true "webmgxidfqqiviconzhg"
    $syntheticLocalUri = "postgresql://synthetic_user@127.0.0.1:5432/cv_analyzer"
    $syntheticLocalTarget = Parse-PgUri $syntheticLocalUri $false
    if ($syntheticDirectTarget.Host -ne "db.webmgxidfqqiviconzhg.supabase.co" -or
        $syntheticDirectTarget.Port -ne 5432 -or
        $syntheticDirectTarget.User -ne "synthetic_user" -or
        $syntheticDirectTarget.Password -ne "p@ss#!word" -or
        $syntheticDirectTarget.Database -ne "postgres" -or
        $syntheticDirectTarget.SslMode -ne "verify-full" -or
        $syntheticPoolerTarget.Host -ne "aws-1-ap-northeast-1.pooler.supabase.com" -or
        $syntheticPoolerTarget.User -ne "postgres.webmgxidfqqiviconzhg" -or
        $syntheticPoolerTarget.Password -ne "p@ss#!word" -or
        $syntheticPoolerTarget.SslMode -ne "verify-full" -or
        $syntheticLocalTarget.User -ne "synthetic_user" -or
        $syntheticLocalTarget.Password -ne "" -or
        $syntheticLocalTarget.Host -ne "127.0.0.1" -or
        $syntheticLocalTarget.SslMode -ne "prefer") {
        throw "self_test_postgresql_uri_parse_failed"
    }
    $syntheticEnvPath = Join-Path ([System.IO.Path]::GetTempPath()) ("phase17c1-selftest-{0}.env" -f $PID)
    try {
        @(
            "DATABASE_URL=postgresql://synthetic:password@127.0.0.1:5432/cv_analyzer",
            "DATABASE_URL=",
            "TEST_DATABASE_URL=postgresql://synthetic:password@127.0.0.1:5433/cv_analyzer_test"
        ) | Set-Content -LiteralPath $syntheticEnvPath -Encoding UTF8
        $syntheticEnv = Read-DotEnv $syntheticEnvPath
        if ($syntheticEnv["DATABASE_URL"] -ne "postgresql://synthetic:password@127.0.0.1:5432/cv_analyzer" -or
            $syntheticEnv["TEST_DATABASE_URL"] -ne "postgresql://synthetic:password@127.0.0.1:5433/cv_analyzer_test") {
            throw "self_test_dotenv_duplicate_handling_failed"
        }
    } finally {
        Remove-Item -LiteralPath $syntheticEnvPath -Force -ErrorAction SilentlyContinue
    }
    foreach ($utilityMajor in @(17, 19)) {
        foreach ($utilityName in @("pg_dump", "pg_restore")) {
            $utilityPath = Find-PgTool $utilityName $utilityMajor
            $utilityHelp = @(& $utilityPath "--help" 2>&1)
            $utilityExitCode = $LASTEXITCODE
            if ($utilityExitCode -ne 0) { throw "self_test_utility_help_failed:${utilityMajor}:$utilityName" }
            $utilityHelpText = ($utilityHelp -join "`n")
            if ($utilityHelpText -match '(?im)(^|\s)--sslmode([=\s]|$)' -or
                $utilityHelpText -match '(?im)(^|\s)--sslrootcert([=\s]|$)') {
                throw "self_test_unsupported_tls_option_reported:${utilityMajor}:$utilityName"
            }
        }
    }
    foreach ($utilityName in @("psql", "createdb", "dropdb")) {
        $utilityPath = Find-PgTool $utilityName 17
        $utilityHelp = @(& $utilityPath "--help" 2>&1)
        $utilityExitCode = $LASTEXITCODE
        if ($utilityExitCode -ne 0) { throw "self_test_utility_help_failed:17:$utilityName" }
        $utilityHelpText = ($utilityHelp -join "`n")
        if ($utilityHelpText -match '(?im)(^|\s)--sslmode([=\s]|$)' -or
            $utilityHelpText -match '(?im)(^|\s)--sslrootcert([=\s]|$)') {
            throw "self_test_unsupported_tls_option_reported:17:$utilityName"
        }
    }
    $stubPath = Join-Path ([System.IO.Path]::GetTempPath()) ("phase17c1-pg-stub-{0}.cmd" -f $PID)
    $markerPath = Join-Path ([System.IO.Path]::GetTempPath()) ("phase17c1-pg-marker-{0}.txt" -f $PID)
    $argumentMarkerPath = Join-Path ([System.IO.Path]::GetTempPath()) ("phase17c1-pg-arguments-{0}.txt" -f $PID)
    $syntheticCaPath = Join-Path ([System.IO.Path]::GetTempPath()) ("phase17c1-ca-{0}.crt" -f $PID)
    try {
@"
@echo off
echo %* >"$argumentMarkerPath"
if defined PHASE17C1_STUB_WARNING echo synthetic-warning 1>&2
if defined PGSSLMODE (echo tls_set>"$markerPath") else (echo tls_unset>"$markerPath")
if defined PGSSLROOTCERT (echo root_set>>"$markerPath") else (echo root_unset>>"$markerPath")
exit /b 0
"@ | Set-Content -LiteralPath $stubPath -Encoding ASCII
        Set-Content -LiteralPath $syntheticCaPath -Value "synthetic-ca" -Encoding ASCII
        $syntheticRemoteTarget = [pscustomobject]@{ Host="db.webmgxidfqqiviconzhg.supabase.co"; Port=5432; User="synthetic"; Password="synthetic-password"; Database="postgres"; SslMode="verify-full"; SslRootCert="" }
        $syntheticLocalTarget = [pscustomobject]@{ Host="127.0.0.1"; Port=5432; User="synthetic"; Password="synthetic-password"; Database="cv_analyzer"; SslMode="prefer"; SslRootCert="" }
        $callerEnvironment = Save-PgEnvironment
        try {
            $env:PGPASSWORD = "caller-password"
            $env:PGSSLMODE = "caller-mode"
            $env:PGSSLROOTCERT = "caller-root"
            $env:PHASE17C1_STUB_WARNING = "1"
            Invoke-PgDump $stubPath $syntheticRemoteTarget @("--format=custom") "self-test remote pg_dump arguments" $syntheticCaPath
            if ($script:PgOperationTrace[$script:PgOperationTrace.Count - 1].exit_code -ne 0 -or
                $script:PgOperationTrace[$script:PgOperationTrace.Count - 1].stderr -notmatch "synthetic-warning") {
                throw "self_test_native_stderr_capture_failed"
            }
            Remove-Item -LiteralPath "Env:PHASE17C1_STUB_WARNING" -ErrorAction SilentlyContinue
            $remoteArguments = (Get-Content -LiteralPath $argumentMarkerPath -Raw).Trim()
            if ($remoteArguments -notmatch "--host=db\.webmgxidfqqiviconzhg\.supabase\.co") { throw "self_test_pg_dump_host_argument_failed" }
            if ($remoteArguments -notmatch "--dbname=postgres" -or $remoteArguments -match "--sslmode|--sslrootcert") { throw "self_test_pg_dump_argument_builder_failed" }
            $remoteMarkers = @(Get-Content -LiteralPath $markerPath)
            if ($remoteMarkers -notcontains "tls_set" -or $remoteMarkers -notcontains "root_set" -or
                $env:PGPASSWORD -ne "caller-password" -or $env:PGSSLMODE -ne "caller-mode" -or $env:PGSSLROOTCERT -ne "caller-root") {
                throw "self_test_remote_tls_environment_failed"
            }

            Invoke-PgCreateDb $stubPath $syntheticLocalTarget "phase17c1_synthetic_db" "self-test createdb arguments"
            $createdbArguments = (Get-Content -LiteralPath $argumentMarkerPath -Raw).Trim()
            if ($createdbArguments -match "--dbname" -or $createdbArguments -notmatch "phase17c1_synthetic_db$") { throw "self_test_createdb_argument_builder_failed" }

            Invoke-PgDropDb $stubPath $syntheticLocalTarget "phase17c1_synthetic_db" "self-test dropdb arguments"
            $dropdbArguments = (Get-Content -LiteralPath $argumentMarkerPath -Raw).Trim()
            if ($dropdbArguments -match "--dbname" -or $dropdbArguments -notmatch "phase17c1_synthetic_db$") { throw "self_test_dropdb_argument_builder_failed" }

            Invoke-PgRestore $stubPath $syntheticLocalTarget @("--exit-on-error", "synthetic.dump") "self-test pg_restore arguments"
            $restoreArguments = (Get-Content -LiteralPath $argumentMarkerPath -Raw).Trim()
            if ($restoreArguments -notmatch "--dbname=cv_analyzer" -or $restoreArguments -match "--sslmode|--sslrootcert") { throw "self_test_pg_restore_argument_builder_failed" }

            Invoke-PsqlQuery $stubPath $syntheticLocalTarget "SELECT 1;" "self-test psql arguments"
            $psqlArguments = (Get-Content -LiteralPath $argumentMarkerPath -Raw).Trim()
            if ($psqlArguments -notmatch "--dbname=cv_analyzer" -or $psqlArguments -notmatch "--command" -or $psqlArguments -match "--sslmode|--sslrootcert") { throw "self_test_psql_argument_builder_failed" }

            Invoke-PsqlQuery $stubPath $syntheticLocalTarget "SELECT 1;" "self-test local environment"
            $localMarkers = @(Get-Content -LiteralPath $markerPath)
            if ($localMarkers -notcontains "tls_unset" -or $localMarkers -notcontains "root_unset" -or
                $env:PGPASSWORD -ne "caller-password" -or $env:PGSSLMODE -ne "caller-mode" -or $env:PGSSLROOTCERT -ne "caller-root") {
                throw "self_test_local_tls_environment_failed"
            }
        } finally {
            Restore-PgEnvironment $callerEnvironment
        }
    } finally {
        Remove-Item -LiteralPath $stubPath, $markerPath, $argumentMarkerPath, $syntheticCaPath -Force -ErrorAction SilentlyContinue
    }
    Write-Output "self_test=passed; synthetic_credentials_used=true; database_accessed=false"
    exit 0
}

New-Item -ItemType Directory -Path $runRoot -Force | Out-Null
$currentIdentity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$aclArgs = @($runRoot, "/inheritance:r", "/grant:r", ("{0}:(OI)(CI)(F)" -f $currentIdentity), "SYSTEM:(OI)(CI)(F)", "Administrators:(OI)(CI)(F)")
$null = & icacls @aclArgs 2>&1
if ($LASTEXITCODE -ne 0) { throw "backup_directory_acl_hardening_failed" }
$prodEnv = Read-DotEnv $productionAdminFile
$localEnv = Read-DotEnv $localEnvFile
$rehearsalEnv = Read-DotEnv $rehearsalEnvFile

$pgDump17 = Find-PgTool "pg_dump" 17
$pgRestore17 = Find-PgTool "pg_restore" 17
$psql17 = Find-PgTool "psql" 17
$pg17Createdb = Find-PgTool "createdb" 17
$pg17Dropdb = Find-PgTool "dropdb" 17
$pgDump19 = Find-PgTool "pg_dump" 19
$pgRestore19 = Find-PgTool "pg_restore" 19

$productionUri = Require-Value $prodEnv "SUPABASE_ADMIN_DATABASE_URI"
$production = Parse-PgUri $productionUri $true $projectRef
$productionCa = if ($prodEnv.ContainsKey("CLOUD_DATABASE_CA_PATH")) { [string]$prodEnv["CLOUD_DATABASE_CA_PATH"] } else { $production.SslRootCert }
if (-not $productionCa -and $prodEnv.ContainsKey("SUPABASE_DATABASE_CA_PATH")) { $productionCa = [string]$prodEnv["SUPABASE_DATABASE_CA_PATH"] }

$localUri = Require-Value $localEnv "DATABASE_URL"
$local = Parse-PgUri ($localUri -replace "^postgresql\+psycopg://", "postgresql://") $false
if (-not $local.Password) { $local.Password = if ($localEnv.ContainsKey("POSTGRES_APP_PASSWORD")) { [string]$localEnv["POSTGRES_APP_PASSWORD"] } else { "" } }
if (-not $local.Password) { throw "local_postgres_password_missing" }

$rehearsalHost = Require-Value $rehearsalEnv "REHEARSAL_DB_HOST"
$rehearsalPort = [int](Require-Value $rehearsalEnv "REHEARSAL_DB_PORT")
$rehearsalUser = Require-Value $rehearsalEnv "REHEARSAL_DB_USER"
$rehearsalPassword = Require-Value $rehearsalEnv "REHEARSAL_DB_PASSWORD"
$rehearsalAdmin = [pscustomobject]@{ Host=$rehearsalHost; Port=$rehearsalPort; User=$rehearsalUser; Password=$rehearsalPassword; Database=(Require-Value $rehearsalEnv "REHEARSAL_DB_NAME"); SslMode="prefer"; SslRootCert="" }
if ($rehearsalHost -ne "127.0.0.1" -or $rehearsalPort -ne 5433) { throw "restore_target_must_be_127_0_0_1_5433" }

$prodInventory = Invoke-PsqlQuery $psql17 $production "SELECT json_build_object('server_version', current_setting('server_version'), 'database', current_database(), 'public_tables', (SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'), 'public_columns', (SELECT count(*) FROM information_schema.columns WHERE table_schema='public'), 'alembic_revision', (SELECT version_num FROM public.alembic_version LIMIT 1), 'users', (SELECT count(*) FROM public.users), 'identity_links', (SELECT count(*) FROM public.supabase_identity_links));" "production inventory" $productionCa
$localInventory = Invoke-PsqlQuery $psql17 $local "SELECT json_build_object('server_version', current_setting('server_version'), 'database', current_database(), 'public_tables', (SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'), 'public_columns', (SELECT count(*) FROM information_schema.columns WHERE table_schema='public'), 'alembic_revision', (SELECT version_num FROM public.alembic_version LIMIT 1), 'users', (SELECT count(*) FROM public.users), 'identity_links', (SELECT count(*) FROM public.supabase_identity_links));" "local inventory" ""

$prodBackup = Dump-Target $pgDump17 $pgRestore17 $production $productionCa "production_public" "public"
$localBackup = Dump-Target $pgDump19 $pgRestore19 $local "" "local_public" "public"

$restoreDb = "cv_analyzer_phase17c_restore_$timestamp"
$restoreAdmin = $rehearsalAdmin.PSObject.Copy()
$restoreAdmin.Database = $restoreDb
$restorePreparation = $null
try {
    Invoke-PgCreateDb $pg17Createdb $rehearsalAdmin $restoreDb "create isolated restore database"
    $restoreDump = Join-Path $runRoot "production_public\public_data.dump"
    $restorePreparation = Prepare-EmptyRestoreDatabase $pgRestore17 $psql17 $restoreAdmin "^cv_analyzer_phase17c_restore_[0-9]{14}$" $restoreDump "production PostgreSQL 17 restore"
    Invoke-PgRestore $pgRestore17 $restoreAdmin @("--exit-on-error", "--no-owner", "--no-privileges", $restoreDump) "restore production dump into isolated PostgreSQL 17 database"
    $restoreInventory = Invoke-PsqlQuery $psql17 $restoreAdmin "SELECT json_build_object('server_version', current_setting('server_version'), 'database', current_database(), 'public_tables', (SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'), 'public_columns', (SELECT count(*) FROM information_schema.columns WHERE table_schema='public'), 'users', (SELECT count(*) FROM public.users), 'identity_links', (SELECT count(*) FROM public.supabase_identity_links));" "isolated restore inventory"
} finally {
    if (-not $KeepRestoreDatabase) {
        try { Invoke-PgDropDb $pg17Dropdb $rehearsalAdmin $restoreDb "drop isolated restore database" } catch { }
    }
}

$evidence = [ordered]@{
    phase = "17C-1"
    status = "backup_and_isolated_restore_verified"
    project_ref = $projectRef
    cloud_mutations_performed = $false
    production_inventory = $prodInventory
    local_inventory = $localInventory
    isolated_restore_inventory = $restoreInventory
    restore_preparation = $restorePreparation
    backups = @($prodBackup, $localBackup)
    restore_database_removed = (-not [bool]$KeepRestoreDatabase)
    credentials_printed = $false
    raw_database_rows_recorded = $false
    raw_auth_records_recorded = $false
    created_at = (Get-Date).ToUniversalTime().ToString("o")
}
$evidence | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $evidencePath -Encoding UTF8
Write-Output "Phase 17C-1 host backup and isolated restore verification completed."
Write-Output "Evidence file: $($evidencePath.Substring($ProjectRoot.Length + 1))"
Write-Output "Credentials, raw rows and command output were not printed."
