import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from house_sim.data import (DataError, cache_bytes, leaguegamelog_url,
    parse_game_log, parse_game_log_report, parse_injuries, parse_schedule, read_snapshot, upcoming_games)

NOW = datetime(2026, 12, 26, 3, tzinfo=timezone.utc)


def schedule(state="pre", completed=False, tip="2026-12-26T18:00Z", valid=True):
    return {"events": [{"id": "1", "date": tip, "competitions": [{
        "timeValid": valid, "neutralSite": False,
        "competitors": [{"homeAway": "home", "team": {"abbreviation": "WSH"}, "score": "100"},
                        {"homeAway": "away", "team": {"abbreviation": "GS"}, "score": "101"}],
        "status": {"type": {"state": state, "completed": completed}}}]}]}


def box_log(minutes=240):
    return {"resultSets": [{"name": "LeagueGameLog",
        "headers": ["GAME_ID", "GAME_DATE", "TEAM_ABBREVIATION", "MATCHUP", "WL",
                    "MIN", "FGA", "FTA", "OREB", "TOV", "PTS"],
        "rowSet": [["1", "2026-12-24", "BOS", "BOS vs. NYK", "W", minutes, 90, 20, 10, 12, 110],
                   ["1", "2026-12-24", "NYK", "NYK @ BOS", "L", minutes, 88, 22, 8, 10, 100]]}]}


class TestSnapshots(unittest.TestCase):
    def test_cache_readback_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            raw = json.dumps(schedule()).encode()
            a = cache_bytes(root, "espn-scoreboard", "https://example.test", raw, NOW)
            b = cache_bytes(root, "espn-scoreboard", "https://example.test", raw, NOW)
            self.assertNotEqual(a.path, b.path)
            self.assertEqual(read_snapshot(a.path).sha256, a.sha256)
            self.assertEqual(a.retrieved_at, NOW)
            self.assertEqual(a.data, schedule())
            (a.path / "raw.json").write_bytes(b"{}")
            with self.assertRaises(DataError):
                read_snapshot(a.path)

    def test_future_cache_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            snap = cache_bytes(Path(temp), "espn-scoreboard", "https://example.test",
                json.dumps(schedule()).encode(), NOW)
            with self.assertRaises(DataError):
                upcoming_games(snap, NOW - timedelta(seconds=1))
            self.assertEqual(len(upcoming_games(snap, NOW)), 1)

    def test_past_or_started_game_is_not_upcoming(self):
        for payload in [schedule(state="in"), schedule(state="post", completed=True),
                        schedule(tip="2026-12-26T01:00Z"), schedule(valid=False)]:
            with tempfile.TemporaryDirectory() as temp:
                snap = cache_bytes(Path(temp), "espn-scoreboard", "https://example.test",
                    json.dumps(payload).encode(), NOW)
                self.assertEqual(upcoming_games(snap, NOW), [])


class TestParsers(unittest.TestCase):
    def test_schedule_mapping_and_final_only(self):
        game, = parse_schedule(schedule())
        self.assertEqual((game.home, game.away), ("WAS", "GSW"))
        self.assertIsNone(game.home_score)
        game, = parse_schedule(schedule(state="post", completed=True))
        self.assertEqual((game.home_score, game.away_score), (100, 101))

    def test_incomplete_schedule_is_flagged(self):
        with self.assertRaises(DataError):
            parse_schedule({})
        broken = schedule()
        del broken["events"][0]["competitions"][0]["neutralSite"]
        with self.assertRaises(DataError):
            parse_schedule(broken)

    def test_possession_formula_and_overtime_pace(self):
        base, = parse_game_log(box_log())
        overtime, = parse_game_log(box_log(265))
        self.assertEqual(base.game_date, date(2026, 12, 24))
        self.assertAlmostEqual(base.estimated_possessions, (100.8 + 99.68) / 2)
        self.assertAlmostEqual(base.pace, base.estimated_possessions)
        self.assertAlmostEqual(overtime.pace, overtime.estimated_possessions * 48 / 53)
        self.assertAlmostEqual(base.home_off_rating, 11000 / base.estimated_possessions)

    def test_unpaired_missing_or_corrupt_box_scores_rejected(self):
        data = box_log()
        data["resultSets"][0]["rowSet"].pop()
        with self.assertRaises(DataError):
            parse_game_log(data)
        data = box_log()
        data["resultSets"][0]["rowSet"][0][-1] = None
        with self.assertRaises(DataError):
            parse_game_log(data)
        data = box_log()
        data["resultSets"][0]["rowSet"][0][4] = "L"
        with self.assertRaises(DataError):
            parse_game_log(data)

    def test_neutral_or_unfinished_rows_are_quarantined_explicitly(self):
        neutral = box_log()
        neutral["resultSets"][0]["rowSet"][0][3] = "BOS @ NYK"
        games, warnings = parse_game_log_report(neutral)
        self.assertEqual(games, [])
        self.assertIn("both rows marked away", warnings[0])
        with self.assertRaises(DataError):
            parse_game_log(neutral)
        unfinished = box_log()
        for row in unfinished["resultSets"][0]["rowSet"]:
            row[4] = None
            row[-1] = 50
        games, warnings = parse_game_log_report(unfinished)
        self.assertEqual(games, [])
        self.assertIn("unconfirmed", warnings[0])

    def test_espn_athlete_id_from_actual_player_link_shape(self):
        payload = {"status": "success", "timestamp": "2026-12-26T03:00Z",
                   "injuries": [{"id": "1", "injuries": [{"athlete": {"links": [
                       {"href": "https://www.espn.com/nba/player/_/id/1234/player"}]},
                       "status": "Out", "date": "2026-12-25T23:00Z"}]}]}
        item, = parse_injuries(payload)
        self.assertEqual(item["athlete_id"], "1234")

    def test_injury_timestamps_and_missing_fields(self):
        payload = {"status": "success", "timestamp": "2026-12-26T03:00Z",
                   "injuries": [{"id": "1", "injuries": [{"athlete": {"id": "2"},
                      "status": "Out", "date": "2026-12-25T23:00Z"}]}]}
        item, = parse_injuries(payload)
        self.assertEqual(item["reported_at_utc"], "2026-12-25T23:00:00+00:00")
        with self.assertRaises(DataError):
            parse_injuries({"status": "success"})

    def test_season_validation(self):
        self.assertIn("Season=2024-25", leaguegamelog_url("2024-25"))
        with self.assertRaises(DataError):
            leaguegamelog_url("2024-29")


if __name__ == "__main__":
    unittest.main()
