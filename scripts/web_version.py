"""Give every page file an address that changes with its content, and name the released page in ``version.txt``.

    python scripts/web_version.py           write the addresses in matchday_web/index.html and version.txt
    python scripts/web_version.py --check   exit 1 when they do not match the files

A browser keeps ``app.js?v=...`` for as long as the address stays the same. Until 28 December 2026 that address was
raised by hand and was forgotten for the V65 release. ``version.txt`` also shows which page the running site serves.
"""
import hashlib
from pathlib import Path
import re
import sys

WEB = Path(__file__).resolve().parents[1] / "matchday_web"
TAG = re.compile(r'((?:src|href)=")([\w.-]+\.(?:js|css))\?v=[\w.-]+(")')


def built(web=WEB):
    """(index.html, version.txt) as they must be for the files beside them."""
    sha = lambda name: hashlib.sha256((web / name).read_bytes()).hexdigest()[:12]                  # noqa: E731
    page = TAG.sub(lambda m: f"{m[1]}{m[2]}?v={sha(m[2])}{m[3]}", (web / "index.html").read_text(encoding="utf-8"))
    names = sorted({m[2] for m in TAG.finditer(page)})
    return page, "ZicZac page files\n" + "".join(f"{name} {sha(name)}\n" for name in names)


def main(argv):
    page, version = built()
    if "--check" in argv:
        ok = (WEB / "index.html").read_text(encoding="utf-8") == page and (WEB / "version.txt").exists() and (WEB / "version.txt").read_text(encoding="utf-8") == version
        print("the page addresses match the files" if ok else "run: python scripts/web_version.py")
        return 0 if ok else 1
    (WEB / "index.html").write_text(page, encoding="utf-8")
    (WEB / "version.txt").write_text(version, encoding="utf-8")
    print(version, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
