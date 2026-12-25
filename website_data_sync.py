"""Read-only-to-production-data GitHub mirror for the Streamlit website.

The deployed application checkout is never changed. Only the independent
temporary mirror is updated; no secrets or local application changes are sent.
"""
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

REMOTE = "https://github.com/ZicZac-hub/scorepredict-ai.git"
_MIRROR = None
# Research archives no page opens: 275,000 of 331,000 files. Copying them too ran past the time limit, so
# the site kept its first data for hours (24 Dec 2026: 10:50 am scores still shown at 5:43 pm).
UNUSED = ("data/prematch/rescores", "data/v47_pro_five/v51/cache_research", "data/v47_pro_five/v51/cache_live",
          "data/v47_pro_five/v51/evidence", "data/v47_pro_five/v51/evidence_research")


# The code goes with the data, so ``website_build`` reads a lock with the code that made it.
# The method list on the records page also looks for each method's own notes.
CODE = ("/*.py", "/*.md", "/research/*.json")
_CHOSEN = False           # the running code has applied its own list of files to the copy


def _choose_files(folder):
    global _CHOSEN
    _git("sparse-checkout", "set", "--no-cone", *CODE, "/data/", *(f"!/{name}/" for name in UNUSED), cwd=folder, timeout=300)
    _CHOSEN = True


def _remote_sha():
    remote = _git("ls-remote", REMOTE, "refs/heads/main", cwd=_MIRROR, timeout=20)
    sha = remote.split()[0] if remote else ""
    if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise RuntimeError("invalid remote revision")
    return sha


def changed():
    """Is there something newer on main than in the copy? One small question to GitHub, no download."""
    return _MIRROR is None or _remote_sha() != _git("rev-parse", "HEAD", cwd=_MIRROR)


def _git(*args, cwd=None, timeout=45):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    # Do not inherit repository-specific environment from the hosting process.
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        env.pop(name, None)
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=timeout).stdout.strip()


def snapshot():
    """Return (data path, checked UTC time). A failure never reports success.

    Called by the single website rebuild worker, not by every visitor. The
    first clone happens after the bundled snapshot has already been displayed.
    """
    global _MIRROR
    if _MIRROR is None:
        folder = Path(tempfile.mkdtemp(prefix="ziczac-website-data-"))
        try:
            _git("clone", "--depth=1", "--single-branch", "--branch", "main",
                 "--filter=blob:none", "--sparse", REMOTE, str(folder), timeout=90)
            _choose_files(folder)
            if not (folder / "data" / "v47_pro_five").is_dir():
                raise RuntimeError("published data not present")
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        _MIRROR = folder
    else:
        sha = _remote_sha()
        if sha != _git("rev-parse", "HEAD", cwd=_MIRROR):
            try:
                _git("fetch", "--depth=1", "origin", "main", cwd=_MIRROR, timeout=90)
                _git("reset", "--hard", "FETCH_HEAD", cwd=_MIRROR, timeout=90)
            except Exception:
                # A partial checkout must not be reused as a successful snapshot.
                shutil.rmtree(_MIRROR, ignore_errors=True)
                _MIRROR = None
                raise
    if not _CHOSEN:      # a copy taken over from the code that ran before this
        _choose_files(_MIRROR)
    if not (_MIRROR / "data" / "v47_pro_five").is_dir():
        raise RuntimeError("published data not present")
    return _MIRROR / "data", datetime.now(timezone.utc).isoformat()
