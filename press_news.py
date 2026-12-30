"""Team news from the press for followed matches whose competition has no injury list at the data provider.

Owner, 24 Dec 2026: "Do fix missing data". The provider covers no injuries for the Tunisian and Egyptian
leagues, so nothing the app can request fills that gap. Each entry was read on the pages it names, with the
day it was reported. ``unknown`` says what was looked for and not found, so silence never reads as "nobody
is out". For reading only: no model, price, lock or grade looks here.
"""
from zz_agent_tools import utc

NEWS = {
    "1611461": {
        "checked": "2026-12-30T07:41:22+00:00",
        "kickoff": "2026-12-30T19:00:00+00:00", "teams": ["904", "911"],
        "home": {"out": [
            {"name": "Bilal Boukerchaoui", "why": "reported one-match suspension after the Akbou game",
             "reported": "2026-12-29", "sources": [
                 ["El Khabar · Arabic", "https://www.elkhabar.com/Ar/sport/%D8%A3%D9%87%D9%85-%D9%82%D8%B1%D8%A7%D8%B1%D8%AA-%D9%84%D8%AC%D9%86%D8%A9-%D8%A7%D9%84%D8%A7%D9%86%D8%B6%D8%A8%D8%A7%D8%B7-277530"],
                 ["Compétition · French", "https://www.competition.dz/actualites/ligue-1/deux-matchs-a-huis-clos-pour-lusma-abdellaoui-suspendu.html"]]},
            *[{"name": name, "why": "reported long-term absences, awaiting squad confirmation",
             "reported": "2026-12-29", "sources": [
                 ["AfricaFoot", "https://africafoot.com/belouizdad-constantine-les-compos-probables-avant-le-choc/"],
                 ["226foot", "https://226foot.com/belouizdad-constantine-les-compos-probables-avant-le-choc/"]]}
              for name in ("Abderrahmane Meziane", "Houssem Tka")]],
            "unknown": "Reports also raised fitness doubts. Those players are not counted as out."},
        "away": {"out": [], "unknown": "No confirmed list of absences for Constantine. Availability is unknown."},
    },
    "1607497": {                                               # Olympique Béja v CS Sfaxien, 24 Dec 2026
        "checked": "2026-12-24T06:22:00+00:00",
        "home": {"out": [], "unknown": "No team news for this match was found. Older reports (28 November and 5 December) name "
                                       "injured players without saying whether they are back."},
        "away": {"out": [
            {"name": "Boua Diarra", "why": "injured on 20 December, out three to four weeks", "reported": "2026-12-23",
             "sources": [["Panafricafootball", "https://panafricafootball.com/article/boua-diarra-cs-sfaxien"],
                         ["Footballpredictions.net", "https://footballpredictions.net/olympique-beja-v-sfaxien-predictions-betting-tips"]]},
            {"name": "Mohamed Absi", "why": "road accident on 27 November", "reported": "2026-12-24",
             "sources": [["Africasoccer", "https://africasoccer.com/mohamed-al-absi-taken-to-tunis-clinic-after-road-crash-in-beja/"],
                         ["Footballpredictions.net", "https://footballpredictions.net/olympique-beja-v-sfaxien-predictions-betting-tips"]]},
            {"name": "Rayen Derbali", "why": "broken ankle, 2 to 2.5 months from 26 November", "reported": "2026-12-24",
             "sources": [["Histoire de Sfax (club doctor)", "https://www.histoiredesfax.com/202626-%D8%A7%D9%84%D9%86%D8%A7%D8%AF%D9%8A-%D8%A7%D9%84%D8%B5%D9%81%D8%A7%D9%82%D8%B3%D9%8A-%D9%8A%D9%83%D8%B4%D9%81-%D8%AA%D9%81%D8%A7%D8%B5%D9%8A%D9%84-%D8%A7%D9%84%D8%AD%D8%A7%D9%84%D8%A9-%D8%A7%D9%84/"],
                         ["Footballpredictions.net", "https://footballpredictions.net/olympique-beja-v-sfaxien-predictions-betting-tips"]]},
            {"name": "Moumen Rahmani", "why": "broken toe, another month from 26 November", "reported": "2026-12-24",
             "sources": [["Histoire de Sfax (club doctor)", "https://www.histoiredesfax.com/202626-%D8%A7%D9%84%D9%86%D8%A7%D8%AF%D9%8A-%D8%A7%D9%84%D8%B5%D9%81%D8%A7%D9%82%D8%B3%D9%8A-%D9%8A%D9%83%D8%B4%D9%81-%D8%AA%D9%81%D8%A7%D8%B5%D9%8A%D9%84-%D8%A7%D9%84%D8%AD%D8%A7%D9%84%D8%A9-%D8%A7%D9%84/"],
                         ["Footballpredictions.net", "https://footballpredictions.net/olympique-beja-v-sfaxien-predictions-betting-tips"]]},
        ], "unknown": None},
    },
    "1612316": {                                               # Al Ittihad v Masr (ZED), 24 Dec 2026
        "checked": "2026-12-24T06:22:00+00:00",
        "home": {"out": [], "unknown": "The coach named 22 players on 23 December. No report of who is injured was found."},
        "away": {"out": [], "unknown": "No report of injured or suspended players was found."},
    },
    "1607500": {                                               # CA Bizertin v Progrès Sakiet Eddaïer, 25 Dec 2026
        "checked": "2026-12-24T23:21:00+00:00",
        "home": {"out": [], "unknown": "One match preview says there are no injuries or suspensions. No club report was found."},
        "away": {"out": [], "unknown": "One match preview says everybody is available. No club report was found."},
    },
    "1607505": {                                               # Stade Tunisien v Jeunesse Sportive Omrane, 25 Dec 2026
        "checked": "2026-12-24T23:21:00+00:00",
        "home": {"out": [], "unknown": "No report of injured or suspended players was found."},
        "away": {"out": [], "unknown": "One match preview says Samer Marouani came off in the first half on 20 December and could "
                                       "miss this match. No second source was found."},
    },
    "1607499": {                                               # US Ben Guerdane v ES Tunis, 26 Dec 2026
        "checked": "2026-12-25T21:45:00+00:00",
        "home": {"out": [], "unknown": "No absence report was found."},
        "away": {"out": [], "unknown": "Erem News reported on 25 December that Youcef Belaïli misses this match for family reasons. "
                                       "No second source was found."},
    },
    "1607503": {                                               # ES Hammam-Sousse v AS Marsa, 26 Dec 2026
        "checked": "2026-12-25T21:45:00+00:00",
        "home": {"out": [], "unknown": "No absence report was found."},
        "away": {"out": [], "unknown": "No player absence report was found. Erem News reported that coach Chokri Khatoui, sent off in "
                                       "the last match, is absent for the next two league matches."},
    },
    "1657502": {                                               # Kawkab Marrakech v FUS Rabat, 25 Dec 2026
        "checked": "2026-12-25T06:24:00+00:00",
        "home": {"out": [], "unknown": "Barlamane Sport reported on 21 December that Hamza Rafaa is suspended for this match after a "
                                       "fourth yellow card. No second source was found, and one preview still lists him."},
        "away": {"out": [
            {"name": "Hilal Ferdaoussi", "why": "died in a road accident on 23 December", "reported": "2026-12-24",
             "sources": [["Al Jazeera", "https://www.aljazeera.net/sport/2026/12/24/%D9%88%D9%81%D8%A7%D8%A9-%D9%87%D9%84%D8%A7%D9%84-%D8%A7%D9%84%D9%81%D8%B1%D8%AF%D9%88%D8%B3%D9%8A-%D9%84%D8%A7%D8%B9%D8%A8-%D8%A7%D9%84%D9%81%D8%AA%D8%AD"],
                         ["Sky News Arabia", "https://www.skynewsarabia.com/sport/1913268-%D9%88%D9%81%D8%A7%D8%A9-%D9%84%D8%A7%D8%B9%D8%A8-%D8%A7%D9%84%D9%81%D8%AA%D8%AD-%D8%A7%D9%84%D9%85%D8%BA%D8%B1%D8%A8%D9%8A-%D9%87%D9%84%D8%A7%D9%84-%D8%A7%D9%84%D9%81%D8%B1%D8%AF%D9%88%D8%B3%D9%8A"]]},
        ], "unknown": "No newer report on the players injured in November was found."},
    },
}


def of(fixture_id, now, fixture=None):
    """The news known at ``now`` for one match, or None. Never news checked later than that."""
    found = NEWS.get(str(fixture_id))
    if not found or utc(found["checked"]) > utc(now):
        return None
    if fixture is not None and found.get("teams"):
        if ([str(fixture.get(k + "_team_id")) for k in ("home", "away")] != found["teams"]
                or utc(fixture["kickoff_utc"]) != utc(found["kickoff"])):
            return None
    known = lambda side: {**side, "out": [x for x in side["out"] if x["reported"] <= utc(now).date().isoformat()]}  # noqa: E731
    return {"checked": found["checked"], "home": known(found["home"]), "away": known(found["away"])}
