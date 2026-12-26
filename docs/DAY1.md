# Day 1 checkpoint — data ingestion

Started Dec 25, 2026, 9:34 PM CT, following the unblock. Base main spec SHA-256 verified byte for byte. Scope is locked in SCOPE.md.

Live no-key smoke snapshots were acquired Dec 25 CT (Dec 26 UTC); provenance and digests are in day1-smoke.json. Replayed the original cached bytes through the final parser version.

| Feed | Accepted | Quarantined |
| --- | ---: | ---: |
| ESPN Dec 26 schedule | 8 | 0 |
| ESPN injury flags | 110 | 0 |
| NBA 2024–25 regular season | 1,225 | 5 |
| NBA 2025–26 regular season | 1,225 | 5 |
| NBA 2026–27 regular season to snapshot | 454 | 2 |

These are ingestion counts, NOT prediction grades or a backtest. Eleven NBA games have ambiguous both-away designations and are explicitly quarantined; a twelfth has no confirmed win/loss flags and is quarantined. No guessed home orientation or final result. An injury payload lacked a direct athlete ID; the stable ID was recovered from the explicit ESPN player URL. Unit tests cover these observed cases, malformed inputs, cache digest failures, pregame timestamp guards, and estimated possession math.

Local verification: `python -m unittest discover -s tests -v` — 11 tests passed. Raw input cache remains runtime-local, and this committed manifest does not establish durable input replay across workspaces. The immutable archive for actual held-out evaluation is still required. The NBA.com endpoint is accessed directly rather than installing nba_api; possession counts are estimated from box-score inputs, not NBA official advanced totals. Official injury-report confirmation, manual production/minutes haircuts, neutral-venue cross-checks, chronological fitting, frozen candidate, backtest and holdout metrics remain open.

Next: implement ratings/Elo, conservative prior-day historical cutoff, numerical simulation and guard tests. No live picks, promotion, or actual backtest run at this checkpoint.
