"""The permanent register of software versions.

    python -m archive_tools.versions --write          add versions that are not registered yet, and new revisions
    python -m archive_tools.versions --check          recompute what can be recomputed and compare (exit 1 on a difference)
    python -m archive_tools.versions --tags           print "tag commit" for every version

The code itself stays in git: a version is a tag on the commit that held it, so nothing is copied. Beside each tag
is a manifest (what the version was, its files with SHA-256, what changed, its tests, its known limits).

* A manifest is written once. A later change to a version's own files becomes a line in ``revisions.jsonl``.
* A version that cannot be found is listed under ``missing``. Nothing is made up for it.
* A new version registers itself: when main gains a file such as ``v65_model.py`` or ``V65_NOTES.md``.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from .known_versions import KNOWN, LABEL, MISSING, NOT_VERSIONS

REPO = Path(__file__).resolve().parents[1]
FOLDER = Path("archive/versions")
REPOSITORY = "ZicZac-hub/scorepredict-ai"
TAG = "version/"
SCHEMA = 1
#: A path part that starts with a version label: v63_double.py, V52_1_UPGRADE.md, test_v64_model.py, v44-x.yml, v64/
OWN = re.compile(r"(?:^|/)(?:test_)?(?:zz_agent_)?v(\d{1,3})(?:[_-](\d{1,2})(?=[_\-./]))?(?=[_\-./])", re.I)
#: New versions announce themselves with an engine file or notes at the top of the repository.
ANNOUNCED = re.compile(r"^v(\d{1,3})(?:_(\d{1,2})(?=_))?_[a-z0-9_]*\.(?:py|md)$", re.I)
SETTINGS = re.compile(r"(?:weights|params|registration|calibration|protocol|rules|model_file)[^/]*\.json$", re.I)
LIMIT_HEADING = re.compile(r"limit|weak|not proven|unproven|caveat|remain|does not|risk|honest", re.I)
SECRET_FILES = re.compile(r"(?:^|/)(?:\.env|secrets\.toml|.*\.pem|.*\.key|credentials[^/]*)$", re.I)


def git(*args, cwd=REPO, check=True, binary=False):
    done = subprocess.run(["git", *args], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if check and done.returncode:
        raise RuntimeError(f"git {args[0]}: {done.stderr.decode(errors='replace').strip()[:300]}")
    return done.stdout if binary else done.stdout.decode("utf-8", "replace").strip()


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=False) + "\n"


def sort_key(version):
    """V9 < V52 < V52.1 < V52.10, and V51 < V51-v2."""
    return tuple(int(n) for n in re.findall(r"\d+", version)) + (0,) * (3 - len(re.findall(r"\d+", version)))


def number(version):
    """The label its files carry: V51-v4 lives in the v51 files."""
    return version.split("-", 1)[0]


def label_of(path):
    """Which version's own file is this? None for shared code."""
    found = OWN.search(path)
    if not found:
        return None
    major, minor = found.groups()
    return f"V{int(major)}" + (f".{int(minor)}" if minor else "")


def resolve(ref, cwd=REPO):
    """A commit from a hash, a branch of the origin, or either with ``^``."""
    base, up = (ref[:-1], "^") if ref.endswith("^") else (ref, "")
    for name in (base, f"refs/remotes/origin/{base}"):
        got = git("rev-parse", "--verify", "--quiet", f"{name}{up}^{{commit}}", cwd=cwd, check=False)
        if got:
            return got
    raise RuntimeError(f"commit not found: {ref}")


@functools.lru_cache(maxsize=4)
def tree(commit, cwd=REPO):
    """{path: blob} of a commit without the data folder."""
    out = {}
    for row in git("ls-tree", "-r", "-z", commit, cwd=cwd).split("\0"):
        if row:
            meta, path = row.split("\t", 1)
            if not path.startswith("data/"):
                out[path] = meta.split()[2]
    return out


def data_settings(commit, version, cwd=REPO):
    """The version's saved weights, registrations and calibration files inside data/ at that commit."""
    want, out = number(version), []
    names = git("ls-tree", "-r", "-z", "--name-only", commit, "--", "data/zz_agents", "data/v47_pro_five/exact_rules.json",
                *[f"data/{p}" for p in _tops(commit, want, cwd)], cwd=cwd).split("\0")
    for path in names:
        if path and SETTINGS.search(path) and "/weights_history/" not in path and label_of(path) == want:
            out.append(path)
    if want in ("V47", "V47.2", "V47.3", "V47.4", "V47.6", "V48") and "data/v47_pro_five/exact_rules.json" in names:
        out.append("data/v47_pro_five/exact_rules.json")
    return sorted(set(out))


def _tops(commit, version, cwd):
    want = version.lower().replace(".", "_")
    out = []
    for parent in ("data", "data/v47_pro_five"):
        for name in git("ls-tree", "--name-only", f"{commit}:{parent}", cwd=cwd, check=False).splitlines():
            if re.match(rf"{want}(?![0-9])", name, re.I):
                out.append(f"{parent}/{name}"[5:])
    return out


def limits_in(text):
    """Limits the version's own notes state: bullets and first lines under a matching heading, word for word."""
    out, inside = [], False
    for line in text.splitlines():
        if line.startswith("#"):
            inside = bool(LIMIT_HEADING.search(line))
            continue
        item = re.match(r"\s*(?:[-*]|\d+\.)\s+(.*)", line)
        if inside and item and len(item.group(1)) > 12:
            out.append(item.group(1).strip()[:400])
    return out[:25]


def opening(text):
    """The first real sentence or two of a version's own notes, used when the method list has no entry for it."""
    for block in re.split(r"\n\s*\n", text):
        block = " ".join(x.strip() for x in block.splitlines())
        if len(block) > 40 and not re.match(r"[#>|`<*-]|\d+\.|!\[", block):
            return re.sub(r"\*\*|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or "", block)[:420]
    return None


def _files(paths, blobs, cwd):
    out = []
    for path in sorted(paths):
        body = git("cat-file", "blob", blobs[path], cwd=cwd, binary=True)
        out.append({"path": path, "bytes": len(body), "sha256": sha256(body)})
    return out


def _method(version):
    try:
        sys.path.insert(0, str(REPO))
        import method_registry
    except Exception:  # noqa: BLE001  the catalogue only adds a description
        return {}
    finally:
        sys.path.pop(0)
    wanted = {version, version.replace("-v", " v"), version + " challengers"} | ({"V51 v1"} if version == "V51" else set())
    if version in ("V47.3", "V47.4"):
        wanted.add("V47.3-4")
    if version == "V47.6":
        wanted.add("V47.6+")
    for row in method_registry.METHODS:
        if row["id"] in wanted:
            return row
    return {}


def manifest(version, first, commit, basis, note, previous, cwd=REPO, checks=None, now=None):
    """Everything that can be read from the commit itself. ``previous`` is the version released before it."""
    blobs = tree(commit, cwd)
    method, want = _method(version), number(version)
    own = {p for p in blobs if label_of(p) == want}
    if not own and "." in want:                     # V47.3 changed V47's files and has none of its own
        own = {p for p in blobs if label_of(p) == want.split(".")[0]}
    shared = {p for p in method.get("sources", ()) if p in blobs} - own
    code = {p for p in own if p.endswith(".py") and "test" not in p.rsplit("/", 1)[-1][:5]} | {p for p in shared if p.endswith(".py")}
    notes = {p for p in own | shared if p.endswith(".md")}
    tests = {p for p in own if p.rsplit("/", 1)[-1].startswith("test_")}
    flows = {p for p in own if p.startswith(".github/workflows/")}
    rest = own - code - notes - tests - flows
    limits, summary = {}, method.get("summary")
    for path in sorted(notes):
        summary = summary or opening(git("cat-file", "blob", blobs[path], cwd=cwd))
        found = limits_in(git("cat-file", "blob", blobs[path], cwd=cwd))
        if found:
            limits[path] = found
    # Several versions were described a day after their code: say so instead of leaving the entry bare.
    later = sorted(p for p in tree(MAIN(cwd), cwd) if p.endswith(".md") and label_of(p) == want and p not in blobs)
    if not summary and later:
        summary = opening(git("show", f"{MAIN(cwd)}:{later[0]}", cwd=cwd))
    settings = [{"path": p, "sha256": sha256(git("show", f"{commit}:{p}", cwd=cwd, binary=True))} for p in data_settings(commit, version, cwd)]
    need = {p: git("cat-file", "blob", blobs[p], cwd=cwd).splitlines() for p in ("requirements.txt", "research-requirements.txt") if p in blobs}
    subject = git("log", "-1", "--format=%s", commit, cwd=cwd)
    pull = re.search(r"(?:#|pull request #)(\d+)", subject)
    out = {
        "schema": SCHEMA, "version": version, "tag": TAG + version, "commit": commit,
        "commit_time_utc": _utc(git("log", "-1", "--format=%cI", commit, cwd=cwd)), "commit_subject": subject,
        "pull_request": int(pull.group(1)) if pull else None,
        "first_commit": resolve(first, cwd) if first else None, "identified_by": basis, "note": note,
        "summary": summary, "stages": method.get("stages") or [], "ai_use": method.get("ai"),
        "source_tree": {"git_tree": git("rev-parse", f"{commit}^{{tree}}", cwd=cwd), "files_without_data": len(blobs)},
        "own_code": _files(code, blobs, cwd), "own_notes": _files(notes, blobs, cwd), "own_tests": _files(tests, blobs, cwd),
        "own_workflows": _files(flows, blobs, cwd), "other_own_files": _files(rest, blobs, cwd),
        "saved_settings": settings, "dependencies": need,
        "website_files": sorted(p for p in blobs if p.startswith("matchday_web/") and p.count("/") == 1 or p in ("app.py", "matchday_site.py")),
        "workflows": sorted(p for p in blobs if p.startswith(".github/workflows/")),
        "known_limits_from_its_notes": limits, "notes_added_later": later,
        "changes": changes(previous, commit, cwd), "checks_on_commit": checks,
        "deployment": {"how": "Streamlit serves the main branch, so a version is live code from the time its commit reached main.",
                       "on_main_from_utc": on_main(commit, cwd)},
        "recorded_at_utc": _utc((now or datetime.now(timezone.utc)).isoformat()),
    }
    if any(SECRET_FILES.search(p) for p in blobs):
        out["warning"] = "A file with a name used for secrets exists in this commit."
    return out


def _utc(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc).isoformat(timespec="seconds")


def reached_main(commit, cwd=REPO):
    """(position, time) of the first commit on main that contains this one."""
    chain = main_line(cwd)
    if commit in chain:
        return chain[commit]
    inside = [chain[c] for c in git("rev-list", "--ancestry-path", f"{commit}..{MAIN(cwd)}", cwd=cwd).split() if c in chain]
    return min(inside) if inside else (None, None)


def on_main(commit, cwd=REPO):
    return reached_main(commit, cwd)[1]


def MAIN(cwd=REPO):  # noqa: N802
    for ref in ("refs/remotes/origin/main", "refs/heads/main"):
        if git("rev-parse", "--verify", "--quiet", ref, cwd=cwd, check=False):
            return ref
    return "HEAD"


_LINE = {}


def main_line(cwd=REPO):
    """{commit: (position, time)} of main's own commits, oldest first."""
    tip = git("rev-parse", MAIN(cwd), cwd=cwd)
    if _LINE.get("tip") != (str(cwd), tip):
        rows = git("log", "--first-parent", "--reverse", "--format=%H %cI", tip, cwd=cwd).splitlines()
        _LINE.update(tip=(str(cwd), tip), chain={r.split()[0]: (i, _utc(r.split()[1])) for i, r in enumerate(rows)})
    return _LINE["chain"]


def changes(previous, commit, cwd=REPO):
    """Code changes since the version released before it. Saved data is left out."""
    if not previous:
        return {"since": None, "note": "The first version."}
    span = f"{previous['commit']}..{commit}"
    rows = [r.split("\t") for r in git("diff", "--name-status", "--no-renames", previous["commit"], commit, "--", ".", ":(exclude)data", cwd=cwd).splitlines()]
    names = {k: [r[1] for r in rows if r[0] == k] for k in "AMD"}
    log = [s for s in git("log", "--format=%h %s", "--no-merges", span, "--", ".", ":(exclude)data", ":(exclude)archive", cwd=cwd).splitlines()]
    return {"since": previous["version"], "added": names["A"], "changed": names["M"], "removed": names["D"],
            "commits": log[:120], "commits_total": len(log), "fixes": [s for s in log if re.search(r"\b(fix|repair|correct)", s, re.I)][:60],
            "compare": f"https://github.com/{REPOSITORY}/compare/{previous['commit'][:12]}...{commit[:12]}"}


def github_checks(commit):
    """What GitHub's own checks said about the commit. None when they cannot be read."""
    if os.environ.get("ARCHIVE_OFFLINE"):
        return None
    try:
        done = subprocess.run(["gh", "api", f"repos/{REPOSITORY}/commits/{commit}/check-runs?per_page=100"],
                              capture_output=True, text=True, timeout=60)
        rows = json.loads(done.stdout)["check_runs"] if done.returncode == 0 else None
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None
    if rows is None:
        return None
    return [{"name": r["name"], "conclusion": r["conclusion"], "finished_at": r["completed_at"]} for r in sorted(rows, key=lambda r: r["name"])]


def load(root=REPO):
    path = Path(root) / FOLDER / "registry.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema": SCHEMA, "versions": []}


def discover(known, cwd=REPO):
    """Versions main has gained since the register was written: [(version, first commit, release commit)]."""
    have = {number(v) for v in known}
    found = {}
    for name in git("ls-tree", "--name-only", MAIN(cwd), cwd=cwd).splitlines():
        got = ANNOUNCED.match(name)
        if got:
            label = f"V{int(got.group(1))}" + (f".{int(got.group(2))}" if got.group(2) else "")
            if label not in have:
                found.setdefault(label, []).append(name)
    highest = max((sort_key(v)[0] for v in have), default=0)
    out = []
    for label, names in found.items():
        commits = git("log", "--first-parent", "-m", "--diff-filter=A", "--format=%H", MAIN(cwd), "--", *names, cwd=cwd).split()
        # Old numbers without an entry (a file named after a study, say) are left for a person to judge.
        if commits and sort_key(label)[0] >= highest:
            out.append((label, commits[-1], commits[-1]))
    return sorted(out, key=lambda row: sort_key(row[0]))


def revisions(versions, seen, cwd=REPO):
    """Later commits on main that changed a version's own files. ``seen`` holds (version, commit) already saved."""
    chain, out, placed = main_line(cwd), [], {}
    latest = {}                                     # V51-v6 owns later v51 changes, V51 none
    for row in versions:
        latest[number(row["version"])] = row
    log = git("log", "--first-parent", "-m", "--reverse", "--name-only", "--format=%x01%H%x02%s", MAIN(cwd), "--",
              ".", ":(exclude)data", ":(exclude)archive", cwd=cwd)
    for block in log.split("\x01")[1:]:
        head, _, body = block.partition("\n")
        commit, _, subject = head.partition("\x02")
        touched = {}
        for path in body.split("\n"):
            label = label_of(path.strip()) if path.strip() else None
            if label in latest:
                touched.setdefault(label, []).append(path.strip())
        for label, paths in touched.items():
            row = latest[label]
            released = placed.setdefault(row["version"], reached_main(row["commit"], cwd)[0])
            if released is not None and chain[commit][0] > released and commit != row["commit"] and (row["version"], commit) not in seen:
                out.append({"version": row["version"], "commit": commit, "time_utc": chain[commit][1], "subject": subject, "files": sorted(paths)})
    return out


def write(root=REPO, cwd=REPO, checks=github_checks, now=None, known=KNOWN):
    """Add what is missing. Existing manifests are never opened for writing."""
    root = Path(root)
    folder = root / FOLDER
    register = load(root)
    rows = {r["version"]: r for r in register["versions"]}
    wanted = [(v, f, r, b, n) for v, f, r, b, n in known if v not in rows]
    wanted += [(v, f, r, LABEL, "Registered automatically when its files reached main.") for v, f, r in discover([*rows, *(k[0] for k in known)], cwd)]
    # Released order decides which version is "the one before".
    resolved = [(*reached_main(resolve(r, cwd), cwd), sort_key(v), v, f, resolve(r, cwd), b, n) for v, f, r, b, n in wanted]
    late = float("inf")                             # a commit that never reached main sorts last
    resolved = sorted((late if place is None else place, key, when, *rest) for place, when, key, *rest in resolved)
    place = lambda r: (late if r["main_position"] is None else r["main_position"], sort_key(r["version"]))      # noqa: E731
    order = sorted(rows.values(), key=place)
    added = []
    for at, key, when, version, first, commit, basis, note in resolved:
        before = [r for r in order if place(r) < (at, key)]
        body = dump(manifest(version, first, commit, basis, note, before[-1] if before else None, cwd, checks(commit) if checks else None, now))
        path = folder / version / "manifest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "x", encoding="utf-8", newline="\n") as out:       # "x": an existing manifest is an error, never replaced
            out.write(body)
        row = {"version": version, "tag": TAG + version, "commit": commit, "on_main_from_utc": when, "main_position": None if at == late else at, "identified_by": basis,
               "manifest": f"{FOLDER.as_posix()}/{version}/manifest.json", "manifest_sha256": sha256(body.encode()),
               "settings": [s["path"] for s in json.loads(body)["saved_settings"]]}
        order.append(row)
        order.sort(key=place)
        added.append(version)
    log = folder / "revisions.jsonl"
    seen = {(r["version"], r["commit"]) for r in _lines(log)}
    fresh = revisions(sorted(order, key=lambda r: sort_key(r["version"])), seen, cwd)
    if fresh:
        with open(log, "a", encoding="utf-8", newline="\n") as out:
            out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in fresh)
    if added or fresh or not (folder / "registry.json").exists():
        counts = {}
        for r in _lines(log):
            counts[r["version"]] = counts.get(r["version"], 0) + 1
        register = {"schema": SCHEMA, "repository": REPOSITORY,
                    "rule": "One tag per version. A manifest is written once. Later changes to a version are in revisions.jsonl.",
                    "versions": [{**r, "revisions": counts.get(r["version"], 0)} for r in order],
                    "missing": [{"version": v, "reason": why} for v, why in MISSING],
                    "not_versions": [{"label": v, "reason": why} for v, why in NOT_VERSIONS]}
        _replace(folder / "registry.json", dump(register))
        _replace(folder / "README.md", table(register, root))
    return {"added": added, "revisions": len(fresh), "versions": len(order)}


def _lines(path):
    if not Path(path).exists():
        return []
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def _replace(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + ".part")
    part.write_text(text, encoding="utf-8", newline="\n")
    os.replace(part, path)


def table(register, root=REPO):
    out = ["# Version archive", "",
           "Every version found in the history, in the order it reached main. The code of a version is the git tag beside it. "
           "See [the guide](../../HISTORY_ARCHIVE.md) for how to restore one.", "",
           "| Version | On main from (UTC) | Tag | Later changes | What it was |", "| --- | --- | --- | ---: | --- |"]
    for r in register["versions"]:
        m = json.loads((Path(root) / r["manifest"]).read_text(encoding="utf-8"))
        what = (m["summary"] or m["commit_subject"]).replace("|", "/").strip()
        mark = "" if r["identified_by"] == LABEL else " (inferred)"
        out.append(f"| [{r['version']}]({r['version']}/manifest.json){mark} | {(r['on_main_from_utc'] or '')[:16].replace('T', ' ')} | "
                   f"`{r['tag']}` | {r['revisions']} | {what} |")
    out += ["", "## Not found", "", "These numbers have no code, notes or commits. They are gaps in the numbering or lost, and are recorded as missing.", ""]
    out += [f"* **{r['version']}**: {r['reason']}" for r in register["missing"]]
    out += ["", "## Labels that are not versions", ""] + [f"* **{r['label']}**: {r['reason']}" for r in register["not_versions"]]
    return "\n".join(out) + "\n"


def check(root=REPO, cwd=REPO, tags=False):
    """Problems found: manifests changed after writing, commits gone, files that no longer hash the same."""
    problems, register = [], load(root)
    for row in register["versions"]:
        path = Path(root) / row["manifest"]
        if not path.exists():
            problems.append(f"{row['version']}: the manifest is gone")
            continue
        body = path.read_bytes()
        if sha256(body) != row["manifest_sha256"]:
            problems.append(f"{row['version']}: the manifest was changed after it was written")
        m = json.loads(body)
        if git("cat-file", "-t", row["commit"], cwd=cwd, check=False) != "commit":
            problems.append(f"{row['version']}: commit {row['commit'][:10]} is not in this copy")
            continue
        for part in ("own_code", "own_notes", "own_tests", "own_workflows", "other_own_files", "saved_settings"):
            for item in m[part]:
                if sha256(git("show", f"{row['commit']}:{item['path']}", cwd=cwd, binary=True)) != item["sha256"]:
                    problems.append(f"{row['version']}: {item['path']} does not match its SHA-256")
        if tags:
            at = git("rev-parse", "--verify", "--quiet", f"refs/tags/{row['tag']}^{{commit}}", cwd=cwd, check=False)
            if at != row["commit"]:
                problems.append(f"{row['version']}: tag {row['tag']} " + ("is missing" if not at else "points to another commit"))
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="The register of software versions.")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--tags", action="store_true", help="print every tag with its commit")
    parser.add_argument("--with-tags", action="store_true", help="with --check: the tags must exist too")
    args = parser.parse_args(argv)
    if args.write:
        print(json.dumps(write()))
    if args.tags:
        for row in load()["versions"]:
            print(row["tag"], row["commit"])
    if args.check:
        problems = check(tags=args.with_tags)
        print("\n".join(problems) or f"{len(load()['versions'])} versions checked, no problem")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
