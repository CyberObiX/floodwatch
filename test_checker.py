"""Tests for FloodWatch."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEMO_COMMUNITIES,
    Community,
    alert_log,
    list_communities,
    lookup_community,
    predict,
    rank_communities,
    score_level,
    score_pattern,
    score_rainfall,
    score_trend,
)

HERE = Path(__file__).parent.parent


class TestRainfallScoring(unittest.TestCase):
    def test_light_rain_scores_zero(self):
        points, _detail = score_rainfall(30.0)
        self.assertEqual(points, 0)

    def test_moderate_rain_scores_ten(self):
        points, _detail = score_rainfall(85.0)
        self.assertEqual(points, 10)

    def test_heavy_rain_scores_twenty(self):
        points, _detail = score_rainfall(110.0)
        self.assertEqual(points, 20)

    def test_very_heavy_rain_scores_twenty_eight(self):
        points, _detail = score_rainfall(180.0)
        self.assertEqual(points, 28)

    def test_extreme_rain_scores_max(self):
        points, _detail = score_rainfall(210.0)
        self.assertEqual(points, 35)

    def test_negative_rainfall_treated_as_zero(self):
        points, _detail = score_rainfall(-5.0)
        self.assertEqual(points, 0)

    def test_boundary_50mm_scores_ten(self):
        points, _detail = score_rainfall(50.0)
        self.assertEqual(points, 10)

    def test_boundary_150mm_scores_twenty_eight(self):
        points, _detail = score_rainfall(150.0)
        self.assertEqual(points, 28)


class TestLevelScoring(unittest.TestCase):
    def _community(self, level, danger=9.0):
        return Community("TST-01", "Test Village", "River Test",
                         0.0, level, danger, "steady")

    def test_far_below_danger_scores_zero(self):
        points, _detail = score_level(self._community(2.8, 6.0))
        self.assertEqual(points, 0)

    def test_well_below_danger_scores_eight(self):
        points, _detail = score_level(self._community(5.2, 7.5))
        self.assertEqual(points, 8)

    def test_one_metre_below_scores_sixteen(self):
        points, _detail = score_level(self._community(6.8, 8.0))
        self.assertEqual(points, 16)

    def test_under_one_metre_below_scores_twenty_four(self):
        points, _detail = score_level(self._community(7.6, 8.5))
        self.assertEqual(points, 24)

    def test_within_half_metre_scores_thirty_two(self):
        points, _detail = score_level(self._community(8.9, 9.0))
        self.assertEqual(points, 32)

    def test_at_danger_level_scores_max(self):
        points, _detail = score_level(self._community(9.0, 9.0))
        self.assertEqual(points, 40)

    def test_above_danger_level_scores_max(self):
        points, _detail = score_level(self._community(9.4, 9.0))
        self.assertEqual(points, 40)


class TestTrendScoring(unittest.TestCase):
    def test_rising_scores_fifteen(self):
        points, _detail = score_trend("rising")
        self.assertEqual(points, 15)

    def test_steady_scores_five(self):
        points, _detail = score_trend("steady")
        self.assertEqual(points, 5)

    def test_falling_scores_zero(self):
        points, _detail = score_trend("falling")
        self.assertEqual(points, 0)

    def test_unknown_trend_scores_five(self):
        points, _detail = score_trend("mystery")
        self.assertEqual(points, 5)


class TestCombinedPattern(unittest.TestCase):
    def test_heavy_rain_near_danger_adds_ten(self):
        community = Community("TST-01", "Test Village", "River Test",
                              210.0, 8.9, 9.0, "rising")
        points, _detail = score_pattern(community)
        self.assertEqual(points, 10)

    def test_heavy_rain_and_rising_adds_five(self):
        community = Community("TST-01", "Test Village", "River Test",
                              180.0, 7.6, 8.5, "rising")
        points, _detail = score_pattern(community)
        self.assertEqual(points, 5)

    def test_heavy_rain_but_falling_adds_nothing(self):
        community = Community("TST-01", "Test Village", "River Test",
                              180.0, 5.0, 8.5, "falling")
        points, _detail = score_pattern(community)
        self.assertEqual(points, 0)

    def test_light_rain_adds_nothing(self):
        community = Community("TST-01", "Test Village", "River Test",
                              30.0, 8.9, 9.0, "rising")
        points, _detail = score_pattern(community)
        self.assertEqual(points, 0)


class TestLookup(unittest.TestCase):
    def test_lookup_by_community_name(self):
        community = lookup_community("Ada Riverside")
        self.assertIsNotNone(community)
        self.assertEqual(community.code, "FLD-01")

    def test_lookup_by_code(self):
        community = lookup_community("FLD-06")
        self.assertIsNotNone(community)
        self.assertEqual(community.name, "Omu Farmland")

    def test_lookup_case_insensitive(self):
        community = lookup_community("fld-01")
        self.assertIsNotNone(community)
        self.assertEqual(community.name, "Ada Riverside")

    def test_lookup_unique_partial_name(self):
        community = lookup_community("Koro Island")
        self.assertIsNotNone(community)
        self.assertEqual(community.code, "FLD-04")

    def test_lookup_ambiguous_partial_returns_none(self):
        # "Ada" matches two communities, so it must not guess one.
        self.assertIsNone(lookup_community("Ada"))

    def test_lookup_unknown_community_returns_none(self):
        self.assertIsNone(lookup_community("Nowhere Village"))

    def test_lookup_empty_input_returns_none(self):
        self.assertIsNone(lookup_community(""))
        self.assertIsNone(lookup_community("   "))
        self.assertIsNone(lookup_community(None))

    def test_demo_communities_count(self):
        self.assertEqual(len(DEMO_COMMUNITIES), 8)
        self.assertEqual(len(list_communities()), 8)


class TestPredictEndToEnd(unittest.TestCase):
    def test_highest_risk_community_scores_evacuate(self):
        report = predict("Ada Riverside")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 92)
        self.assertEqual(report.level, "EVACUATE")

    def test_second_risk_community(self):
        report = predict("FLD-02")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 72)
        self.assertEqual(report.level, "EVACUATE")

    def test_warning_community(self):
        report = predict("Ibe Creekside")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 51)
        self.assertEqual(report.level, "WARNING")

    def test_warning_community_steady_river(self):
        report = predict("Koro Island")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 41)
        self.assertEqual(report.level, "WARNING")

    def test_watch_community(self):
        report = predict("Omu Farmland")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 33)
        self.assertEqual(report.level, "WATCH")

    def test_watch_community_falling_river(self):
        report = predict("Ada North Bank")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 28)
        self.assertEqual(report.level, "WATCH")

    def test_safe_community(self):
        report = predict("Ibe Fishing Camp")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 15)
        self.assertEqual(report.level, "SAFE")

    def test_driest_community_scores_zero(self):
        report = predict("Koro Market")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 0)
        self.assertEqual(report.level, "SAFE")
        factors = {f.factor: f.points for f in report.findings}
        self.assertEqual(factors["rainfall"], 0)
        self.assertEqual(factors["river_level"], 0)
        self.assertEqual(factors["trend"], 0)

    def test_unknown_community_returns_none(self):
        self.assertIsNone(predict("Not A Real Place"))

    def test_empty_input_returns_none(self):
        self.assertIsNone(predict(""))
        self.assertIsNone(predict(None))

    def test_every_factor_has_a_finding(self):
        report = predict("Ada Riverside")
        self.assertIsNotNone(report)
        factors = {f.factor for f in report.findings}
        self.assertEqual(
            factors,
            {"rainfall", "river_level", "trend", "combined_pattern"},
        )
        for finding in report.findings:
            self.assertIn("DEMO", finding.detail)

    def test_score_is_capped_at_100(self):
        for community in DEMO_COMMUNITIES:
            report = predict(community.name)
            self.assertIsNotNone(report)
            self.assertLessEqual(report.score, 100)
            self.assertGreaterEqual(report.score, 0)

    def test_score_matches_sum_of_findings(self):
        for community in DEMO_COMMUNITIES:
            report = predict(community.name)
            self.assertIsNotNone(report)
            raw = sum(f.points for f in report.findings)
            self.assertEqual(report.score, min(100, raw))

    def test_evacuate_advice_says_leave_now(self):
        report = predict("Ada Riverside")
        self.assertIsNotNone(report)
        joined = " ".join(report.advice).lower()
        self.assertIn("leave now", joined)
        self.assertIn("do not walk or drive through floodwater", joined)

    def test_warning_advice_says_be_ready_to_leave(self):
        report = predict("Ibe Creekside")
        self.assertIsNotNone(report)
        joined = " ".join(report.advice).lower()
        self.assertIn("be ready to leave at short notice", joined)

    def test_advice_always_states_demo_limit(self):
        for community in DEMO_COMMUNITIES:
            report = predict(community.name)
            self.assertIsNotNone(report)
            joined = " ".join(report.advice)
            self.assertIn("DEMO", joined)
            self.assertIn("NOT a real flood warning", joined)


class TestRanking(unittest.TestCase):
    def test_ranking_covers_all_communities(self):
        ranked = rank_communities()
        self.assertEqual(len(ranked), 8)

    def test_ranking_is_highest_first(self):
        ranked = rank_communities()
        scores = [r.score for r in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_ranking_order(self):
        ranked = rank_communities()
        names = [r.community.name for r in ranked]
        self.assertEqual(names[0], "Ada Riverside")
        self.assertEqual(names[1], "Omu Landing")
        self.assertEqual(names[2], "Ibe Creekside")
        self.assertEqual(names[-1], "Koro Market")

    def test_all_four_levels_present(self):
        levels = {r.level for r in rank_communities()}
        self.assertEqual(levels, {"SAFE", "WATCH", "WARNING", "EVACUATE"})


class TestAlertLog(unittest.TestCase):
    def test_alert_log_covers_warning_and_evacuate_only(self):
        alerts = alert_log()
        self.assertEqual(len(alerts), 4)
        for alert in alerts:
            self.assertIn(alert.level, {"WARNING", "EVACUATE"})

    def test_alert_log_order_highest_first(self):
        alerts = alert_log()
        names = [a.community for a in alerts]
        self.assertEqual(names, ["Ada Riverside", "Omu Landing",
                                 "Ibe Creekside", "Koro Island"])
        scores = [a.score for a in alerts]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_alert_log_messages_mention_demo(self):
        for alert in alert_log():
            self.assertIn("DEMO", alert.message)

    def test_safe_communities_not_in_alert_log(self):
        names = {a.community for a in alert_log()}
        self.assertNotIn("Koro Market", names)
        self.assertNotIn("Ibe Fishing Camp", names)
        self.assertNotIn("Omu Farmland", names)


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Ada Riverside", result.stdout)
        self.assertIn("92/100", result.stdout)
        self.assertIn("EVACUATE", result.stdout)
        self.assertIn("Alert log", result.stdout)

    def test_cli_single_community_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--community", "Ibe Creekside"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("51/100", result.stdout)
        self.assertIn("WARNING", result.stdout)

    def test_cli_all_communities_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--community", "all"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Koro Market", result.stdout)

    def test_cli_alerts_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--alerts"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Ada Riverside", result.stdout)
        self.assertIn("EVACUATE", result.stdout)
        self.assertNotIn("Koro Market", result.stdout)

    def test_cli_unknown_community_exits_nonzero(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--community", "Nowhere Village"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unknown community", result.stdout)

    def test_cli_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--community", "FLD-01", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["score"], 92)
        self.assertEqual(data["level"], "EVACUATE")
        self.assertTrue(data["community_data"]["demo"])


if __name__ == "__main__":
    unittest.main()
