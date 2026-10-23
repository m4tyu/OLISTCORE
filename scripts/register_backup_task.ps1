param([string]$TaskName='OlistCore-Backup', [string]$Directory="$PSScriptRoot/../backups")
$ErrorActionPreference='Stop'
# Connection aliases contain no passwords. Configure pg_service.conf/pgpass first.
$script=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'backup.ps1')).Path
$arguments='-NoProfile -NonInteractive -File "'+$script+'" -Directory "'+[IO.Path]::GetFullPath($Directory)+'"'
$action=New-ScheduledTaskAction -Execute 'pwsh.exe' -Argument $arguments
$trigger=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 30)
$settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Description 'OlistCore logical backup every 30 minutes; configure PostgreSQL service olist_backup and monitor task failures.'
