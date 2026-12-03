param(
    [Parameter(Mandatory = $true)] [string] $DatabaseUrl,
    [Parameter(Mandatory = $true)] [string] $BackupDirectory
)

$ErrorActionPreference = 'Stop'
$resolvedDirectory = [System.IO.Path]::GetFullPath($BackupDirectory)
New-Item -ItemType Directory -Force -Path $resolvedDirectory | Out-Null
$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupPath = Join-Path $resolvedDirectory "evex-$timestamp.dump"

& pg_dump --format=custom --no-owner --no-acl --file=$backupPath $DatabaseUrl
if ($LASTEXITCODE -ne 0) { throw 'pg_dump a échoué.' }
if (-not (Test-Path -LiteralPath $backupPath) -or (Get-Item -LiteralPath $backupPath).Length -eq 0) {
    throw 'Aucune sauvegarde exploitable produite par pg_dump.'
}

$hash = Get-FileHash -Algorithm SHA256 -LiteralPath $backupPath
"$($hash.Hash)  $([System.IO.Path]::GetFileName($backupPath))" |
    Set-Content -LiteralPath "$backupPath.sha256" -Encoding ascii
Write-Output $backupPath
