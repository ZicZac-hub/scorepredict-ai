# ZicZac backup for Windows

Copies the whole project from GitHub to `C:\ZicZac-Backup` every hour. It only downloads. Nothing on the PC is ever sent to GitHub, and the website keeps working when the PC is off.

You need Windows 10 or 11, 20 GB of free space, and Git.

## Set it up

1. Install Git, if you do not have it. Open PowerShell and run `winget install --id Git.Git -e`.
2. Put this folder anywhere on the PC, for example in Downloads. If it came as a zip file, right-click it and choose **Extract All** first.
3. Double-click **Install.cmd** and allow it when Windows asks.

It creates the folders, sets up a task called "ZicZac Backup" in Task Scheduler, runs the first backup and checks it. The first backup can take 10 to 40 minutes. You are done when the last line says **The backup is complete and can be restored.** Until you have seen that line, treat the PC backup as not working.

If Windows shows "Windows protected your PC", choose **More info**, then **Run anyway**.

## What happens after that

* It runs every 60 minutes, when Windows starts and when you sign in.
* If the PC was off, the next run downloads everything it missed.
* Only new data is downloaded. Every file is checked against its SHA-256 before it is used.
* If the connection drops, it tries five times with longer waits. An interrupted run is picked up by the next one.
* Two backups never run at the same time.
* Nothing already saved is deleted, also when it disappears from GitHub. If a branch is rewritten on GitHub, the earlier history is kept.

## Folders

| Folder | What is in it |
| --- | --- |
| `Source-Code` | One read-only folder per version: `V1` to `V64` and every later one |
| `GitHub-Mirror` | The complete repository: every branch, tag, pull request and commit, with all original data files |
| `Finished-Matches`, `Football-Data`, `Team-History` | Matches, statistics, line-ups, injuries, price lists and teams |
| `Prediction-History`, `AI-Agent-Research`, `Training-Data` | Picks and results per engine, agents' findings, fitted weights |
| `Historical-Archive` | SHA-256 lists, later changes to each version, and earlier copies of replaced files |
| `Website-Configuration` | The app's settings and workflows each time they changed. No passwords |
| `Recovery` | One full recovery file a month and one a day with that day's changes |
| `Backup-Logs` | A log per run, `history.csv`, `last-success.json` |
| `Scripts` | These scripts |

The full recovery file adds about 0.5 GB a month. Move older ones to another drive when you need room. The backup warns below 20 GB free and stops below 3 GB.

## Check it

Open PowerShell and run these. The first one checks every file.

```powershell
cd C:\ZicZac-Backup\Scripts
powershell -ExecutionPolicy Bypass -File .\Test-ZicZacBackup.ps1 -Online
Get-ScheduledTaskInfo -TaskName 'ZicZac Backup'
```

Back up now instead of waiting: `Start-ScheduledTask -TaskName 'ZicZac Backup'`

## Get something back

Restoring always writes to a new folder.

```powershell
cd C:\ZicZac-Backup\Scripts
powershell -ExecutionPolicy Bypass -File .\Restore-ZicZac.ps1 -List
powershell -ExecutionPolicy Bypass -File .\Restore-ZicZac.ps1 -Version V63 -To D:\Restored-V63
powershell -ExecutionPolicy Bypass -File .\Restore-ZicZac.ps1 -Everything -To D:\Restored-project
```

Add `-FromRecoveryFiles` to the last one to rebuild from `Recovery` alone.

## Stop it

`powershell -ExecutionPolicy Bypass -File .\Install-ZicZacBackup.ps1 -Remove` removes the task. The backup stays.

## If something goes wrong

| Message | What to do |
| --- | --- |
| Git is needed | Install Git, open a new window, and run Install.cmd again |
| GitHub could not be reached | Check the internet connection. The next run catches up |
| Only … GB free | Make room, or move old `full-*.bundle` files from `Recovery` to another drive |
| A version tag was changed on GitHub | Someone moved a tag. Your original is safe here. Find out why |
| The history of … was rewritten | The earlier history is kept in `GitHub-Mirror`. Find out who did it |
