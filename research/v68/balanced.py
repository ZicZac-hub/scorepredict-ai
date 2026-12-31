"""What the balanced five gives up and what it takes away, on the longer replay of ``engines_study.py``. Offline: stored files only.

    python research/v68/balanced.py data WORK_DIRECTORY         writes research/v68/balanced.json

The rule and the numbers to compare with were given by the owner on 31 December 2026, before this table was made. The grids are V67's
alone (90% bookmakers, 10% football), because V65 cannot be rebuilt before 13 December. A replay is no live result.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import engines_study as S                                                          # noqa: E402
import v68_config as C                                                             # noqa: E402
import v68_math as M                                                               # noqa: E402

RULES = {"A": .95, "B": .95, "H": .95, "J": M.BALANCED_KEEP}
EXPECTED = {"one team never scores, rule B": .84, "one team never scores, J": .21, "stated, rule B": .116, "stated, J": .112}


def longer(args):
    """(the matches of the longer history, V67's grids of them), as in ``engines_study.main``."""
    foot, rates, found = S.T.prepared(args)
    b, m = S.Y.Both(foot, rates, found, "last"), S.Matches()
    m.ids, m.goals, m.day, m.known, m.t, m.teams = b.ids, b.goals, b.day, b.known, b.t, [r[3:5] for r in b.rows]
    m.at = np.minimum(m.goals, 10).astype(int)
    return m, b.mixed(.9)


def leans(rows):
    """(one result behind all five in a match, one team without a goal in all five)."""
    return any(len({M.result(r[i]) for r in rows}) == 1 for i in (1, 2)), any(all(r[i][side] == 0 for r in rows) for i in (1, 2) for side in (0, 1))


def table(m, q, pairs):
    """{rule: hits, stated chance, what all five lean on, steps} and each rule's pairs won and lost against B."""
    hits, out = {}, {}
    for name, keep in RULES.items():
        won, stated, one, zero, steps = [], [], 0, 0, {}
        for i, j in pairs:
            if name == "J":
                got = M.balanced(q[i], q[j], keep, C.LEAST)
                rows, step = got or (None, None)
                steps[step] = steps.get(step, 0) + 1
            else:
                rows = M.write(q[i], q[j], name, keep=keep, floor=C.LEAST)
            if rows is None:
                won.append(False)
                stated.append(0.)
                continue
            lean = leans(rows)
            one, zero = one + lean[0], zero + lean[1]
            won.append((S.real(m, i), S.real(m, j)) in {r[1:] for r in rows})
            stated.append(sum(r[0] for r in rows))
        hits[name] = won
        out[name] = {**S.tally(won, stated), "stated": round(float(np.mean(stated)), 4), "one_result_in_all_five": round(one/len(pairs), 4), "one_team_never_scores": round(zero/len(pairs), 4), **({"steps": steps} if name == "J" else {})}
    for name in RULES:
        out[name]["against_B"] = S.paired(hits[name], hits["B"])
    return out


def main(args):
    m, q = longer(args)
    ids = np.arange(len(m.ids))
    out = {"made": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": "replay of finished matches, not prospective", "grid": "V67 alone", "matches": len(ids), "days": len(set(m.day)), "from": min(m.day), "to": max(m.day), "rule": M.STRATEGIES["J"], "expected_by_the_owner": EXPECTED,
           "the_days_best_pair": table(m, q, S.best(m, q, ids, 1)), "five_best_pairs_a_day": table(m, q, S.best(m, q, ids, 5)), "separate_doubles": table(m, q, S.separate(m, ids))}
    (HERE/"balanced.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("root", type=Path)
    p.add_argument("work", type=Path)
    main(p.parse_args())
