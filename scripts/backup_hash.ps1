function Assert-EvexBackupHash {
    param(
        [Parameter(Mandatory = $true)] [string] $BackupPath,
        [Parameter(Mandatory = $true)] [string] $ExpectedHash
    )

    $normalizedExpected = $ExpectedHash.Trim().ToUpperInvariant()
    if ($normalizedExpected -notmatch '^[A-F0-9]{64}$') {
        throw 'Le manifeste SHA-256 est invalide.'
    }

    $actualHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $BackupPath).Hash.ToUpperInvariant()
    if ($actualHash -ne $normalizedExpected) {
        throw 'La somme SHA-256 de la sauvegarde ne correspond pas au manifeste.'
    }

    return $actualHash
}
