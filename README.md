# House Sim v1 — NBA

House Sim is an **unpromoted** Sports Desk candidate. NBA-only, advisory probabilities only. No betting, accounts, keys, spend, leaderboard integration, or live scraping. This repository currently contains the Day 1 data-ingestion checkpoint, not a prediction engine.

## Run the checkpoint

Python 3.11+; standard library only. From the repository root:

```sh
python -m unittest discover -s tests -v
python -m house_sim --date 2026-12-26 --season 2024-25 --season 2025-26 --season 2026-27
```

The second command is an explicit batch pull, not a scheduler. Use the upcoming scoreboard date and relevant NBA season(s). Requests are sequential and spaced; no account or API key. The output is a JSON list of snapshots and warnings. A warning returns a nonzero exit code for inspection. No picks are produced.

- ESPN public NBA scoreboard: dated schedule and final scores; only confirmed pregame states with valid future tips can be selected as upcoming.
- ESPN NBA injuries: public injury notices, timestamps and stable player identifiers; later live mode must confirm injuries and use manually sourced minutes/production adjustments. The historical evaluation will use **no injury haircuts** until actual as-of-game-time evidence exists.
- NBA.com Stats `LeagueGameLog` (same underlying data endpoint as nba_api): paired team game box scores. To avoid dependency installation this checkpoint calls the endpoint directly. Per-game possessions are **estimated**, not official tracked possessions: average both teams' FGA + 0.44×FTA − OREB + TOV; pace normalized to 48 minutes including overtime. Per-100 ratings use this shared possession estimate.

Each fetch caches the original bytes plus retrieval timestamp (UTC), source URL, length and SHA-256 under `data/cache/`. Cache snapshots are unique and hash-checked on read; malformed or missing inputs raise explicit warnings. The cache is local working data, excluded from source control; the checkpoint commits only coverage counts and digests, not full third-party responses. Before claiming a frozen evaluation, retain the exact input cache in a durable approved location with a manifest.

Historical NBA logs have date-level rather than verified tip/final timestamps. Later chronological evaluation must use prior-day games only, never same-day results; venue exceptions are quarantined until independently verified. Live predictions must use a cached snapshot retrieved at or before the prediction timestamp and must not include games already started. No use of current injury flags against historical games.

## Locked scope and safeguards

Frozen research: [docs/house-sim-research-2026-12-25.md](docs/house-sim-research-2026-12-25.md). Additional gate decisions: [docs/SCOPE.md](docs/SCOPE.md). Day 1 evidence: [docs/day1-smoke.json](docs/day1-smoke.json) and [docs/DAY1.md](docs/DAY1.md).

1. Chronological multi-season backtest; only pregame information.
2. Compare identical held-out games against simple Elo + home-court advantage.
3. Report Brier score, hit rate and probability-bin calibration/ECE for both models.
4. Freeze a model version/configuration before any live or untouched evaluation; no retrospective edits.
5. Promotion requires lower Brier score than Elo on at least 200 unseen games, independent review and Torque's final gate. The separate 20-pregame-pick leaderboard minimum does not establish promotion.

Day 2: ratings, Elo benchmark and 10,000-run score-distribution simulation. Day 3: chronological evaluation and report. Day 4: regressions, version freeze and independent cross-review. Possession-by-possession simulation, isotonic recalibration, NFL, automated lineups and betting are outside v1.
