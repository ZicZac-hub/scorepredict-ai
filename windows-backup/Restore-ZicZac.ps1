<#
.SYNOPSIS
  Brings something back from the backup into a NEW folder. It never changes the backup, GitHub or an existing folder.
.EXAMPLE
  .\Restore-ZicZac.ps1 -List
  .\Restore-ZicZac.ps1 -Version V63 -To D:\Restored-V63
  .\Restore-ZicZac.ps1 -Everything -To D:\Restored-project
  .\Restore-ZicZac.ps1 -Everything -FromRecoveryFiles -To D:\Restored-project
#>
[CmdletBinding()]
param([string]$Root = 'C:\ZicZac-Backup', [switch]$List, [string]$Version, [switch]$Everything, [switch]$FromRecoveryFiles, [string]$To)
. (Join-Path $PSScriptRoot 'ZicZac-Common.ps1')
Initialize-Paths $Root
$source = Join-Path $script:Root 'Source-Code'
if ($List -or (-not $Version -and -not $Everything)) {
    Get-ChildItem -LiteralPath $source -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName '_MANIFEST.json') } | ForEach-Object {
        $m = Read-Json (Join-Path $_.FullName '_MANIFEST.json')
        New-Object psobject -Property ([ordered]@{ Version = $m.version; Time = $m.commit_time_utc; Commit = $m.commit.Substring(0, 10); What = $(if ($m.summary) { $m.summary } else { $m.commit_subject }) })
    } | Sort-Object Time | Format-Table -AutoSize -Wrap
    exit 0
}
if (-not $To) { throw 'Say where to put it with -To, for example -To D:\Restored' }
$target = [IO.Path]::GetFullPath($To)
if ((Test-Path -LiteralPath $target) -and @(Get-ChildItem -LiteralPath $target -Force).Count) { throw "$target is not empty. Choose a new folder." }
if ($target.StartsWith($script:Root, [StringComparison]::OrdinalIgnoreCase)) { throw 'Choose a folder outside the backup.' }

if ($Version) {
    $from = Join-Path $source $Version
    if (-not (Test-Path -LiteralPath (Join-Path $from '_SNAPSHOT.json'))) { throw "$Version is not in the backup. Use -List to see what is." }
    [void](New-Item -ItemType Directory -Force -Path $target)
    $n = 0
    foreach ($row in (Read-Json (Join-Path $from '_SNAPSHOT.json')).files) {
        $file = Join-Path $target $row.path
        [void](New-Item -ItemType Directory -Force -Path (Split-Path $file))
        Copy-Item -LiteralPath (Join-Path $from $row.path) -Destination $file
        (Get-Item -LiteralPath $file -Force).IsReadOnly = $false
        if ((Get-Sha256 $file) -ne $row.sha256) { throw "$($row.path) does not match its SHA-256. The snapshot is damaged: restore this version from the repository copy instead (tag version/$Version)." }
        $n++
    }
    Write-Host "$Version restored to $target. $n files, all match their SHA-256." -ForegroundColor Green
    exit 0
}
if ($FromRecoveryFiles) {
    $full = Get-ChildItem -LiteralPath $script:Recovery -Filter 'full-*.bundle' | Sort-Object Name | Select-Object -Last 1
    if (-not $full) { throw 'There is no full recovery file yet.' }
    $daily = Join-Path $script:Recovery 'daily'
    $days = @(if (Test-Path -LiteralPath $daily) { Get-ChildItem -LiteralPath $daily -Filter '*.bundle' | Where-Object { $_.LastWriteTimeUtc -gt $full.LastWriteTimeUtc } | Sort-Object Name })
    foreach ($b in @($full) + $days) { if ((Get-Sha256 $b.FullName) -ne ([IO.File]::ReadAllText("$($b.FullName).sha256") -split '\s+')[0]) { throw "$($b.Name) is damaged." } }
    [void](Invoke-Git @('init', '--quiet', $target))
    foreach ($b in @($full) + $days) {
        Write-Host "Reading $($b.Name)"
        [void](Invoke-Git @('-C', $target, 'fetch', '--quiet', '--update-head-ok', $b.FullName, '+refs/heads/*:refs/remotes/origin/*', '+refs/tags/*:refs/tags/*') -TimeoutMinutes 120)
    }
} else {
    [void](Invoke-Git @('init', '--quiet', $target))
    # The scheduled task and this window can run as different Windows owners. Git asks to be told that the copy is trusted.
    $trust = [IO.Path]::GetTempFileName()
    [IO.File]::WriteAllText($trust, "[safe]`n`tdirectory = *`n", $script:Utf8)
    try { [void](Invoke-Git @('-C', $target, 'fetch', '--quiet', $script:Mirror, '+refs/heads/*:refs/remotes/origin/*', '+refs/tags/*:refs/tags/*') -TimeoutMinutes 120 -Environment @{ GIT_CONFIG_GLOBAL = $trust }) }
    finally { [IO.File]::Delete($trust) }
}
[void](Invoke-Git @('-C', $target, 'config', 'core.longpaths', 'true'))
[void](Invoke-Git @('-C', $target, 'config', 'core.autocrlf', 'false'))
Write-Host 'Writing the files. The project has more than 350,000, so this takes a while.'
[void](Invoke-Git @('-C', $target, 'checkout', '--quiet', '-B', 'main', 'refs/remotes/origin/main') -TimeoutMinutes 240)
$tags = @((Invoke-Git @('-C', $target, 'tag', '--list', 'version/*')).Out -split "`n" | Where-Object { $_ }).Count
Write-Host "Project restored to $target with its full history and $tags version tags." -ForegroundColor Green
exit 0
