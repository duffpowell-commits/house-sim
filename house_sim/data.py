"""Nightly, explicit NBA data acquisition and immutable timestamped snapshots."""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4


class DataError(ValueError):
    """An explicit data-integrity or completeness failure."""


ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
NBA = "https://stats.nba.com/stats"
NBA_HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://www.nba.com/",
    "Origin": "https://www.nba.com",
    "Accept": "application/json",
}
ESPN_ABBREVIATIONS = {"GS": "GSW", "NO": "NOP", "NY": "NYK", "SA": "SAS",
                      "UTAH": "UTA", "WSH": "WAS", "BKN": "BKN", "PHX": "PHX"}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso(value: datetime) -> str:
    if value.tzinfo is None:
        raise DataError("timezone-aware timestamp required")
    return value.astimezone(timezone.utc).isoformat()


def timestamp(value: str) -> datetime:
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise DataError("timezone missing from source timestamp")
    return result.astimezone(timezone.utc)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Snapshot:
    path: Path
    source: str
    url: str
    retrieved_at: datetime
    sha256: str
    data: object


def cache_bytes(root: Path, source: str, url: str, raw: bytes,
                retrieved_at: datetime) -> Snapshot:
    if not re.fullmatch(r"[a-z0-9_-]+", source):
        raise DataError("invalid source label")
    timestamp_text = iso(retrieved_at)
    # Unique directories and exclusive writes preserve all attempts without overwrite.
    path = root / source / (retrieved_at.strftime("%Y%m%dT%H%M%S%f") + "-" + uuid4().hex)
    path.mkdir(parents=True, exist_ok=False)
    metadata = {"source": source, "url": url, "retrieved_at_utc": timestamp_text,
                "sha256": digest(raw), "bytes": len(raw)}
    (path / "raw.json").write_bytes(raw)
    (path / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return read_snapshot(path)


def read_snapshot(path: Path) -> Snapshot:
    try:
        meta = json.loads((path / "metadata.json").read_text(encoding="utf-8"))
        raw = (path / "raw.json").read_bytes()
        if digest(raw) != meta["sha256"] or len(raw) != meta["bytes"]:
            raise DataError(f"cache digest/size mismatch: {path}")
        return Snapshot(path, meta["source"], meta["url"], timestamp(meta["retrieved_at_utc"]),
                        meta["sha256"], json.loads(raw))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise DataError(f"invalid cached snapshot {path}: {exc}") from exc


def fetch(root: Path, source: str, url: str, *, headers: dict | None = None,
          timeout: int = 30) -> Snapshot:
    try:
        with urlopen(Request(url, headers=headers or {"Accept": "application/json"}),
                     timeout=timeout) as response:
            raw = response.read()
        # Capture when full input arrived, not the start of the request.
        return cache_bytes(root, source, url, raw, utc_now())
    except (OSError, ValueError) as exc:
        raise DataError(f"{source} unavailable ({url}): {exc}") from exc


def scoreboard_url(day: date) -> str:
    return f"{ESPN}/scoreboard?dates={day:%Y%m%d}&limit=100"


def leaguegamelog_url(season: str, season_type: str = "Regular Season") -> str:
    if not re.fullmatch(r"\d{4}-\d{2}", season) or (int(season[:4]) + 1) % 100 != int(season[-2:]):
        raise DataError("season must be consecutive years YYYY-YY")
    if season_type not in {"Regular Season", "Playoffs"}:
        raise DataError("unsupported season type")
    query = urlencode({"Counter": 0, "Direction": "ASC", "LeagueID": "00",
                       "PlayerOrTeam": "T", "Season": season, "SeasonType": season_type,
                       "Sorter": "DATE"})
    return f"{NBA}/leaguegamelog?{query}"


@dataclass(frozen=True)
class ScheduleGame:
    game_id: str
    tipoff_utc: datetime
    home: str
    away: str
    state: str
    neutral_site: bool
    home_score: int | None
    away_score: int | None
    time_valid: bool


def parse_schedule(data: dict) -> list[ScheduleGame]:
    games = []
    seen = set()
    try:
        for event in data["events"]:
            competition, = event["competitions"]
            teams = {c["homeAway"]: c for c in competition["competitors"]}
            if len(competition["competitors"]) != 2 or set(teams) != {"home", "away"}:
                raise DataError("invalid home/away pairing")
            home, away = teams["home"], teams["away"]
            status = competition["status"]["type"]
            state = status["state"]
            if state not in {"pre", "in", "post"}:
                raise DataError(f"unrecognized ESPN game state {state}")
            final = status["completed"] is True
            game_id = str(event["id"])
            if game_id in seen:
                raise DataError(f"duplicate ESPN game {game_id}")
            seen.add(game_id)
            def team(c):
                abbr = c["team"]["abbreviation"]
                return ESPN_ABBREVIATIONS.get(abbr, abbr)
            h, a = team(home), team(away)
            if h == a:
                raise DataError(f"same-team matchup {game_id}")
            games.append(ScheduleGame(game_id, timestamp(event["date"]), h, a, state,
                         bool(competition["neutralSite"]), int(home["score"]) if final else None,
                         int(away["score"]) if final else None, competition["timeValid"] is True))
    except (KeyError, TypeError, ValueError) as exc:
        raise DataError(f"ESPN schedule malformed: {exc}") from exc
    return sorted(games, key=lambda g: (g.tipoff_utc, g.game_id))


def upcoming_games(snapshot: Snapshot, as_of: datetime) -> list[ScheduleGame]:
    if as_of.tzinfo is None or snapshot.retrieved_at > as_of:
        raise DataError("schedule snapshot not available at prediction time")
    return [g for g in parse_schedule(snapshot.data)
            if g.state == "pre" and g.time_valid and g.tipoff_utc > as_of]


@dataclass(frozen=True)
class TeamGame:
    game_id: str
    game_date: date
    home: str
    away: str
    home_points: int
    away_points: int
    estimated_possessions: float
    game_minutes: float

    @property
    def pace(self) -> float:
        return self.estimated_possessions * 48 / self.game_minutes

    @property
    def home_off_rating(self) -> float:
        return 100 * self.home_points / self.estimated_possessions

    @property
    def away_off_rating(self) -> float:
        return 100 * self.away_points / self.estimated_possessions


def parse_game_log_report(data: dict) -> tuple[list[TeamGame], list[str]]:
    """Pair NBA.com LeagueGameLog rows; estimate possessions from box-score counts.

    NBA team MIN is total player minutes (240 in regulation). We use the mean
    of both teams' possession estimates, with overtime-normalized pace.
    This is not an official tracked-possession count.
    """
    groups = {}
    try:
        result, = [r for r in data["resultSets"] if r["name"] == "LeagueGameLog"]
        headers = result["headers"]
        required = {"GAME_ID", "GAME_DATE", "TEAM_ABBREVIATION", "MATCHUP", "WL",
                    "MIN", "FGA", "FTA", "OREB", "TOV", "PTS"}
        if len(set(headers)) != len(headers) or not required <= set(headers):
            raise DataError("NBA game log missing or duplicate required columns")
        for values in result["rowSet"]:
            if len(values) != len(headers):
                raise DataError("NBA game log row length mismatch")
            row = dict(zip(headers, values))
            groups.setdefault(str(row["GAME_ID"]), []).append(row)
        games, warnings = [], []
        for game_id, rows in groups.items():
            if len(rows) != 2:
                raise DataError(f"game {game_id}: expected exactly two team rows")
            homes = [r for r in rows if " vs. " in r["MATCHUP"]]
            aways = [r for r in rows if " @ " in r["MATCHUP"]]
            if len(homes) != 1 or len(aways) != 1:
                if (len(aways) == 2 and rows[0]["TEAM_ABBREVIATION"] != rows[1]["TEAM_ABBREVIATION"]
                    and rows[0]["GAME_DATE"] == rows[1]["GAME_DATE"]
                    and rows[0]["MATCHUP"] == f'{rows[0]["TEAM_ABBREVIATION"]} @ {rows[1]["TEAM_ABBREVIATION"]}'
                    and rows[1]["MATCHUP"] == f'{rows[1]["TEAM_ABBREVIATION"]} @ {rows[0]["TEAM_ABBREVIATION"]}'):
                    warnings.append(f"game {game_id}: both rows marked away; quarantined until venue/home designation independently verified")
                    continue
                raise DataError(f"game {game_id}: ambiguous home/away")
            h, a = homes[0], aways[0]
            if (h["GAME_DATE"] != a["GAME_DATE"] or h["TEAM_ABBREVIATION"] == a["TEAM_ABBREVIATION"]
                or h["MATCHUP"] != f'{h["TEAM_ABBREVIATION"]} vs. {a["TEAM_ABBREVIATION"]}'
                or a["MATCHUP"] != f'{a["TEAM_ABBREVIATION"]} @ {h["TEAM_ABBREVIATION"]}'):
                raise DataError(f"game {game_id}: inconsistent team rows")
            def num(r, key):
                n = float(r[key])
                if not math.isfinite(n) or n < 0:
                    raise DataError(f"game {game_id}: invalid {key}")
                return n
            def possessions(r):
                return num(r, "FGA") + .44 * num(r, "FTA") - num(r, "OREB") + num(r, "TOV")
            if h["WL"] is None and a["WL"] is None:
                warnings.append(f"game {game_id}: missing both final result flags; quarantined as unconfirmed")
                continue
            hp, ap = num(h, "PTS"), num(a, "PTS")
            if not hp.is_integer() or not ap.is_integer() or hp == ap:
                raise DataError(f"game {game_id}: invalid final scores")
            if (h["WL"], a["WL"]) != (("W", "L") if hp > ap else ("L", "W")):
                raise DataError(f"game {game_id}: inconsistent result")
            hm, am = num(h, "MIN"), num(a, "MIN")
            if hm != am or hm < 240 or (hm - 240) % 25 != 0:
                raise DataError(f"game {game_id}: invalid total minutes")
            poss = (possessions(h) + possessions(a)) / 2
            if poss <= 0:
                raise DataError(f"game {game_id}: invalid possessions")
            games.append(TeamGame(game_id, date.fromisoformat(h["GAME_DATE"]),
                         h["TEAM_ABBREVIATION"], a["TEAM_ABBREVIATION"], int(hp), int(ap),
                         poss, hm / 5))
    except (KeyError, TypeError, ValueError) as exc:
        raise DataError(f"NBA game log malformed: {exc}") from exc
    return sorted(games, key=lambda g: (g.game_date, g.game_id)), warnings


def parse_game_log(data: dict) -> list[TeamGame]:
    """Strict parser: require explicit handling of quarantines."""
    games, warnings = parse_game_log_report(data)
    if warnings:
        raise DataError("; ".join(warnings))
    return games


def _athlete_id(athlete: dict) -> str:
    if athlete.get("id"):
        return str(athlete["id"])
    # ESPN's actual injury payload often supplies the stable player ID only in its player link.
    ids = set()
    for link in athlete.get("links", []):
        found = re.match(r"^https://(?:www\.)?espn\.com/nba/player/(?:_/)id/(\d+)(?:/|$)", link.get("href", ""))
        if found:
            ids.add(found.group(1))
    if len(ids) != 1:
        raise DataError("missing or ambiguous ESPN athlete ID")
    return ids.pop()


def parse_injuries(data: dict) -> list[dict]:
    """Preserve provider update times; no injury is inferred from missing records."""
    try:
        if data["status"] != "success":
            raise DataError("injury provider did not return success")
        timestamp(data["timestamp"])
        result = []
        for team in data["injuries"]:
            for injury in team["injuries"]:
                result.append({"team_id": str(team["id"]), "athlete_id": _athlete_id(injury["athlete"]),
                               "status": injury["status"], "reported_at_utc": iso(timestamp(injury["date"]))})
        return result
    except (KeyError, TypeError, ValueError) as exc:
        raise DataError(f"ESPN injuries malformed: {exc}") from exc
