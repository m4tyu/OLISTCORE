param([string]$Directory = "$PSScriptRoot/../backups", [int]$RetentionDays = 7)
$ErrorActionPreference = 'Stop'
$backupDsn = if ($env:BACKUP_DATABASE_URL) { $env:BACKUP_DATABASE_URL } else { 'service=olist_backup' }
if ($RetentionDays -lt 1) { throw 'RetentionDays must be positive' }
New-Item -ItemType Directory -Force -Path $Directory | Out-Null
$backupRoot = (Resolve-Path -LiteralPath $Directory).Path
$stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$partial = Join-Path $backupRoot "olistcore-$stamp.dump.partial"
$complete = Join-Path $backupRoot "olistcore-$stamp.dump"
try {
    & pg_dump --format=custom --file=$partial --dbname=$backupDsn
    if ($LASTEXITCODE -ne 0) { throw 'pg_dump failed' }
    & pg_restore --list $partial | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Archive validation failed' }
    Move-Item -LiteralPath $partial -Destination $complete
    Get-FileHash -Algorithm SHA256 -LiteralPath $complete | ForEach-Object { $_.Hash } | Set-Content -LiteralPath "$complete.sha256"
    Get-ChildItem -LiteralPath $backupRoot -File -Filter 'olistcore-*.dump*' | Where-Object { $_.LastWriteTimeUtc -lt [DateTime]::UtcNow.AddDays(-$RetentionDays) } | ForEach-Object {
        if ($_.DirectoryName -eq $backupRoot) { Remove-Item -LiteralPath $_.FullName }
    }
    Write-Output $complete
} catch { throw 'Backup failed. Inspect database connectivity, privileges, disk space, and pg_dump output.' }
