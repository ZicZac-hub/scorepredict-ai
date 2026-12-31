"""V68's own five for the pairs that others named: V65's official pair and every pair of the owner's.

Owner, 1 January 2027: V68 scores V65's official pair and his own pairs every day with the priority of an official pick, while V65
stays official. He then said "yes build it completely".

* **The same work as V68's own pick.** The three engines at one moment, each sealed first, the same combination, the same rule for the
  five lines, the same price limits, Claude's check, a research file, the later moments, verified results and a separate audit.
* **Only the matches differ.** V68 did not choose them, so nothing is said about whether an engine would have. A named pair needs no 5%:
  whoever named it gets V68's five and its chance, however small. Of V65 only the two matches are read before the lock, never its lines.
* **When.** At midnight Sydney like every named pair of V65's, after Claude has checked it (half an hour at most, ``claude_first``). A
  pair named later follows as soon as it can. Without three fresh price lists it is tried again until five minutes before the
  first kickoff. After that the note says that there is none, and why. Nothing is made up afterwards.
* **Once.** One sealed file for each pair and track in ``data/v68/pairs``. When V65's official pair changes, the new pair gets a file of
  its own and the old one is no longer counted.
* **Own record.** Counted apart from V68's own pick and never part of its protocol. V65's locked five is compared on the same pair.

No official module reads anything of this.
"""
import claude_first
import v67_config as C67
import v67_market as K
import v68_config as C
import v68_dossier as D
import v68_engines as E
import v68_math as M
import v68_results as R
import v68_select as S
from v68_view import View

VERSION = "v68-pairs-1"
TRACKS = {"official": "V65's official pair", "unofficial": "Your own pair", "unofficial_2": "Your second pair"}
LAST = C.timedelta(minutes=5)                # before the first kickoff: no five is made later than this
AGAIN = C.timedelta(minutes=4)               # a pair that could not be locked is tried again after this
PRESSING = C.timedelta(minutes=40)           # so long after its midnight, and before its deadline, nothing else goes before a pair that waits. In between every pass tries it
LOOK, LOOK_FROM = C.timedelta(minutes=45), C.timedelta(hours=30)       # how often an open pair gets a provisional five, and from when before its lock
QUIET = C.timedelta(minutes=6)               # no long work when a lock or a moment is nearer than this
RESEARCH_AGAIN = C.timedelta(hours=4)        # a provisional research file is built again after this
WRITING = C.timedelta(minutes=2)             # what the three engines may need between the look at the prices and the seal


# ------------------------------------------------------------------ which pairs, and where they lie

def key(track, fixtures):
    return "-".join([track, *(str(f["fixture_id"]) for f in fixtures)])


def path(root, day, name):
    return C.path_of(root, "pairs", day, name)


def moment_path(root, day, name, moment):
    return C.path_of(root, "pair_moments", day, f"{name}-{moment}")


def result_path(root, day, name):
    return C.path_of(root, "pair_results", day, name)


def view_path(root, day, name):
    return C.path_of(root, "pair_views", day, name)


def dossier_path(root, day, name, sealed):
    return C.path_of(root, "dossiers", day, name if sealed else f"{name}-provisional")


def _ordered(rows):
    return sorted(rows, key=lambda f: (C.utc(f["kickoff_utc"]), int(f["fixture_id"])))


def chosen(root, day, now):
    """[{track, asked, name, fixtures, why}] of the pairs that others named for this day, V65's official one first.

    ``fixtures``: both matches from the newest list, or None with the reason in ``why``. V65's lines are not looked at."""
    import v59_owner_pair as owner
    import v65_early
    day, rows, out = str(day), None, []
    if day < C.FIRST_DAY:
        return out

    def add(track, asked, teams, found):
        fixtures = _ordered(S.fixture(rows[i]) for i in found)
        why = None if len(fixtures) == 2 else "one of the two matches is not in the newest fixture list"
        if why is None and len({f[k] for f in fixtures for k in ("home_team_id", "away_team_id")}) != 4:
            why = "the two matches share a team"
        out.append({"track": track, "asked": asked, "matches": [S.named(f) for f in fixtures] if len(fixtures) == 2 else teams, "fixtures": None if why else fixtures, "name": None if why else key(track, fixtures), "why": why})
    v65, named = R.official(root, day), v65_early.nomination(day, C.Path(root))
    pairs = owner.extras(day)
    if v65 or named or pairs:
        rows = S.S67.slate(root, now)[0]
    if v65:
        same = named and sorted((str(g["fixture_id"]) for g in named["games"]), key=int) == v65["pair"]          # else V65 fell back to other matches shortly before a kickoff
        add("official", named["asked"] if same else v65["issued"], v65["matches"], [i for i in v65["pair"] if i in rows])
    elif named:
        add("official", named["asked"], [f"{g['home_team']} v {g['away_team']}" for g in named["games"]], [i for i in (str(g["fixture_id"]) for g in named["games"]) if i in rows])
    for track, pair in pairs:
        teams = {(str(g["home_team_id"]), str(g["away_team_id"])) for g in pair["games"]}
        add(track, pair["asked"], [f"{g['home_team']} v {g['away_team']}" for g in pair["games"]], [i for i, f in rows.items() if (str(f["h"]), str(f["a"])) in teams and C.sydney_day(C.stamp(f["ko"])) == day])
    return out


def saved(root, day, name):
    """The sealed five of a pair, the sealed note that there is none, or None. A damaged one raises."""
    file = path(root, day, name)
    if not file.exists():
        return None
    rec = C.read(file)
    if not C.intact(rec) or rec.get("day") != str(day) or rec.get("name") != name:
        raise ValueError(f"V68's five for {name} of {day} was changed after it was saved")
    return rec


def made(rec):
    return bool(rec) and rec.get("status") == "forecast"


def valid(rec, s=None):
    """Is this a genuine five for a named pair? The same test as V68's own forecasts, and the name belongs to its matches."""
    try:
        return made(rec) and rec["track"] in TRACKS and rec["name"] == key(rec["track"], rec["fixtures"]) and rec["id"] == f"v68-{rec['day']}-{rec['name']}" and S.valid(rec, s) and C.utc(rec["issued"]) <= C.utc(rec["first_kickoff"]) - LAST
    except C.BAD:
        return False


def forecasts(root, days=None):
    """[(day, name, record)] of every saved file, the notes without a five included."""
    return [(p.parent.name, p.stem, C.read(p)) for p in sorted((C.folder(root)/"pairs").glob("????-??-??/*.json")) if days is None or p.parent.name in days]


def moments(root, day, name, rec):
    """The valid later looks at one sealed pair, in their order."""
    return [x for t in C.STAGES if S.linked_stage(x := C.read(moment_path(root, day, name, t)), t, rec)]


def opens(day, row):
    """When V68's five may first be made: like every named pair at midnight, an hour before a kickoff just after midnight, never before it was named."""
    first = min(C.utc(f["kickoff_utc"]) for f in row["fixtures"])
    return max(C.lock_opens(day, first), C.utc(row["asked"]))


def closes(row):
    return min(C.utc(f["kickoff_utc"]) for f in row["fixtures"]) - LAST


# ------------------------------------------------------------------ notes that may change: why a pair still waits

def notes_path(root, day):
    return C.folder(root)/"usage"/f"{day}-pairs.json"


def held(root, day, now):
    """Does a named pair of this day wait for Claude's check right now? Then his questions about it may not wait for a lock (``v68_unofficial``)."""
    return any(n.get("claude") and C.utc(now) - C.utc(n["at"]) < 3*AGAIN and not path(root, day, name).exists() for name, n in (C.read(notes_path(root, day)) or {}).items())


def note(root, day, name, why, now, claude=False):
    rows = C.read(notes_path(root, day)) or {}
    old = rows.get(name) or {}
    rows[name] = {"why": why, "claude": claude, "at": C.utc(now).isoformat(), "since": old.get("since") if old.get("why") == why else C.utc(now).isoformat()}
    C.write(notes_path(root, day), rows)


# ------------------------------------------------------------------ one five

def ready(view, fixtures, now, until):
    """(when the first price list expires, None) or (None, why not) from the prices alone, before any engine is asked."""
    settings, ends = C67.settings(view)["market"], []
    for f in fixtures:
        got, why = K.answer(view, f, now, settings, until=until)
        if got is None:
            return None, f"{S.named(f)}: {str(why).replace('prices: ', 'prices ')}"
        ends.append(C.utc(got["first_expiry"]))
    return min(ends), None


def work_out(root, day, name, fixtures, clock, s, moment, track=None):
    """(the forecast's parts, the three sealed answers, None) or (None, None, why not)."""
    now, matches, recs, extra = S.ask_all(root, day, clock, only={f["fixture_id"] for f in fixtures}, track=track, moment=moment)
    rows, out = S.rows_of(matches, recs, s)
    by = {r["fixture"]["fixture_id"]: r for r in rows}
    same = [by.get(f["fixture_id"]) for f in fixtures]
    if not all(r and S.S67.same_fixture(f, r["fixture"]) for f, r in zip(fixtures, same)):
        whys = {x["fixture_id"]: x["why"] for x in out}
        gone = [f"{S.named(f)}: {whys.get(f['fixture_id']) or ('its kickoff changed' if r else 'no open senior league match in the newest list')}" for f, r in zip(fixtures, same) if not r or not S.S67.same_fixture(f, r["fixture"])]
        return None, None, "; ".join(gone)
    body = S.forecast(root, day, *S.ordered(*same), recs, matches, s, extra, floor=0., by_others=True)
    return (body, recs, None) if body else (None, None, "ten or more goals could outrank a line")


def head(day, row, **more):
    return {"id": f"v68-{day}-{row['name']}", "name": row["name"], "day": str(day), "engine": "V68", "track": row["track"], "for": TRACKS[row["track"]], "named_at": row["asked"], "testing": True, "official": False, "pairs_version": VERSION, **more}


def lock(root, day, row, clock, s, moment, checked):
    """(True, None) when the pair's one five was written now, or (False, why not)."""
    body, _, why = work_out(root, day, row["name"], row["fixtures"], clock, s, moment, track=row["name"])
    if why:
        return False, why
    issued = C.utc(clock())
    if issued > closes(row):
        return False, "the deadline passed during the calculation"
    if any(C.utc(m["expires"]) < issued for m in body["matches"]):
        return False, "a price list expired during the calculation"
    rec = C.seal({**head(day, row, status="forecast", cutoff=moment.cutoff.isoformat(), issued=issued.isoformat()), **body, **({"claude_check": {**checked, "said": claude_first.said(checked)}} if checked else {}),
                  "weights": {"used": s["weights"], "training_cutoff": s["training_cutoff"], "matches": s["matches"], "why": s["why"]}, **S.about_code(s)})
    if not valid(rec, s):
        raise ValueError("the five failed its own check")
    return C.write(path(root, day, row["name"]), rec, once=True), None


def none(root, day, row, now, s):
    """The sealed note that a named pair has no five of V68's. Only after the deadline."""
    last = (C.read(notes_path(root, day)) or {}).get(row["name"]) or {}
    why = [last["why"]] if last.get("why") else ["V68 did not look at this pair in time"]
    return C.write(path(root, day, row["name"]), C.seal({**head(day, row, status="no five", fixtures=row["fixtures"], noted=C.utc(now).isoformat(), why=why), **S.about_code(s)}), once=True)


# ------------------------------------------------------------------ one pass

def claude_look(root, day, row, now, expires, env):
    """What Claude has found for this pair (``claude_first``), or None when nothing waits for him. A fault costs no lock."""
    try:
        if not claude_first.on(root, day, env):
            return None
        got = claude_first.look(root, day, row["fixtures"], now, claude_first.until(opens(day, row), (closes(row), claude_first.LEAVE), (expires, claude_first.PRICES)))
        if got["state"] == "not checked":        # a five made long after midnight: Claude's check of the same two matches before V65's lock still stands
            old = claude_first.kept(root, day, row["track"])
            if old and old["state"] == "checked" and {m["fixture_id"] for m in old["matches"]} == {f["fixture_id"] for f in row["fixtures"]}:
                return {k: old[k] for k in got}
        return got
    except (*C.BAD, OSError, AttributeError):
        return None


def step(root, days, clock, s, env=None, near=None):
    """Everything that is due for the named pairs now. ``near``: the next lock or moment of V68's own pick, which goes before all long work.

    Returns {made, waiting, notes, faults, timed, next}. ``timed``: the next moment at which the worker has to be awake."""
    out = {"made": [], "waiting": {}, "notes": [], "faults": [], "timed": None}
    timed, rows, due, looks = [], [], [], []

    def fault(what, exc):
        out["faults"].append(f"{what}: {type(exc).__name__}: {exc}"[:220])

    def again(day, row):
        now = C.utc(clock())
        if now < opens(day, row) + PRESSING or closes(row) - now < PRESSING:
            timed.append(min(now + AGAIN, closes(row) + C.timedelta(seconds=30)))
    for day in days:
        try:
            rows += [(day, row) for row in chosen(root, day, C.utc(clock()))]
        except Exception as exc:  # noqa: BLE001  one day's fault must not cost the next day
            fault(day, exc)
    for day, row in rows:
        now, label = C.utc(clock()), f"{day} {TRACKS[row['track']]}"
        if row["fixtures"] is None:
            out["waiting"][label] = row["why"]
            continue
        try:
            rec = saved(root, day, row["name"])
        except ValueError as exc:
            fault(label, exc)
            continue
        if rec:
            if made(rec):
                due += [("moment", day, row, rec, name) for name in _moments_due(root, day, row, rec, clock, s, timed)]
        elif now > closes(row):
            none(root, day, row, now, s)
            out["notes"].append(f"{label}: no five was made")
        elif now >= opens(day, row):
            due.append(("lock", day, row, None, None))
        else:
            timed.append(opens(day, row))
            old = C.read(view_path(root, day, row["name"])) or {}
            if opens(day, row) - now <= LOOK_FROM and (not old.get("at") or now - C.utc(old["at"]) >= LOOK):
                looks.append((day, row))
    if due:
        with View(root) as view:
            moment = None
            for what, day, row, rec, name in due:
                label = f"{day} {TRACKS[row['track']]}"
                try:
                    if what == "moment":
                        state = S.stage(root, day, name, clock, s, last=C.utc(clock()) > _moment_at(rec, name) + C.STAGE_WAIT - C.timedelta(minutes=3), of=(rec, moment_path(root, day, row["name"], name), f"{row['name']}-{name}"))
                        out["notes"].append(f"{label}, {name}: {state}")
                        if state == "waiting":
                            timed.append(C.utc(clock()) + C.timedelta(minutes=1))
                        continue
                    now = C.utc(clock())
                    expires, why = ready(view.root, row["fixtures"], now, now + C.PRICE_LEAD + WRITING)
                    checked = None if why else claude_look(root, day, row, now, expires, env)
                    if checked and checked["state"] == "waiting":
                        why = claude_first.why(checked)
                    done = False
                    if not why:
                        if moment is None or C.utc(clock()) - moment.cutoff > C.timedelta(minutes=2):
                            at = C.utc(clock())
                            moment = E.Moment(view.root, at, until=at)
                        done, why = lock(root, day, row, clock, s, moment, checked)
                    if done:
                        out["made"].append([day, row["name"]])
                    else:
                        out["waiting"][label] = why
                        note(root, day, row["name"], why, clock(), bool(checked and checked["state"] == "waiting"))
                        again(day, row)
                except Exception as exc:  # noqa: BLE001  one pair must not cost the next one
                    fault(label, exc)
                    if what == "lock":
                        note(root, day, row["name"], f"{type(exc).__name__}: {exc}"[:160], clock())
                        again(day, row)
    out["timed"] = min(timed, default=None)
    first = min(filter(None, (near, out["timed"])), default=None)
    if first is None or first - C.utc(clock()) > QUIET:
        try:
            long_work(root, rows, looks, clock, s, out)
        except Exception as exc:  # noqa: BLE001  research costs no lock
            fault("research", exc)
    return out


def _moment_at(rec, name):
    return C.utc(rec["first_kickoff"]) - C.timedelta(minutes=C.STAGES[name])


def _moments_due(root, day, row, rec, clock, s, timed):
    """The later moments to make now. One that passed is written down as missed, one before the lock as unavailable."""
    out, issued = [], C.utc(rec["issued"])
    for name in C.STAGES:
        now, at, file = C.utc(clock()), _moment_at(rec, name), moment_path(root, day, row["name"], name)
        if file.exists():
            continue
        if at < issued:
            S.missed(root, day, name, now, "this moment came before the five was locked", s, (rec, file, None))
        elif now < at:
            timed.append(at)
        elif now > at + C.STAGE_WAIT:
            S.missed(root, day, name, now, None, s, (rec, file, None))
        else:
            out.append(name)
    return out


def long_work(root, rows, looks, clock, s, out):
    """A provisional five for the open pairs whose prices count, then one research file. Nothing here is a pick."""
    if looks:
        with View(root) as view:
            moment = None
            for day, row in looks:
                now = C.utc(clock())
                _, why = ready(view.root, row["fixtures"], now, now + C.PRICE_LEAD)
                body = None
                if not why:
                    moment = moment or E.Moment(view.root, now, until=now)
                    body, _, why = work_out(root, day, row["name"], row["fixtures"], clock, s, moment)
                C.write(view_path(root, day, row["name"]), {**head(day, row, status="provisional" if body else "waiting for prices", at=C.utc(moment.cutoff if body else now).isoformat(), graded=False), "fixtures": row["fixtures"], **(body or {"why": [why]})})
                out["notes"].append(f"{day} {TRACKS[row['track']]}: {'provisional five' if body else why}")
    for day, row in rows:
        if row["fixtures"] is None:
            continue
        now, rec = C.utc(clock()), saved(root, day, row["name"])
        if rec and not made(rec) or now > closes(row) + LAST:
            continue
        one = rec or C.read(view_path(root, day, row["name"])) or {}
        if one.get("status") not in ("forecast", "provisional"):
            continue
        old = C.read(dossier_path(root, day, row["name"], bool(rec)))
        if C.intact(old) and (rec or now - C.utc(old["cutoff"]) < RESEARCH_AGAIN):
            continue
        one = one if rec else {**one, "cutoff": one["at"]}
        C.write(dossier_path(root, day, row["name"], bool(rec)), D.build(root, day, one, clock, "decision" if rec else "provisional"), once=bool(rec))
        out["notes"].append(f"{day} {TRACKS[row['track']]}: research file built")
        return                                   # one a pass: each takes up to a minute


def dossier(root, day, name, rec):
    """The research file of a pair, the sealed one when there is one, else the provisional one."""
    for sealed in (True, False):
        got = C.read(dossier_path(root, day, name, sealed))
        if C.intact(got) and [m["fixture"]["fixture_id"] for m in got["matches"]] == [f["fixture_id"] for f in rec["fixtures"]]:
            return got
    return None


def researched(root, days, now):
    """[(day, research file, is it locked)] of the named pairs whose matches have not all begun, V65's official pair first."""
    out = []
    for day in days:
        for row in chosen(root, day, now):
            if row["fixtures"] and C.utc(now) < max(C.utc(f["kickoff_utc"]) for f in row["fixtures"]):
                got = dossier(root, day, row["name"], row)
                if got:
                    out.append((day, got, path(root, day, row["name"]).exists()))
    return out


# ------------------------------------------------------------------ results and the record

def settle(root, now, found):
    """Grade every sealed five from the verified scores, corrections included."""
    changed = []
    for day, name, rec in forecasts(root):
        if valid(rec) and rec["day"] == day and rec["name"] == name and C.utc(now) >= C.utc(rec["issued"]):
            state = R.settle_one(root, now, found, rec, result_path(root, day, name))
            if state:
                changed.append([day, name, state])
    return changed


def grade_of(root, day, name, rec):
    return R.saved_grade(root, rec, result_path(root, day, name))


def rival(root, day, rec, found):
    """V65's own locked five for the same pair and track with its result, or None. ``same_pair`` False: V65 went on with other matches."""
    v = R.official(root, day, rec["track"])
    return v and {**{k: v[k] for k in ("matches", "lines", "coverage", "issued", "engine")}, "same_pair": v["pair"] == sorted((f["fixture_id"] for f in rec["fixtures"]), key=int), "state": R._official_state(v, found) if found else "pending"}


def table(root, found):
    """The running record of the named pairs: V68's five beside V65's on the same matches. Never part of V68's own record."""
    out = {}
    for kind, tracks in (("official", ("official",)), ("own", ("unofficial", "unofficial_2"))):
        rows, t = [], {"sealed": 0, "open": 0, "without_a_five": 0, "pair_was_replaced": 0, "V68": 0, "V65": 0, "both_finished": 0, "gained": 0, "lost": 0}
        for day, name, rec in forecasts(root):
            if not C.intact(rec) or rec.get("track") not in tracks:
                continue
            if not made(rec):
                t["without_a_five"] += 1
                continue
            if not valid(rec):
                continue
            t["sealed"] += 1
            v65, g = rival(root, day, rec, found), grade_of(root, day, name, rec)
            if v65 and not v65["same_pair"]:
                t["pair_was_replaced"] += 1
                continue
            if g.get("state") not in R.DONE:
                t["open"] += g.get("state") in (None, "pending", "disputed")
                continue
            won = g["state"] == "won"
            rows.append((day, won, rec["coverage"]))
            if v65 and v65["state"] in R.DONE:
                theirs = v65["state"] == "won"
                t.update(both_finished=t["both_finished"] + 1, V68=t["V68"] + won, V65=t["V65"] + theirs, gained=t["gained"] + (won and not theirs), lost=t["lost"] + (theirs and not won))
        out[kind] = {**R.tally(rows), "against_V65": {**{k: t[k] for k in ("both_finished", "V68", "V65", "gained", "lost")}, "p": R.exact_test(t["gained"], t["lost"])}, **{k: t[k] for k in ("sealed", "open", "without_a_five", "pair_was_replaced")}}
    return out


def faults(root, s=None):
    """(files looked at, [everything that is wrong with the saved pairs])."""
    out, n = [], 0
    for day, name, rec in forecasts(root):
        n += 1
        if not C.intact(rec) or rec.get("day") != day or rec.get("name") != name:
            out.append(f"pairs/{day}/{name} was changed after it was saved")
        elif made(rec) and not valid(rec, s):
            out.append(f"pairs/{day}/{name} fails its own check")
        elif made(rec):
            for t in C.STAGES:
                x = C.read(moment_path(root, day, name, t))
                n += bool(x)
                if x and (not C.intact(x) or x.get("track") != t or x.get("status") == "forecast" and not S.linked_stage(x, t, rec)):
                    out.append(f"pair_moments/{day}/{name}-{t} does not belong to its five")
            if result_path(root, day, name).exists() and not grade_of(root, day, name, rec).get("forecast"):
                out.append(f"pairs/{day}/{name} has an inconsistent or unrelated grade")
    return n, out


__all__ = ["TRACKS", "chosen", "dossier", "faults", "forecasts", "grade_of", "made", "moments", "researched", "rival", "saved", "settle", "step", "table", "valid"]
_ = M
