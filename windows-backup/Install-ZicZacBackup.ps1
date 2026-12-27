<#
.SYNOPSIS
  Sets up the hourly ZicZac backup on this PC, then runs the first backup and checks it.
.DESCRIPTION
  Copies the scripts to C:\ZicZac-Backup\Scripts and creates one task in Windows Task Scheduler, "ZicZac Backup".
  Run it as administrator to also start a backup when Windows starts, before anyone signs in.
.PARAMETER Remove
  Removes the scheduled task. The backup itself stays.
#>
[CmdletBinding()]
param([string]$Root = 'C:\ZicZac-Backup', [string]$Repository = 'https://github.com/ZicZac-hub/scorepredict-ai.git', [int]$EveryMinutes = 60, [switch]$SkipFirstBackup, [switch]$Remove)
. (Join-Path $PSScriptRoot 'ZicZac-Common.ps1')
$name = 'ZicZac Backup'
if ($Remove) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; Write-Host 'The task is removed. Your backup files were not touched.'; exit 0 }
Initialize-Paths $Root
if (-not $script:Git) { Write-Host 'Git is needed. Install it once by running:  winget install --id Git.Git -e' -ForegroundColor Yellow; Write-Host 'Then open a new window and run this again.'; exit 1 }

$scripts = Join-Path $script:Root 'Scripts'
[void](New-Item -ItemType Directory -Force -Path $scripts)
if ([IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\') -ne $scripts.TrimEnd('\')) {
    foreach ($f in 'ZicZac-Common.ps1', 'Backup-ZicZac.ps1', 'Test-ZicZacBackup.ps1', 'Restore-ZicZac.ps1', 'Install-ZicZacBackup.ps1', 'README.md') {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $f) -Destination $scripts -Force
        Unblock-File -LiteralPath (Join-Path $scripts $f)
    }
}
$backup = Join-Path $scripts 'Backup-ZicZac.ps1'
$me = [Security.Principal.WindowsIdentity]::GetCurrent()
$admin = (New-Object Security.Principal.WindowsPrincipal($me)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$action = New-ScheduledTaskAction -Execute $powershell -WorkingDirectory $scripts -Argument ('-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}" -Root "{1}" -Repository "{2}"' -f $backup, $script:Root, $Repository)
$triggers = @((New-ScheduledTaskTrigger -Once -At ([DateTime]::Now.AddMinutes($EveryMinutes)) -RepetitionInterval (New-TimeSpan -Minutes $EveryMinutes)),
    (New-ScheduledTaskTrigger -AtLogOn -User $me.Name))
if ($admin) { $triggers += New-ScheduledTaskTrigger -AtStartup }
# StartWhenAvailable catches up on a run missed while the PC was off. IgnoreNew stops two backups at once.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 8) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 10)
$who = New-ScheduledTaskPrincipal -UserId $me.Name -LogonType $(if ($admin) { 'S4U' } else { 'Interactive' }) -RunLevel Limited
[void](Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers -Settings $settings -Principal $who -Force -Description 'Copies ZicZac Predict AI from GitHub to this PC. It never sends anything to GitHub.')
$when = "every $EveryMinutes minutes, when you sign in" + $(if ($admin) { ' and when Windows starts' } else { '' })
Write-Host "Scheduled task '$name' installed: $when." -ForegroundColor Green
if (-not $admin) { Write-Host 'Run this once as administrator if it should also run before anyone signs in.' }
if ($SkipFirstBackup) { exit 0 }

Write-Host ''; Write-Host 'Running the first backup now. It downloads several hundred megabytes and can take 10 to 40 minutes.'
& $powershell -NoProfile -ExecutionPolicy Bypass -File $backup -Root $script:Root -Repository $Repository
if ($LASTEXITCODE -ne 0) { Write-Host "The first backup did not finish (code $LASTEXITCODE). See Backup-Logs. The hourly task will try again." -ForegroundColor Red; exit 1 }
Write-Host ''; Write-Host 'Checking it...'
& $powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $scripts 'Test-ZicZacBackup.ps1') -Root $script:Root
exit $LASTEXITCODE
