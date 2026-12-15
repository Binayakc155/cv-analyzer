<#
.SYNOPSIS
  Secure Phase 16A-3 Supabase setup launcher for Windows.

.DESCRIPTION
  Locates and validates the downloaded Supabase CA certificate, verifies the
  IPv4 session-pooler endpoint, reads the administrator password as a
  SecureString, and passes it only through a process-scoped environment
  variable to the Python provisioning process. The variable is removed in a
  finally block and the password is never placed in command-line arguments,
  files, reports, or PowerShell history.
#>

[CmdletBinding()]
param(
    [switch]$OverwriteRuntimeFile
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$poolerHost = "aws-1-ap-northeast-1.pooler.supabase.com"
$poolerPort = 5432
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$adminPasswordVariable = "SUPABASE_ADMIN_PASSWORD"

function Find-SupabaseCertificate {
    $candidates = @(
        (Join-Path $projectRoot ".tmp\phase16a3-supabase\prod-ca-2021.crt"),
        (Join-Path $projectRoot ".tmp\phase16a3-supabase\prod-ca-2021.cer"),
        (Join-Path $env:USERPROFILE "Downloads\prod-ca-2021.crt"),
        (Join-Path $env:USERPROFILE "Downloads\prod-ca-2021.cer")
    )
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            $item = Get-Item -LiteralPath $candidate
            if ($item.Extension.ToLowerInvariant() -in @(".crt", ".cer", ".pem") -and $item.Length -ge 512) {
                return $item.FullName
            }
        }
    }
    foreach ($root in @((Join-Path $projectRoot ".tmp\phase16a3-supabase"), (Join-Path $env:USERPROFILE "Downloads"))) {
        if (Test-Path -LiteralPath $root -PathType Container) {
            $matches = @(Get-ChildItem -LiteralPath $root -File -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -match "(?i)(prod-ca-2021|supabase).*(\.crt|\.cer|\.pem)$" -and $_.Length -ge 512 }
            )
            if ($matches.Count -eq 1) {
                return $matches[0].FullName
            }
        }
    }
    throw "A complete prod-ca-2021.crt/.cer certificate was not found. Incomplete .crdownload files are rejected."
}

function Test-IPv4TcpPort {
    param(
        [Parameter(Mandatory = $true)][string]$HostName,
        [Parameter(Mandatory = $true)][int]$Port,
        [int]$TimeoutMilliseconds = 5000
    )

    $addresses = @([System.Net.Dns]::GetHostAddresses($HostName) |
        Where-Object { $_.AddressFamily -eq [System.Net.Sockets.AddressFamily]::InterNetwork })
    foreach ($address in $addresses) {
        $client = New-Object System.Net.Sockets.TcpClient
        $asyncResult = $null
        try {
            $asyncResult = $client.BeginConnect($address, $Port, $null, $null)
            if ($asyncResult.AsyncWaitHandle.WaitOne($TimeoutMilliseconds)) {
                try {
                    $client.EndConnect($asyncResult)
                    return $true
                }
                catch {
                    # Try the next resolved IPv4 address without exposing driver details.
                }
            }
        }
        catch {
            # Try the next resolved IPv4 address without exposing driver details.
        }
        finally {
            $client.Close()
        }
    }
    return $false
}

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw "Project virtual-environment Python was not found: $python"
}

$certificatePath = Find-SupabaseCertificate
$dns = Resolve-DnsName -Name $poolerHost -Type A -ErrorAction Stop
$ipv4Records = @($dns | Where-Object {
    $_.Type -eq "A" -and
    $null -ne $_.PSObject.Properties["IPAddress"] -and
    -not [string]::IsNullOrWhiteSpace([string]$_.IPAddress)
})
if ($ipv4Records.Count -eq 0) {
    throw "The Supabase session-pooler did not resolve to an IPv4 address."
}

$reachable = Test-IPv4TcpPort -HostName $poolerHost -Port $poolerPort -TimeoutMilliseconds 5000
if (-not $reachable) {
    throw "The Supabase session-pooler is not reachable on TCP 5432."
}

$securePassword = $null
$passwordPointer = [IntPtr]::Zero
$plainPassword = $null
$exitCode = 1
try {
    $securePassword = Read-Host "Supabase administrative database password" -AsSecureString
    if ($null -eq $securePassword) {
        throw "Password entry was cancelled."
    }
    $passwordPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePassword)
    $plainPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($passwordPointer)
    if ([string]::IsNullOrEmpty($plainPassword)) {
        throw "An empty administrator password was submitted."
    }

    [Environment]::SetEnvironmentVariable($adminPasswordVariable, $plainPassword, "Process")
    $env:SUPABASE_CA_PATH = $certificatePath
    $arguments = @("-m", "scripts.interactive_cloud_setup", "--non-interactive", "--ca-path", $certificatePath)
    if ($OverwriteRuntimeFile) {
        $arguments += "--overwrite-runtime-file"
    }
    & $python @arguments
    $exitCode = $LASTEXITCODE
}
catch {
    Write-Error ("Supabase setup failed: " + $_.Exception.Message)
    $exitCode = 1
}
finally {
    if ($passwordPointer -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordPointer)
    }
    $plainPassword = $null
    $securePassword = $null
    [Environment]::SetEnvironmentVariable($adminPasswordVariable, $null, "Process")
    Remove-Item -Path Env:SUPABASE_CA_PATH -ErrorAction SilentlyContinue
}

exit $exitCode
