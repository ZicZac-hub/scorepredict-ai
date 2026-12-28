# Permanent archive and recovery

GitHub is the original. The Windows PC holds a second copy that only ever downloads. The website, the engines and the agents do not use the PC or the archive, so either can be missing without any effect on them.

No prediction method, weight, lock or result is changed by any of this.

## Where things are

| What | Where on GitHub | Where on the PC (`C:\ZicZac-Backup`) |
| --- | --- | --- |
| Live code and original data | `main` | `GitHub-Mirror` |
| Each version's code | Tags `version/V1` to `version/V65` and later | `Source-Code\V63` and so on |
| What each version was | [archive/versions](archive/versions/README.md) | `_MANIFEST.json` in each version folder |
| Later changes to a version | `archive/versions/revisions.jsonl` | `Historical-Archive\Version-Revisions` |
| Matches, teams, predictions, research | Branch [history-archive](https://github.com/ZicZac-hub/scorepredict-ai/tree/history-archive) | `Finished-Matches`, `Football-Data`, `Team-History`, `Prediction-History`, `AI-Agent-Research`, `Training-Data` |
| Files to rebuild everything from | | `Recovery` |

## Versions

A version is a git tag on the commit that held it, plus a manifest with its files and their SHA-256, what changed, its test results and the limits its own notes state. The code is not copied, because git already stores every commit once.

* A new version registers itself. When `main` gains a file such as `v65_model.py` or `V65_NOTES.md`, the workflow writes its manifest and tag.
* A manifest is written once. A later change to a version's own files adds a line to `revisions.jsonl`.
* V1 to V7, V46 and V61 carried no number in their commits. They were recognised from their descriptions or file names and are marked "inferred".
* V47.1 and V47.5 were never found and are listed as missing.
* V52.3, V52.4 and part of V52.5 reached `main` in one pull request, so V52.3 and V52.4 share a commit.

Look at an old version without changing anything: `git worktree add ../v55 version/V55`

### Tags GitHub refused

GitHub does not let an automation token tag a commit whose workflow files differ from today's. That applies to 13 old versions. They are saved: the register holds their commits, which are part of `main`, and the PC gets a folder for each. Only the label is missing. To add it, the owner runs this once in PowerShell and signs in to GitHub when asked:

```powershell
git clone --filter=blob:none --no-checkout https://github.com/ZicZac-hub/scorepredict-ai.git ziczac-tags
cd ziczac-tags
git tag version/V5 5b57e4a6b6bc7fa8bc9555b00aebb250d1fd5e54
git tag version/V8 f87ebaa1dfb5a4f6ec16fad929d228cdbea92b81
git tag version/V9 5ba981c02187a6df0a1c312b4dbbda634e17f54a
git tag version/V10 080e8b03a7564962cee271dc68838ceeaf3271e2
git tag version/V11 650658132371f450ae84452a8e21aaa51172facf
git tag version/V12 f646adeef4bcc11038cb67c83e38337363e57a3c
git tag version/V13 cfe36e97d55846797e232f815080ac7bc2a67106
git tag version/V14 eea87f0fc0f4d5c0f671e1c8667b046aef6e5495
git tag version/V15 575c893c09b0cd32d604c9e6dafb241253a939bd
git tag version/V21 e846173915a168443d25cdc0fd1a87ba0d29c251
git tag version/V22 e7eada6a97add3a38de1f85309466d939470f287
git tag version/V23 825f32513578c1fbedf37ef485847c405b3511ce
git tag version/V61 7d77b9d95b98f09bc4168004c52b7849f7ead0cf
git push origin --tags
```

### Keep tags from being moved

In the repository's Settings, open Rules, then Rulesets, and add a tag ruleset for `version/*` with "Restrict updates" and "Restrict deletions". Until then a moved tag makes the next archive run fail, so it is noticed but not prevented.

## Football and prediction history

The workflow [History archive](.github/workflows/history-archive.yml) runs every three hours and after each release. GitHub often starts timed runs hours late, so the agents' workflow also looks every 15 minutes and starts the archive when it is more than three hours old. It reads what is new on `main` and adds it to monthly files. A value that changes becomes a new line under the old one. A value no source reported stays empty.

* A checked result always beats a listed one. A disagreement is stored in `finished-matches/disagreements`.
* A "final score" dated before its own kickoff goes to `finished-matches/impossible` and is not counted.
* Each engine has its own folder. V63's doubles are in `prediction-history/doubles/V63`, V65's in `prediction-history/doubles/V65`, V64's in `prediction-history/shadow/V64`.
* Official days belong to V63 up to 28 December 2026 and to V65 from 29 December. A V65 record holds V63's complete lock and V64's grids inside it.
* `prediction-history/register` has V65's and V64's complete grids for every match, written before kickoff. `ai-agent-research` has the reports, reviews, price histories and match studies of all ten agents.
* Candidates that were not chosen are kept with the role "rejected candidate". Selection reasons and the inputs known at the time stay in the original record that `raw` points to.
* Every file under `data/` has its SHA-256 recorded. If a locked record is edited or deleted, an alert is saved and the storage page shows it.

Run it by hand: `gh workflow run history-archive.yml`. Stop it: set the repository variable `HISTORY_ARCHIVE_ENABLED` to `false`.

### Not available

Official league tables, coaches and the substitutes' bench are not collected by any part of the project, so there is nothing to archive. Half-time scores, line-ups, statistics and injuries exist only where the provider had them.

## Storage page

Open the app with `?view=storage` at the end of its address. It is locked until `ZICZAC_ADMIN_PASSWORD` is set in the app's Secrets on Streamlit. If only `ZICZAC_ACCESS_PASSWORD` is set, it asks for that one again.

The page cannot show the PC's last backup, because the PC never sends anything out. See `Backup-Logs\last-success.json` on the PC.

## Room on GitHub

GitHub recommends keeping a repository under 1 GB, strongly recommends staying under 5 GB, and refuses single files over 100 MB. The storage page warns at 1, 3 and 5 GB. Archive files are closed and compressed at 20 MB. Nothing is deleted automatically. If space runs short, the first step is to move closed years of `history-archive` to a second GitHub repository, which needs the owner's approval.

## Access and licences

The repository is public. Everything in it can be read by anyone, including the picks and V64's private lines. No password or API key is stored in it; those stay in GitHub's and Streamlit's secrets.

API-Football does not allow its data to be resold. Sportmonks allows storing it but not reselling it. Check their current terms before selling or publishing anything built from the archive.

A private repository has a monthly limit on GitHub Actions minutes, and this project runs around the clock. Making this repository private would use that up quickly, so move the data, not the workflows.

## Recovery

**A file or folder on `main` was damaged.** `git log -- <file>`, then `git checkout <commit> -- <file>`.

**A version is needed again.** On GitHub use its tag. On the PC: `.\Restore-ZicZac.ps1 -Version V63 -To D:\Restored-V63`

**The archive branch was damaged.** The workflow checks it before each run and stops if a file does not match. Go back to the last good commit of `history-archive`. The next run adds what is missing from there.

**The repository was deleted or rewritten.** On the PC:

1. `.\Restore-ZicZac.ps1 -Everything -To D:\Restored-project`. Add `-FromRecoveryFiles` if `GitHub-Mirror` is damaged as well.
2. Create an empty repository on GitHub.
3. In the restored folder: `git remote add new <address>`, then `git push new "refs/remotes/origin/*:refs/heads/*" --tags`.
4. Add the secrets and variables again in the repository's settings, and point Streamlit at the new repository. Secrets are never in a backup.

The PC backup is set up as described in [windows-backup](windows-backup/README.md).
