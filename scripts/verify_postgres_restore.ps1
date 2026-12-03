param(
    [Parameter(Mandatory = $true)] [string] $BackupPath,
    [string] $RestoreDatabaseUrl,
    [string] $SafetyAcknowledgement,
    [switch] $VerifyOnly
)

$ErrorActionPreference = 'Stop'
$resolvedBackup = (Resolve-Path -LiteralPath $BackupPath).Path
$hashPath = "$resolvedBackup.sha256"
if (-not (Test-Path -LiteralPath $hashPath)) {
    throw 'Le manifeste SHA-256 associé à la sauvegarde est introuvable.'
}

$expectedHash = ((Get-Content -LiteralPath $hashPath -Raw).Trim() -split '\s+')[0]
. "$PSScriptRoot/backup_hash.ps1"
Assert-EvexBackupHash -BackupPath $resolvedBackup -ExpectedHash $expectedHash | Out-Null
Write-Output 'Somme SHA-256 vérifiée.'

if ($VerifyOnly) { return }
if ($SafetyAcknowledgement -ne 'EVEX_DEDICATED_RESTORE_DATABASE') {
    throw 'SafetyAcknowledgement=EVEX_DEDICATED_RESTORE_DATABASE est obligatoire avant une restauration.'
}
if ([string]::IsNullOrWhiteSpace($RestoreDatabaseUrl)) {
    throw 'RestoreDatabaseUrl est obligatoire pour restaurer la sauvegarde.'
}

& pg_restore --exit-on-error --no-owner --no-acl --dbname=$RestoreDatabaseUrl $resolvedBackup
if ($LASTEXITCODE -ne 0) { throw 'pg_restore a échoué.' }
& psql $RestoreDatabaseUrl -v ON_ERROR_STOP=1 -c 'SELECT COUNT(*) AS django_migrations FROM django_migrations;'
if ($LASTEXITCODE -ne 0) { throw 'La base restaurée ne répond pas au contrôle.' }
