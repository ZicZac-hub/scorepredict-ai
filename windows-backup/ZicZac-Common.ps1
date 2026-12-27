# Shared parts of the ZicZac Windows backup. Works in Windows PowerShell 5.1 and PowerShell 7.
# Nothing here can write to GitHub: no function calls "git push", and the copy's push address is a dead end.

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$script:Folders = @('Source-Code', 'GitHub-Mirror', 'Football-Data', 'Finished-Matches', 'Team-History', 'Prediction-History',
    'AI-Agent-Research', 'Training-Data', 'Historical-Archive', 'Website-Configuration', 'Backup-Logs', 'Recovery')
$script:Utf8 = New-Object System.Text.UTF8Encoding($false)
$script:LogFile = $null
$script:Warnings = New-Object System.Collections.Generic.List[string]

function Write-Log([string]$Text, [string]$Level = 'INFO') {
    $line = '{0} {1,-5} {2}' -f [DateTime]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss'), $Level, $Text
    if ($Level -eq 'WARN') { $script:Warnings.Add($Text) }
    if ($script:LogFile) { [IO.File]::AppendAllText($script:LogFile, $line + "`r`n", $script:Utf8) }
    Write-Host $line
}

function Save-Text([string]$Path, [string]$Text) {
    # Written beside the target first, so a power cut never leaves half a file under the real name.
    $part = "$Path.part"
    [IO.File]::WriteAllText($part, $Text, $script:Utf8)
    Move-Item -LiteralPath $part -Destination $Path -Force
}

function Get-Sha256([string]$Path) {
    $sha = [Security.Cryptography.SHA256]::Create()
    $stream = [IO.File]::Open($Path, 'Open', 'Read', 'Read')
    try { return ([BitConverter]::ToString($sha.ComputeHash($stream)) -replace '-', '').ToLowerInvariant() }
    finally { $stream.Dispose(); $sha.Dispose() }
}

function Test-StartsWith([string]$NewFile, [string]$OldFile) {
    # True when the old file is the beginning of the new one: a list that grew, so nothing old is lost.
    $a = [IO.File]::OpenRead($OldFile); $b = [IO.File]::OpenRead($NewFile)
    try {
        if ($a.Length -gt $b.Length) { return $false }
        $x = New-Object byte[] 65536; $y = New-Object byte[] 65536
        while (($n = $a.Read($x, 0, $x.Length)) -gt 0) {
            $got = 0
            while ($got -lt $n) { $m = $b.Read($y, $got, $n - $got); if ($m -le 0) { return $false }; $got += $m }
            if ([Convert]::ToBase64String($x, 0, $n) -cne [Convert]::ToBase64String($y, 0, $n)) { return $false }
        }
        return $true
    } finally { $a.Dispose(); $b.Dispose() }
}

function ConvertTo-Argument([string]$Value) {
    if ($Value -ne '' -and $Value -notmatch '[\s"]') { return $Value }
    $v = [regex]::Replace($Value, '(\\*)"', '$1$1\"')
    return '"' + [regex]::Replace($v, '(\\+)$', '$1$1') + '"'
}

function Invoke-Git([string[]]$Arguments, [int]$TimeoutMinutes = 30, [string]$InputText = $null, [hashtable]$Environment = @{}, [switch]$AllowFailure) {
    # Git is started directly, because PowerShell 5.1 treats its progress messages as errors.
    $all = @('-c', 'core.autocrlf=false', '-c', 'core.eol=lf', '-c', 'core.longpaths=true', '-c', 'core.quotepath=false') + $Arguments
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $script:Git
    $info.Arguments = ($all | ForEach-Object { ConvertTo-Argument $_ }) -join ' '
    $info.UseShellExecute = $false; $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true; $info.RedirectStandardError = $true; $info.RedirectStandardInput = $true
    $info.StandardOutputEncoding = $script:Utf8; $info.StandardErrorEncoding = $script:Utf8
    $info.EnvironmentVariables['GIT_TERMINAL_PROMPT'] = '0'
    foreach ($k in $Environment.Keys) { $info.EnvironmentVariables[$k] = [string]$Environment[$k] }
    $p = [Diagnostics.Process]::Start($info)
    $out = $p.StandardOutput.ReadToEndAsync(); $err = $p.StandardError.ReadToEndAsync()
    if ($InputText) { $bytes = $script:Utf8.GetBytes($InputText); $p.StandardInput.BaseStream.Write($bytes, 0, $bytes.Length) }
    $p.StandardInput.Close()
    if (-not $p.WaitForExit($TimeoutMinutes * 60000)) {
        try { $p.Kill() } catch { Write-Verbose 'already ended' }
        throw "git $($Arguments[0]) took longer than $TimeoutMinutes minutes and was stopped"
    }
    $p.WaitForExit()
    $result = New-Object psobject -Property @{ Code = $p.ExitCode; Out = $out.Result.TrimEnd("`r", "`n"); Err = $err.Result.Trim() }
    $p.Dispose()
    if ($result.Code -ne 0 -and -not $AllowFailure) {
        $why = $result.Err; if ($why.Length -gt 600) { $why = $why.Substring($why.Length - 600) }
        throw "git $($Arguments[0]) failed ($($result.Code)): $why"
    }
    return $result
}

function Find-Git {
    $cmd = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return $cmd.Source }
    foreach ($base in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $(if ($env:LOCALAPPDATA) { Join-Path $env:LOCALAPPDATA 'Programs' }))) {
        if ($base) { $exe = Join-Path $base 'Git\cmd\git.exe'; if (Test-Path -LiteralPath $exe) { return $exe } }
    }
    return $null
}

function Get-FreeBytes([string]$Path) {
    return ([IO.DriveInfo]([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($Path)))).AvailableFreeSpace
}

function Expand-Zip([string]$Zip, [string]$Folder) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    if (-not (Test-Path -LiteralPath $Folder)) { [void](New-Item -ItemType Directory -Path $Folder) }
    [IO.Compression.ZipFile]::ExtractToDirectory($Zip, $Folder)
}

function Get-RelativeName([string]$Folder, [string]$Path) {
    return $Path.Substring($Folder.TrimEnd('\', '/').Length + 1).Replace('\', '/')
}

function Read-Json([string]$Path) { return [IO.File]::ReadAllText($Path, $script:Utf8) | ConvertFrom-Json }

function Initialize-Paths([string]$Root) {
    $script:Root = [IO.Path]::GetFullPath($Root)
    $script:Mirror = Join-Path (Join-Path $script:Root 'GitHub-Mirror') 'scorepredict-ai.git'
    $script:Logs = Join-Path $script:Root 'Backup-Logs'
    $script:Recovery = Join-Path $script:Root 'Recovery'
    $script:Work = Join-Path $script:Recovery '_working'
    $script:Git = Find-Git
}
