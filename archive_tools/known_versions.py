"""Where each past version is in the git history, worked out once by hand from the commits (27 Dec 2026).

``release`` is the commit that holds the finished version:

* up to V24 most versions were built from many small commits on main, so it is the last commit before the
  next version began;
* later versions arrived as one pull request, so it is that pull request's commit on main.

``basis`` says how the version was recognised. ``inferred`` means the code itself never carried the label.
New versions are not added here: ``versions.py`` finds them (see ``discover``).
"""

LABEL, INFERRED = "label in the commit", "inferred"

#  version   first commit   release commit  basis      note
KNOWN = (
    ("V1", "57337a6fe0", "983e124c5e", INFERRED, "The first engine had no number. Everything before the ten-match venue form of V2."),
    ("V2", "4f2ea1ad7f", "65d31c67df^", INFERRED, "Named afterwards in method_registry.py. Commit found from its description: ten-match venue form."),
    ("V3", "65d31c67df", "aa7de4bc1d^", INFERRED, "Named afterwards in method_registry.py. Commit found from its description: shrinkage to league averages."),
    ("V4", "aa7de4bc1d", "d1f389ce14^", INFERRED, "Named afterwards in method_registry.py. Commit found from its description: calendar recency."),
    ("V5", "d1f389ce14", "ce15917b50^", INFERRED, "Named afterwards in method_registry.py. Commit found from its description: extreme results count less."),
    ("V6", "ce15917b50", "archive/pre-reference-upgrade-v6-2026-11-13", INFERRED, "The project itself preserved this state on the branch archive/pre-reference-upgrade-v6-2026-11-13."),
    ("V7", "50192fc46a", "archive/pre-shared-ledger-v7-2026-11-13", INFERRED, "The project itself preserved this state on the branch archive/pre-shared-ledger-v7-2026-11-13."),
    ("V8", "b27b8a7122", "f293aaeec7^", LABEL, None),
    ("V9", "f293aaeec7", "18b6ebd0c4^", LABEL, None),
    ("V10", "18b6ebd0c4", "00cf0985fb^", LABEL, None),
    ("V11", "00cf0985fb", "6506581323", LABEL, "The code commits do not say V11. The notes that name it describe them."),
    ("V12", "e1be7fb2ef", "a342e0d722^", LABEL, None),
    ("V13", "a342e0d722", "29a531272e^", LABEL, None),
    ("V14", "29a531272e", "87f5c264ca^", LABEL, None),
    ("V15", "87f5c264ca", "9791baec80^", LABEL, None),
    ("V16", "9791baec80", "9791baec80", LABEL, None),
    ("V17", "ca5a180f0a", "ca5a180f0a", LABEL, None),
    ("V18", "053c2b2a46", "053c2b2a46", LABEL, None),
    ("V19", "3ad89ab9cb", "3ad89ab9cb", LABEL, None),
    ("V20", "8ed20ad80e", "f48fb15c13^", LABEL, None),
    ("V21", "f48fb15c13", "2d5fcbcf4c^", LABEL, None),
    ("V22", "2d5fcbcf4c", "147462ccc8^", LABEL, "A few V22 commits came after V23 had begun. They are in the V23 archive."),
    ("V23", "147462ccc8", "f1616cd225^", LABEL, None),
    ("V24", "f1616cd225", "b8641b7308^", LABEL, None),
    ("V25", "b8641b7308", "b8641b7308", LABEL, None),
    ("V26", "a33d04a4ee", "a33d04a4ee", LABEL, None),
    ("V27", "5e222fa37b", "5e222fa37b", LABEL, None),
    ("V28", "640508b9d7", "640508b9d7", LABEL, None),
    ("V29", "e9b591c0b2", "e9b591c0b2", LABEL, None),
    ("V30", "da2026bf53", "da2026bf53", LABEL, None),
    ("V31", "afa04142a2", "afa04142a2", LABEL, None),
    ("V32", "b3cd0bb33b", "b3cd0bb33b", LABEL, None),
    ("V33", "c50cecc67c", "c50cecc67c", LABEL, None),
    ("V34", "83c1f2cbe5", "83c1f2cbe5", LABEL, None),
    ("V35", "a140b58753", "a140b58753", LABEL, None),
    ("V36", "9c18a7e226", "9c18a7e226", LABEL, None),
    ("V37", "eddb6e8b35", "eddb6e8b35", LABEL, None),
    ("V38", "", "718dcf08", LABEL, None),
    ("V39", "", "03702b83", LABEL, None),
    ("V40", "", "5f76fe08", LABEL, None),
    ("V41", "", "45af8b2e", LABEL, None),
    ("V42", "e7fe960988", "130ea081", LABEL, None),
    ("V43", "c251b21a7c", "c251b21a7c", LABEL, None),
    ("V44", "", "8d7cb2a0", LABEL, None),
    ("V45", "271f800e14", "271f800e14", LABEL, None),
    ("V46", "d18cf29d2d", "d18cf29d2d", INFERRED, "The label is in the file v46_shared_match_pace_research.py, not in the commit message. A research study, never a live engine."),
    ("V47", "d2da87097c", "d2da87097c", LABEL, None),
    ("V47.2", "1bfbfc0795", "1bfbfc0795", LABEL, None),
    ("V47.3", "f77ae20882", "f77ae20882", LABEL, None),
    ("V47.4", "3d5e4ceab6", "3d5e4ceab6", LABEL, None),
    ("V47.6", "beca6d9b27", "beca6d9b27", LABEL, None),
    ("V48", "a5c892f74e", "c3237c92d2", LABEL, None),
    ("V49", "1346054cb7", "1346054cb7", LABEL, None),
    ("V50", "2e6edf7966", "2e6edf7966", LABEL, None),
    ("V51", "34b39b0e59", "34b39b0e59", LABEL, "First release (v1). Its later forms v2 to v6 are archived separately."),
    ("V51-v2", "9981ca12cb", "9981ca12cb", LABEL, None),
    ("V51-v3", "e11b249374", "e11b249374", LABEL, None),
    ("V51-v4", "", "773a733a97", LABEL, None),
    ("V51-v5", "8b5738b1fd", "67f7823e", LABEL, None),
    ("V51-v6", "119320765d", "119320765d", LABEL, None),
    ("V52", "fb00a05fc1", "fb130aae29", LABEL, None),
    ("V52.1", "8a8d913b36", "4dbdc6d2", LABEL, None),
    ("V52.2", "", "26d8ca0b9c", LABEL, None),
    ("V52.3", "cadb5376ae", "7d980555f0", LABEL, "Reached main inside pull request 363, together with V52.4 and the first V52.5 work. Its own pull request, 351, was never merged."),
    ("V52.4", "30293e0b4b", "7d980555f0", LABEL, "Reached main inside pull request 363, together with V52.3 and the first V52.5 work. Its own pull requests, 352 to 358, were never merged."),
    ("V52.5", "878b62414f", "a6745f65", LABEL, "Research and selection rules. The switch to use it came with V52.6. More V52.5 work is on the unmerged branch codex/v52-5-exact-five-shadow."),
    ("V52.6", "c08b160735", "c08b160735", LABEL, None),
    ("V52.7", "869c62cb71", "869c62cb71", LABEL, None),
    ("V53", "5ad40bdbab", "eb815ff5", LABEL, None),
    ("V54", "28a0ae1ffd", "4eb08ba1fb", LABEL, None),
    ("V55", "142d9755be", "17fda0c6", LABEL, None),
    ("V56", "2465370963", "2465370963", LABEL, None),
    ("V57", "6ddf74cea8", "6ddf74cea8", LABEL, None),
    ("V58", "d63b5dd001", "62ad61b12f", LABEL, None),
    ("V59", "c8b7773569", "def7da6703", LABEL, "The part that lets the owner name a pair came first, in pull request 415."),
    ("V60", "f69357bfb2", "d7905e018b", LABEL, None),
    ("V61", "7d77b9d95b", "7d77b9d95b", INFERRED, "The label is in v61_owner_lock.py and V61_OWNER_LOCK.md, not in the commit message."),
    ("V62", "b89660fcb1", "8b1d47bd", LABEL, None),
    ("V63", "750e719656", "750e719656", LABEL, None),
    ("V64", "d9c1e6d58a", "d9c1e6d58a", LABEL, None),
)

#: Numbers that fall inside a series but for which nothing was found. Never filled in.
MISSING = (
    ("V47.1", "No commit, file or note uses this number. V47 is followed by V47.2."),
    ("V47.5", "No commit, file or note describes it. V47.4 is followed by V47.6. method_registry.py says the same."),
)

#: Labels found in old commits that are not prediction versions, so nobody mistakes them for one.
NOT_VERSIONS = (
    ("v2.2", "A deployment marker shown on the page on 16 Nov 2026."),
    ("v2.4", "The version of a benchmark data adapter on 16 Nov 2026."),
    ("Matchday Studio 2.0", "A name for the page design."),
)
