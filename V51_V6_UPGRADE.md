# V51 v6: opponent-aware upgrade, 12 Dec 2026

The owner's brief of 12 Dec: "V51 Upgrade – Advanced Team Strength and Exact Five Double
Prediction Engine" (12 sections). Model version `v51-full-evidence-v6`.

**Unchanged:**
- the 60-minute lock;
- the pair rule;
- the five and ten lines;
- the fitting and validation procedure.

Locked records of every earlier version are untouched.

## 1. Audit: the brief against V51 v5

| Brief | Already in V51 v5 | v6 | Still open |
| --- | --- | --- | --- |
| 1. Recent matches (5/10/20/50) | 3 seasons of history weighted by date (half-life fitted: 90 days), last-10 form, home-only/away-only form, provider xG (last 20), half-time scores and match statistics in the team profiles | — | Shots, big chances and possession are not model inputs; red cards and penalties are not adjusted for |
| 2. Opponent-adjusted strength | Poisson attack/defence/home model, dynamic Elo, both opponent-adjusted | — | Midfield strength and consistency: no provider data |
| 3. Common opponents | — | **New source `common`** | — |
| 4. Head-to-head | Every stored meeting (v5), weighted by date, other ground 60%, shrunk to history | — | — |
| 5. Attack v defence | Attack × defence in the strength model and xG | — | Set pieces, pressing and goalkeeping: no provider coverage |
| 6. Similar-strength opponents | — | **New source `similar`** | — |
| 7. Squad and tactics | Injuries, line-ups, player impact, rest, congestion | — | Too few settled games to fit (injuries 102 of 150 needed); manager changes not available |
| 8. Score models | Dixon–Coles grids pooled with the market; bivariate Poisson, negative binomial and recalibration tested in `v51_score_research.py` (none better) | — | Hierarchical Bayesian and ML calibration not built |
| 9. Worldwide selection | `v51_world`, tracked as a comparison (12 most concentrated legs a day) | — | Not promoted (too few days) |
| 10. Website comparison | Last-10 home and away records, head-to-head, win/draw/win per source, margins, evidence completeness, warnings | Common-opponent and similar-opponent blocks added to each leg's stored evidence | Showing the new blocks on the page |
| 11. Testing | Settlement, failure investigation, walk-forward replay, shadow arms | — | — |
| 12. Production rules | Weight 0 until fitted on 150 settled games and better on unseen days | Same rule for both new sources | — |

## 2. New sources

- **Common opponents** (`v51_model.common_rates`): opponents that both sides played (meetings
  of the two sides excluded), with home advantage removed.
  - The home side's goals scored ÷ the away side's measures attack against attack.
  - The away side's goals conceded ÷ the home side's measures defence against defence.
  - Their product, times the home factor, is the ratio of the two sides' expected goals.
  - That ratio is shrunk by 6 games towards the history model's ratio, so results are not
    assumed transitive.
  - The ratio is spread over the market's total goals.
  - Needs at least 3 common opponents.
- **Similar-strength opponents** (`v51_model.similar_rates`): an opponent counts as similar
  when its Elo **at the time of that game** was within 75 points of the other side's Elo now.
  - The home side's record against opponents rated like the away side, and the away side's
    record against opponents rated like the home side, with home advantage removed.
  - Both are shrunk by 6 games towards the history model.
  - Expected goals are the geometric mean of the two views:
    - home goals = home factor × √(home scored v away-like × away conceded v home-like);
    - away goals = √(away scored v home-like × home conceded v away-like).
  - Needs at least 5 such games per side.
- Both sources use only games finished before the cut-off. Tests: `tests/test_v51_v6_sources.py`.

## 3. Measured on settled games (offline run, 12 Dec 2026)

`v51_research.fit_and_test` on the repository's settled games: 1,580 with extra evidence,
train 19 Nov – 1 Dec, unseen test 2 – 11 Dec (921 games, 10 days). The half-life chosen was
90 days.

| Source | Validation | Alone v market (unseen) | Inside the kept set |
| --- | --- | --- | --- |
| common | did not help on unseen days → **weight 0 (shadow)** | +0.0012 (−0.0008 to +0.0025), Holm p 0.99 | — |
| similar | **kept** | +0.0022 (−0.0003 to +0.0042), Holm p 0.49 | **+0.00055 (+0.0003 to +0.0008)** |

The figures are the gain in log probability of the real score per game; ranges are 95% from
resampling whole days.

**v6 against v5, on the same games:**

| | v5 | v6 |
| --- | --- | --- |
| Gain v market, unseen games | +0.00166 (−0.0021 to +0.0054) | +0.00221 (−0.0015 to +0.0060) |
| Walk-forward daily gain | −0.0015 (−0.0118 to +0.0069), 5 of 10 days better | −0.0007 (−0.0106 to +0.0076), 6 of 10 days better |
| v6 over v5, all unseen games | | **+0.00055 (+0.0003 to +0.0008)** |
| v6 over v5, big games only (113) | | −0.00055 (−0.0025 to +0.0009): no gain shown |
| One big double a day, 8 unseen days | 1 five win (expected 0.57) | 1 five win (expected 0.57) |
| One worldwide double a day, 10 days | five 1, ten 2 | five 1, ten 2 |

Final fit on all games:
- similar 0.127;
- home/away 0.099;
- rest 0.089 and congestion 0.059;
- history 0.002;
- Elo and head-to-head about 0.

**Reading:**
- The similar-strength source makes real scores slightly more likely across all leagues.
- It is not shown to help on big games alone, and it does not change the daily hit count on
  these days.
- V51 is still **not research-approved**: both of its ranges against the market include zero.
- 70% stays a research target. No claim is made.

## 4. Going live

Merging this changes `v51_model.py`, and that starts the V51 research workflow (on push to main
and at 01:17, 07:17, 13:17 and 19:17 UTC).
- That run back-fills, refits and writes `weights.json` plus a write-once `weights_history`
  entry.
- Each lock uses the weights in force at its cut-off.
- If the run validates `similar` again, it carries weight from that moment.
- `common` stays at weight 0, and is recorded in every leg, until it passes.

## 5. Rescore of 13 Dec (Sydney), every eligible pair, offline at about 09:40 UTC

**Big games:** 22 legs, 231 pairs.

| Weights | Best pair | Five | Ten | Lines |
| --- | --- | --- | --- | --- |
| Market only | Cagliari v Venezia + Como v Bologna | 7.27% | | 1-1/1-0, 1-1/2-0, 1-1/1-1, 1-1/2-1, 0-1/1-0 |
| V51 live (v5 weights) | Cagliari v Venezia + Como v Bologna | 7.75% | 14.1% | 1-1/1-0, 1-1/1-1, 1-1/2-0, 1-0/1-0, 1-1/2-1 |
| v6 (offline fit) | Cagliari v Venezia + Como v Bologna | 7.52% | 13.6% | 1-1/1-0, 1-1/1-1, 1-1/2-0, 1-1/2-1, 1-0/1-0 |

The same pair and the same five lines win under every weight set. Next best under v6:
- Cagliari v Venezia + Brest v Troyes, 7.07%;
- Cagliari v Venezia + Fulham v Brentford, 7.07%.

**Worldwide (comparison only):**
- V51 live: Algeciras v Teruel + Avispa Fukuoka v FC Tokyo, 9.30%;
- v6: Algeciras v Teruel + Municipal v Mixco, 9.07%.
