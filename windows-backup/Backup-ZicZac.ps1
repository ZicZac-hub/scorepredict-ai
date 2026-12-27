<#
.SYNOPSIS
  Copies the ZicZac Predict AI project from GitHub to this PC. One direction only: nothing is ever sent to GitHub.
.DESCRIPTION
  Safe to run at any time and as often as you like. It downloads only what is new, so a PC that was off for a week
  catches up in one run. Nothing already backed up is deleted, also when it disappears from GitHub.
  Exit code: 0 finished, 1 failed, 2 another backup is running, 3 GitHub could not be reached.
#>
[CmdletBinding()]
param(
    [string]$Root = 'C:\ZicZac-Backup',
    [string]$Repository = 'https://github.com/ZicZac-hub/scorepredict-ai.git',
    [int]$Attempts = 5,
    [int]$RetrySeconds = 20,
    [double]$StopBelowGB = 3,
    [double]$WarnBelowGB = 20
)
. (Join-Path $PSScriptRoot 'ZicZac-Common.ps1')
Initialize-Paths $Root
$started = [DateTime]::UtcNow
$stamp = $started.ToString('yyyyMMddTHHmmssZ')
foreach ($f in $script:Folders) { [void](New-Item -ItemType Directory -Force -Path (Join-Path $script:Root $f)) }
$month = Join-Path $script:Logs $started.ToString('yyyy-MM')
[void](New-Item -ItemType Directory -Force -Path $month)

# One backup at a time. Windows releases the lock by itself if the PC loses power.
try { $lock = [IO.File]::Open((Join-Path $script:Logs 'backup.lock'), 'OpenOrCreate', 'ReadWrite', 'None') }
catch { Write-Host 'Another backup is running. Nothing to do.'; exit 2 }
$script:LogFile = Join-Path $month "backup-$stamp.log"
$count = [ordered]@{ new_versions = 0; new_revisions = 0; data_files_updated = 0; branches_kept = 0 }

function Invoke-WithRetry([string]$What, [scriptblock]$Action) {
    for ($i = 1; $i -le $Attempts; $i++) {
        try { return & $Action }
        catch {
            if ($i -eq $Attempts) { throw }
            $wait = [Math]::Min(900, $RetrySeconds * [Math]::Pow(3, $i - 1))
            Write-Log "$What did not work (attempt $i of $Attempts). Trying again in $wait seconds. $($_.Exception.Message)" 'WARN'
            Start-Sleep -Seconds $wait
        }
    }
}

function Get-Refs([string]$Prefix) {
    $map = @{}
    foreach ($line in (Invoke-Git @('--git-dir', $script:Mirror, 'for-each-ref', '--format=%(objectname) %(refname)', $Prefix)).Out -split "`n") {
        if ($line) { $sha, $name = $line.Trim() -split ' ', 2; $map[$name] = $sha }
    }
    return $map
}

function Update-Mirror {
    # A complete copy of the repository: every branch, tag, pull request and commit.
    $g = @('--git-dir', $script:Mirror)
    if (-not (Test-Path -LiteralPath (Join-Path $script:Mirror 'HEAD'))) {
        Write-Log 'First run: making a full copy of the repository. This downloads several hundred megabytes.'
        [void](Invoke-Git @('init', '--quiet', '--bare', $script:Mirror))
        [void](Invoke-Git ($g + @('symbolic-ref', 'HEAD', 'refs/heads/main')))
    }
    foreach ($pair in @(@('remote.origin.url', $Repository), @('remote.origin.pushurl', 'disabled://this-backup-never-writes-to-github'),
            @('gc.pruneExpire', 'never'), @('gc.reflogExpire', 'never'), @('gc.reflogExpireUnreachable', 'never'), @('gc.autoDetach', 'false'),
            @('core.logAllRefUpdates', 'always'), @('fetch.prune', 'false'), @('fetch.unpackLimit', '1'),
            @('http.lowSpeedLimit', '1000'), @('http.lowSpeedTime', '90'))) {
        [void](Invoke-Git ($g + @('config', $pair[0], $pair[1])))
    }
    $before = Get-Refs 'refs/heads/'
    Invoke-WithRetry 'Downloading from GitHub' {
        [void](Invoke-Git ($g + @('fetch', '--quiet', '--no-prune', '--no-tags', 'origin', '+refs/heads/*:refs/heads/*', '+refs/pull/*/head:refs/pull/*/head')) -TimeoutMinutes 240)
    }
    # A tag never moves here. If someone moves one on GitHub, the first copy stays and the log says so.
    $tags = Invoke-Git ($g + @('fetch', '--quiet', '--no-prune', 'origin', 'refs/tags/*:refs/tags/*')) -TimeoutMinutes 60 -AllowFailure
    if ($tags.Code -ne 0) {
        if ($tags.Err -match 'would clobber existing tag|rejected') { Write-Log "A version tag was changed on GitHub. The original is kept here. $($tags.Err)" 'WARN' }
        else { throw "Tags could not be downloaded: $($tags.Err)" }
    }
    # If a branch was rewritten on GitHub, keep the commits it had before.
    $after = Get-Refs 'refs/heads/'
    foreach ($name in $before.Keys) {
        if ($after.ContainsKey($name) -and $after[$name] -ne $before[$name]) {
            $grew = Invoke-Git ($g + @('merge-base', '--is-ancestor', $before[$name], $after[$name])) -AllowFailure
            if ($grew.Code -ne 0) {
                $keep = "refs/kept/$stamp/" + $name.Substring('refs/heads/'.Length)
                [void](Invoke-Git ($g + @('update-ref', $keep, $before[$name])))
                $count.branches_kept++
                Write-Log "The history of $name was rewritten on GitHub. The earlier history is kept as $keep" 'WARN'
            }
        }
    }
    return $after
}

function Export-Commit([string]$Commit, [string[]]$Paths, [string]$Zip) {
    [void](Invoke-Git (@('--git-dir', $script:Mirror, 'archive', '--format=zip', "--output=$Zip", $Commit, '--') + $Paths))
}

function Reset-Folder([string]$Path) {
    # Only ever used for this script's own unfinished work below Recovery\_working.
    if (-not $Path.StartsWith($script:Work)) { throw "Refusing to clear $Path" }
    if (Test-Path -LiteralPath $Path) { Remove-Item -LiteralPath $Path -Recurse -Force }
    [void](New-Item -ItemType Directory -Force -Path $Path)
}

function Save-Versions {
    # Source-Code\V63 and so on: a plain folder per version that opens without git.
    $found = Invoke-Git @('--git-dir', $script:Mirror, 'show', 'refs/heads/main:archive/versions/registry.json') -AllowFailure
    if ($found.Code -ne 0) { Write-Log 'GitHub has no version register yet. Version folders are made once it does.' 'WARN'; return }
    $register = $found.Out | ConvertFrom-Json
    foreach ($v in $register.versions) {
        $final = Join-Path (Join-Path $script:Root 'Source-Code') $v.version
        if (Test-Path -LiteralPath (Join-Path $final '_SNAPSHOT.json')) { continue }
        if (Test-Path -LiteralPath $final) { Write-Log "$final exists but this backup did not make it, so it is left alone." 'WARN'; continue }
        $folder = Join-Path $script:Work ('version-' + $v.version)
        Reset-Folder $folder
        $zip = "$folder.zip"
        Export-Commit $v.commit @('.', ':(exclude)data') $zip
        Expand-Zip $zip $folder; [IO.File]::Delete($zip)
        if (@($v.settings).Count -gt 0) { Export-Commit $v.commit @($v.settings) $zip; Expand-Zip $zip $folder; [IO.File]::Delete($zip) }
        $text = (Invoke-Git @('--git-dir', $script:Mirror, 'show', "refs/heads/main:$($v.manifest)")).Out + "`n"
        [IO.File]::WriteAllText((Join-Path $folder '_MANIFEST.json'), $text, $script:Utf8)
        if ((Get-Sha256 (Join-Path $folder '_MANIFEST.json')) -ne $v.manifest_sha256) { throw "$($v.version): its manifest does not match the register" }
        $manifest = $text | ConvertFrom-Json
        $rows = New-Object System.Collections.Generic.List[object]
        $have = @{}
        foreach ($file in Get-ChildItem -LiteralPath $folder -Recurse -File -Force) {
            $name = Get-RelativeName $folder $file.FullName
            $have[$name] = Get-Sha256 $file.FullName
            $rows.Add([ordered]@{ path = $name; bytes = $file.Length; sha256 = $have[$name] })
        }
        foreach ($part in 'own_code', 'own_notes', 'own_tests', 'own_workflows', 'other_own_files', 'saved_settings') {
            foreach ($item in @($manifest.$part)) {
                if ($item -and $have[$item.path] -ne $item.sha256) { throw "$($v.version): $($item.path) does not match its SHA-256" }
            }
        }
        $record = [ordered]@{ version = $v.version; commit = $v.commit; saved_at = [DateTime]::UtcNow.ToString('o'); files = $rows }
        Save-Text (Join-Path $folder '_SNAPSHOT.json') (ConvertTo-Json $record -Depth 5 -Compress)
        foreach ($file in Get-ChildItem -LiteralPath $folder -Recurse -File -Force) { $file.IsReadOnly = $true }
        Move-Item -LiteralPath $folder -Destination $final
        $count.new_versions++
        Write-Log "Saved version $($v.version): $($rows.Count) files, checked"
    }
    # Later changes to a version's own files, as small zips.
    $log = Invoke-Git @('--git-dir', $script:Mirror, 'show', 'refs/heads/main:archive/versions/revisions.jsonl') -AllowFailure
    if ($log.Code -ne 0) { return }
    $base = Join-Path (Join-Path $script:Root 'Historical-Archive') 'Version-Revisions'
    foreach ($line in $log.Out -split "`n") {
        if (-not $line.Trim()) { continue }
        $r = $line | ConvertFrom-Json
        $day = if ($r.time_utc -is [DateTime]) { $r.time_utc.ToUniversalTime().ToString('yyyyMMdd') } else { ([string]$r.time_utc).Substring(0, 10) -replace '-', '' }
        $zip = Join-Path (Join-Path $base $r.version) ('{0}_{1}.zip' -f $day, $r.commit.Substring(0, 10))
        if (Test-Path -LiteralPath $zip) { continue }
        $there = @((Invoke-Git (@('--git-dir', $script:Mirror, 'ls-tree', '-r', '--name-only', $r.commit, '--') + @($r.files))).Out -split "`n" | Where-Object { $_ })
        if ($there.Count -eq 0) { continue }
        [void](New-Item -ItemType Directory -Force -Path (Split-Path $zip))
        Export-Commit $r.commit $there "$zip.part"
        Move-Item -LiteralPath "$zip.part" -Destination $zip
        $count.new_revisions++
    }
}

function Save-Data([hashtable]$Refs) {
    # The organised history: matches, teams, predictions and research, each file checked before it is used.
    if (-not $Refs.ContainsKey('refs/heads/history-archive')) { Write-Log 'GitHub has no history-archive branch yet. Data folders are filled once it does.' 'WARN'; return $null }
    $stage = Join-Path $script:Work 'data'
    [void](New-Item -ItemType Directory -Force -Path $stage)
    $index = @{ GIT_INDEX_FILE = (Join-Path $script:Work 'data.index') }
    $old = Join-Path $script:Work 'data.index.lock'; if (Test-Path -LiteralPath $old) { [IO.File]::Delete($old) }
    [void](Invoke-Git @('--git-dir', $script:Mirror, '--work-tree', $stage, 'checkout', '--force', 'refs/heads/history-archive', '--', '.') -Environment $index -TimeoutMinutes 60)
    $rows = (Read-Json (Join-Path $stage 'checksums.json')).files
    $superseded = Join-Path (Join-Path (Join-Path $script:Root 'Historical-Archive') 'Superseded') $stamp
    foreach ($row in $rows.PSObject.Properties) {
        $name, $want = $row.Name, $row.Value.sha256
        $source = Join-Path $stage $name
        $top = ($name -split '/')[0]
        $match = @($script:Folders | Where-Object { $_ -ieq $top })
        $target = if ($match.Count) { Join-Path (Join-Path $script:Root $match[0]) $name.Substring($top.Length + 1) } else { Join-Path (Join-Path $script:Root 'Historical-Archive') $name }
        if ((Test-Path -LiteralPath $target) -and (Get-Sha256 $target) -eq $want) { continue }
        if ((Get-Sha256 $source) -ne $want) { throw "Downloaded file does not match its SHA-256: $name" }
        [void](New-Item -ItemType Directory -Force -Path (Split-Path $target))
        if ((Test-Path -LiteralPath $target) -and $name -match '\.(jsonl|gz)$' -and -not (Test-StartsWith $source $target)) {
            $keep = Join-Path $superseded $name
            [void](New-Item -ItemType Directory -Force -Path (Split-Path $keep))
            Copy-Item -LiteralPath $target -Destination $keep
            Write-Log "$name changed in a way that is not just new lines. The earlier copy is in $keep" 'WARN'
        }
        Copy-Item -LiteralPath $source -Destination "$target.part" -Force
        if ((Get-Sha256 "$target.part") -ne $want) { throw "Copy does not match its SHA-256: $target" }
        Move-Item -LiteralPath "$target.part" -Destination $target -Force
        $count.data_files_updated++
        # A month that GitHub has compressed: put the open file aside so the same records are not here twice.
        if ($name -match '^(.*)\.\d{3}\.jsonl\.gz$') {
            $open = $target -replace '\.\d{3}\.jsonl\.gz$', '.jsonl'
            if ((Test-Path -LiteralPath $open) -and -not $rows.PSObject.Properties["$($Matches[1]).jsonl"]) {
                $keep = Join-Path $superseded "$($Matches[1]).jsonl"
                [void](New-Item -ItemType Directory -Force -Path (Split-Path $keep))
                Move-Item -LiteralPath $open -Destination $keep
            }
        }
    }
    Copy-Item -LiteralPath (Join-Path $stage 'checksums.json') -Destination (Join-Path (Join-Path $script:Root 'Historical-Archive') 'checksums.json') -Force
    return $Refs['refs/heads/history-archive']
}

function Save-Configuration {
    $paths = @('.streamlit', '.github', '.devcontainer', 'requirements.txt', 'research-requirements.txt', 'pwa', 'archive/versions/registry.json')
    $list = (Invoke-Git (@('--git-dir', $script:Mirror, 'ls-tree', 'refs/heads/main', '--') + $paths)).Out
    $there = @($list -split "`n" | Where-Object { $_ } | ForEach-Object { ($_ -split "`t", 2)[1] })
    $sha = [Security.Cryptography.SHA256]::Create()
    $id = ([BitConverter]::ToString($sha.ComputeHash($script:Utf8.GetBytes($list))) -replace '-', '').Substring(0, 12).ToLowerInvariant(); $sha.Dispose()
    $folder = Join-Path $script:Root 'Website-Configuration'
    if (@(Get-ChildItem -LiteralPath $folder -Filter "*_$id.zip").Count) { return }
    $zip = Join-Path $folder ('{0}_{1}.zip' -f $started.ToString('yyyyMMdd'), $id)
    Export-Commit 'refs/heads/main' $there "$zip.part"
    Move-Item -LiteralPath "$zip.part" -Destination $zip
}

function Save-Bundle([string]$Path, [string]$Exclude) {
    # A single file that git can restore from, independent of the copy in GitHub-Mirror.
    if (-not $Exclude) { $made = Invoke-Git @('--git-dir', $script:Mirror, 'bundle', 'create', "$Path.part", '--all') -TimeoutMinutes 120 }
    else {
        $made = Invoke-Git @('--git-dir', $script:Mirror, 'bundle', 'create', "$Path.part", '--all', '--stdin') -InputText $Exclude -TimeoutMinutes 60 -AllowFailure
        if ($made.Code -ne 0) {
            if (Test-Path -LiteralPath "$Path.part") { [IO.File]::Delete("$Path.part") }
            if ($made.Err -match 'empty bundle') { return $false }
            throw "Recovery file could not be made: $($made.Err)"
        }
    }
    [void](Invoke-Git @('--git-dir', $script:Mirror, 'bundle', 'verify', '--quiet', "$Path.part") -TimeoutMinutes 60)
    Move-Item -LiteralPath "$Path.part" -Destination $Path
    Save-Text "$Path.sha256" ("{0}  {1}`n" -f (Get-Sha256 $Path), (Split-Path $Path -Leaf))
    $lines = (Invoke-Git @('--git-dir', $script:Mirror, 'for-each-ref', '--format=^%(objectname)')).Out -split "`n" | Sort-Object -Unique
    Save-Text (Join-Path $script:Recovery 'last-recovery-point.txt') (($lines -join "`n") + "`n")
    return $true
}

function Save-RecoveryPoint {
    # A full one each month and the day's changes every day. Restoring uses one full file and the days after it.
    $full = Join-Path $script:Recovery ('full-{0}.bundle' -f $started.ToString('yyyy-MM'))
    if (-not (Test-Path -LiteralPath $full)) {
        if (Save-Bundle $full $null) { Write-Log "Full recovery file saved: $(Split-Path $full -Leaf), $([Math]::Round((Get-Item -LiteralPath $full).Length / 1MB)) MB" }
        return
    }
    $folder = Join-Path $script:Recovery 'daily'
    [void](New-Item -ItemType Directory -Force -Path $folder)
    $day = Join-Path $folder ($started.ToString('yyyy-MM-dd') + '.bundle')
    if ((Test-Path -LiteralPath $day) -or (Get-Item -LiteralPath $full).LastWriteTimeUtc.Date -eq $started.Date) { return }
    if (Save-Bundle $day ([IO.File]::ReadAllText((Join-Path $script:Recovery 'last-recovery-point.txt')))) { Write-Log "Daily recovery file saved: $(Split-Path $day -Leaf)" }
}

$code = 1; $problem = $null; $main = $null; $data = $null
try {
    if (-not $script:Git) { throw 'Git is not installed. Install it once with: winget install --id Git.Git -e   Then run this again.' }
    $free = (Get-FreeBytes $script:Root) / 1GB
    if ($free -lt $StopBelowGB) { throw ('Only {0:N1} GB free on this drive. Nothing was downloaded. Make room and run the backup again.' -f $free) }
    if ($free -lt $WarnBelowGB) { Write-Log ('{0:N1} GB free on this drive. Plan for more room.' -f $free) 'WARN' }
    [void](New-Item -ItemType Directory -Force -Path $script:Work)
    Write-Log "Backup of $Repository to $($script:Root)"
    try { [void](Invoke-WithRetry 'Reaching GitHub' { Invoke-Git @('ls-remote', '--exit-code', $Repository, 'refs/heads/main') -TimeoutMinutes 3 }) }
    catch { $code = 3; throw "GitHub could not be reached, so nothing changed. The next run catches up. $($_.Exception.Message)" }
    $refs = Update-Mirror
    $main = $refs['refs/heads/main']
    Write-Log "Repository copied: $($refs.Count) branches, main at $($main.Substring(0, 10))"
    Save-Versions
    $data = Save-Data $refs
    Save-Configuration
    Save-RecoveryPoint
    $code = 0
} catch {
    if ($code -ne 3) { $code = 1 }
    $problem = $_.Exception.Message
    Write-Log $problem 'ERROR'
    if ($_.ScriptStackTrace) { Write-Log $_.ScriptStackTrace 'ERROR' }
}
$ended = [DateTime]::UtcNow
$result = [ordered]@{ finished_at_utc = $ended.ToString('o'); ok = ($code -eq 0); exit_code = $code; seconds = [int]($ended - $started).TotalSeconds; main_commit = $main; data_commit = $data
    free_gb = [Math]::Round((Get-FreeBytes $script:Root) / 1GB, 1); warnings = $script:Warnings.Count; problem = $problem }
foreach ($k in $count.Keys) { $result[$k] = $count[$k] }
Save-Text (Join-Path $script:Logs 'last-run.json') (ConvertTo-Json $result)
if ($code -eq 0) { Save-Text (Join-Path $script:Logs 'last-success.json') (ConvertTo-Json $result) }
$csv = Join-Path $script:Logs 'history.csv'
if (-not (Test-Path -LiteralPath $csv)) { [IO.File]::WriteAllText($csv, ((@($result.Keys) -join ',') + "`r`n"), $script:Utf8) }
[IO.File]::AppendAllText($csv, ((@($result.Values) | ForEach-Object { '"' + ([string]$_ -replace '"', "'" -replace '[\r\n]+', ' ') + '"' }) -join ',') + "`r`n", $script:Utf8)
if ($code -eq 0) { Write-Log ("Finished in {0} seconds. New versions {1}, data files updated {2}, warnings {3}." -f $result.seconds, $count.new_versions, $count.data_files_updated, $script:Warnings.Count) }
$lock.Dispose()
exit $code
