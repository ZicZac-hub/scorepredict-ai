<#
.SYNOPSIS
  Checks the whole backup on this PC and says plainly whether it can be relied on. Changes nothing.
.PARAMETER Online
  Also asks GitHub whether anything newer exists.
#>
[CmdletBinding()]
param([string]$Root = 'C:\ZicZac-Backup', [switch]$Online)
. (Join-Path $PSScriptRoot 'ZicZac-Common.ps1')
Initialize-Paths $Root
$script:Failed = 0
function Show([bool]$Good, [string]$Text) { if (-not $Good) { $script:Failed++ }; Write-Host ('{0}  {1}' -f $(if ($Good) { 'PASS' } else { 'FAIL' }), $Text) -ForegroundColor $(if ($Good) { 'Green' } else { 'Red' }) }

$last = Join-Path $script:Logs 'last-success.json'
$ok = Test-Path -LiteralPath $last
Show $ok 'At least one backup has finished successfully'
if (-not $ok) { Write-Host 'Run Backup-ZicZac.ps1 first.'; exit 1 }
$done = Read-Json $last
$at = if ($done.finished_at_utc -is [DateTime]) { $done.finished_at_utc.ToUniversalTime() } else { [DateTime]::Parse($done.finished_at_utc, [Globalization.CultureInfo]::InvariantCulture, 'RoundtripKind').ToUniversalTime() }
Write-Host ('      Last success {0}, {1:N1} hours ago, main at {2}' -f $at.ToLocalTime().ToString('yyyy-MM-dd HH:mm'), ([DateTime]::UtcNow - $at).TotalHours, $done.main_commit.Substring(0, 10))

$g = @('--git-dir', $script:Mirror)
$fsck = Invoke-Git ($g + @('fsck', '--connectivity-only', '--no-dangling')) -TimeoutMinutes 120 -AllowFailure
Show ($fsck.Code -eq 0) 'Repository copy: every branch, tag and commit is complete'
if ($fsck.Code -ne 0) { Write-Host $fsck.Err }
$push = (Invoke-Git ($g + @('config', 'remote.origin.pushurl'))).Out
Show ($push -like 'disabled://*') 'Repository copy cannot send anything to GitHub'

$bad = 0; $versions = 0; $files = 0
foreach ($folder in Get-ChildItem -LiteralPath (Join-Path $script:Root 'Source-Code') -Directory) {
    $snapshot = Join-Path $folder.FullName '_SNAPSHOT.json'
    if (-not (Test-Path -LiteralPath $snapshot)) { continue }
    $versions++
    foreach ($row in (Read-Json $snapshot).files) {
        $files++
        $path = Join-Path $folder.FullName $row.path
        if (-not (Test-Path -LiteralPath $path) -or (Get-Sha256 $path) -ne $row.sha256) { $bad++; Write-Host "      Changed or missing: $($folder.Name)\$($row.path)" }
    }
}
$want = 0
$register = Invoke-Git ($g + @('show', 'refs/heads/main:archive/versions/registry.json')) -AllowFailure
if ($register.Code -eq 0) { $want = @(($register.Out | ConvertFrom-Json).versions).Count }
Show ($bad -eq 0 -and $versions -ge $want -and $versions -gt 0) "Versions: $versions of $want folders, $files files match their SHA-256"

$list = Join-Path (Join-Path $script:Root 'Historical-Archive') 'checksums.json'
if (Test-Path -LiteralPath $list) {
    $bad = 0; $n = 0
    foreach ($row in (Read-Json $list).files.PSObject.Properties) {
        $n++; $top = ($row.Name -split '/')[0]
        $match = @($script:Folders | Where-Object { $_ -ieq $top })
        $path = if ($match.Count) { Join-Path (Join-Path $script:Root $match[0]) $row.Name.Substring($top.Length + 1) } else { Join-Path (Join-Path $script:Root 'Historical-Archive') $row.Name }
        if (-not (Test-Path -LiteralPath $path) -or (Get-Sha256 $path) -ne $row.Value.sha256) { $bad++; Write-Host "      Changed or missing: $($row.Name)" }
    }
    Show ($bad -eq 0 -and $n -gt 0) "Football data, predictions and research: $n files match their SHA-256"
} else { Show $false 'Football data, predictions and research have been downloaded' }

$bundles = @(Get-ChildItem -LiteralPath $script:Recovery -Filter '*.bundle' -Recurse)
$bad = 0
foreach ($b in $bundles) { if ((Get-Sha256 $b.FullName) -ne ([IO.File]::ReadAllText("$($b.FullName).sha256") -split '\s+')[0]) { $bad++; Write-Host "      Damaged: $($b.Name)" } }
Show ($bad -eq 0 -and @($bundles | Where-Object { $_.Name -like 'full-*' }).Count -gt 0) "Recovery files: $($bundles.Count) match their SHA-256"

if ($Online) {
    $now = ((Invoke-Git @('ls-remote', (Invoke-Git ($g + @('config', 'remote.origin.url'))).Out, 'refs/heads/main')).Out -split '\s+')[0]
    Write-Host $(if ($now -eq $done.main_commit) { '      GitHub has nothing newer.' } else { '      GitHub has newer data. That is normal: the next hourly run collects it.' })
}
$task = $null
if (Get-Command Get-ScheduledTask -ErrorAction SilentlyContinue) { $task = Get-ScheduledTask -TaskName 'ZicZac Backup' -ErrorAction SilentlyContinue }
if ($task) { Write-Host "      Scheduled task: $($task.State), next run $((Get-ScheduledTaskInfo -TaskName 'ZicZac Backup').NextRunTime)" } else { Write-Host '      The hourly task is not installed. Run Install-ZicZacBackup.ps1.' }
Write-Host ''
if ($script:Failed) { Write-Host "$($script:Failed) check(s) failed. Run Backup-ZicZac.ps1, then this again." -ForegroundColor Red; exit 1 }
Write-Host 'The backup is complete and can be restored.' -ForegroundColor Green
exit 0
