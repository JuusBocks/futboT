"""Offline contract tests; no database, API keys, or requests to ESPN."""

import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import unittest

from futbot import preview
from scoreboard import COMMANDS, chunks, render

FIXTURES = json.loads(
    (Path(__file__).resolve().parents[1] / "examples" / "demo.json").read_text(encoding="utf-8")
)


class TestScoreboard(unittest.TestCase):
    def test_demo_exercises_every_command(self):
        output = io.StringIO()
        with redirect_stdout(output):
            preview()
        for name in COMMANDS:
            self.assertIn(f"!{name}", output.getvalue())
        self.assertNotIn("No data available", output.getvalue())

    def test_home_team_is_first_even_when_received_second(self):
        message = render("ucl_scores", FIXTURES["scoreboard"])
        self.assertIn("Northbridge FC **2–1** Marsh Rovers", message)
        self.assertNotIn("Orchard City", message)

    def test_fixtures_only_show_scheduled_games(self):
        message = render("ucl_fixtures", FIXTURES["scoreboard"])
        self.assertIn("2027-03-17T20:00Z", message)
        self.assertNotIn("Marsh Rovers", message)

    def test_incomplete_events_do_not_hide_valid_results(self):
        data = {"events": [None, {}, {"competitions": []}, *FIXTURES["scoreboard"]["events"]]}
        self.assertIn("Final", render("ucl_scores", data))

    def test_standings_use_names_not_stat_positions(self):
        message = render("ucl_standings", FIXTURES["standings"])
        self.assertIn("1. Northbridge FC · 13 pts", message)
        self.assertIn("2. Marsh Rovers · 10 pts", message)

    def test_no_invented_ranks(self):
        data = {"standings": {"entries": [{"team": {"displayName": "Test"}, "stats": []}]}}
        self.assertIn("No data", render("ucl_standings", data))

    def test_team_matching_is_case_insensitive(self):
        self.assertIn("NBR", render("ucl_team_stats", FIXTURES["teams"], " BRIDGE "))
        self.assertIn("Usage:", render("ucl_team_stats", {}, ""))
        self.assertIn("No matching", render("ucl_team_stats", FIXTURES["teams"], "other"))

    def test_news_does_not_require_links_or_list_more_than_five(self):
        data = {"articles": [{"headline": f"Report {n}"} for n in range(9)]}
        message = render("ucl_news", data)
        self.assertEqual(message.count("Report "), 5)

    def test_empty_response_and_unexpected_schema(self):
        for command in COMMANDS:
            self.assertTrue(render(command, {}, "Test").startswith("No "))
        with self.assertRaises(ValueError):
            render("ucl_news", [])

    def test_chunk_boundaries(self):
        self.assertEqual(list(chunks("abc\ndef\ngh", 7)), ["abc\ndef", "gh"])
        self.assertEqual(list(chunks("a" * 4000)), ["a" * 1900, "a" * 1900, "a" * 200])
