$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/backup_hash.ps1"

$actualHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $PSCommandPath).Hash
Assert-EvexBackupHash -BackupPath $PSCommandPath -ExpectedHash $actualHash | Out-Null

$mismatchRejected = $false
try {
    Assert-EvexBackupHash -BackupPath $PSCommandPath -ExpectedHash ('0' * 64) | Out-Null
} catch {
    $mismatchRejected = $_.Exception.Message -match 'ne correspond pas'
}
if (-not $mismatchRejected) { throw 'Le garde SHA-256 accepte une somme incorrecte.' }

Write-Output 'backup_hash: OK'
