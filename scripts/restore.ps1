param([Parameter(Mandatory)][string]$Archive)
$ErrorActionPreference = 'Stop'
if (-not $env:RESTORE_DATABASE_URL) { throw 'Set RESTORE_DATABASE_URL to a NEW EMPTY database.' }
if (-not (Test-Path -LiteralPath $Archive)) { throw 'Archive does not exist' }
$started = [Diagnostics.Stopwatch]::StartNew()
$objects = & psql --tuples-only --no-align --dbname=$env:RESTORE_DATABASE_URL --command="SELECT count(*) FROM pg_tables WHERE schemaname='public'"
if ($LASTEXITCODE -ne 0 -or [int]$objects -ne 0) { throw 'Restore target must be an accessible empty database.' }
if (Test-Path -LiteralPath "$Archive.sha256") {
    $expected = (Get-Content -LiteralPath "$Archive.sha256").Trim()
    if ((Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash -ne $expected) { throw 'Archive checksum mismatch' }
}
& pg_restore --exit-on-error --single-transaction --no-owner --no-privileges --dbname=$env:RESTORE_DATABASE_URL $Archive
if ($LASTEXITCODE -ne 0) { throw 'Restore failed' }
$started.Stop()
Write-Output "Restore complete in $($started.Elapsed.TotalSeconds) seconds. Reapply role grants and run verification before cutover."
