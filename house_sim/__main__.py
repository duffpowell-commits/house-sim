"""Explicit batch acquisition; no background scheduler or live polling."""
import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

from .data import (DataError, ESPN, NBA_HEADERS, fetch, leaguegamelog_url,
                   parse_game_log_report, parse_injuries, parse_schedule, scoreboard_url)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("data/cache"))
    parser.add_argument("--date", type=date.fromisoformat, required=True,
                        help="ESPN scoreboard date YYYY-MM-DD")
    parser.add_argument("--season", action="append", required=True, help="NBA season YYYY-YY; repeat for history")
    args = parser.parse_args(argv)
    requests = [("espn-scoreboard", scoreboard_url(args.date), parse_schedule, None),
                ("espn-injuries", ESPN + "/injuries", parse_injuries, None)]
    for season in dict.fromkeys(args.season):
        requests.append(("nba-game-log", leaguegamelog_url(season), parse_game_log_report, NBA_HEADERS))
    results, warnings = [], []
    for index, (source, url, parse, headers) in enumerate(requests):
        if index:
            time.sleep(1)
        try:
            snap = fetch(args.cache, source, url, headers=headers)
            parsed = parse(snap.data)
            if source == "nba-game-log":
                records, excluded = parsed
                warnings.extend(excluded)
            else:
                records = parsed
            results.append({"source": source, "url": url, "snapshot": str(snap.path),
                            "retrieved_at_utc": snap.retrieved_at.isoformat(),
                            "sha256": snap.sha256, "records": len(records)})
            if not records:
                warnings.append(f"{source}: zero records returned; verify coverage")
        except DataError as exc:
            warnings.append(str(exc))
    print(json.dumps({"snapshots": results, "warnings": warnings}, indent=2))
    for warning in warnings:
        print("WARNING:", warning, file=sys.stderr)
    return 1 if warnings else 0


if __name__ == "__main__":
    raise SystemExit(main())
