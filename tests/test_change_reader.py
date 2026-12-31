import unittest
from pathlib import Path

from change_reader.__main__ import report
from change_reader.domain import load_domain
from change_reader.grade import grade, rank_correlation
from change_reader.rank import ranked, score
from change_reader.read import read_changes
from change_reader.tag import members, shared_report, split

SAMPLE = Path(__file__).parents[1] / "sample_data"

# A second, unrelated kind of list. It checks that nothing in the code is about games.
SHOP = {
    "lower_is_better": ["price", "wait"], "lower_is_better_except": ["price match"],
    "group_rules": [{"words": ["delivery"], "group": "online shoppers"}], "default_group": "all shoppers",
    "subjects": {"North store": [], "South store": ["online shoppers"]},
    "shared": {"Loyalty card": 40}, "easy_to_miss": {"min_reach": 10, "min_list_length": 3},
}


class Reading(unittest.TestCase):
    def test_direction(self):
        text = "North store: price 10 -> 12\nNorth store: opening hours 8h -> 10h\nSouth store: price match limit 5 -> 6"
        changes, unread = read_changes(text, SHOP)
        self.assertEqual([c.helps for c in changes], [False, True, True])
        self.assertEqual(unread, [])

    def test_no_move_is_neither(self):
        self.assertIsNone(read_changes("North store: price 10 -> 10", SHOP)[0][0].helps)

    def test_unreadable_lines_are_reported(self):
        changes, unread = read_changes("# note\n\nSouth store feels nicer now", SHOP)
        self.assertEqual((changes, unread), ([], ["South store feels nicer now"]))

    def test_percent(self):
        c = read_changes("A: x 10% -> 14%\nB: x 0 -> 3\nC: x -10 -> -12", SHOP)[0]
        self.assertEqual([c[0].percent, c[1].percent, c[2].percent], [40, None, -20])


class Tagging(unittest.TestCase):
    def setUp(self):
        self.changes, _ = read_changes(
            "North store: price 10 -> 12\nLoyalty card: delivery discount 10 -> 14\nWest store: price 3 -> 2", SHOP)

    def test_split(self):
        direct, shared, unknown = split(self.changes, SHOP)
        self.assertEqual([len(direct), len(shared), len(unknown)], [1, 1, 1])

    def test_group_and_easy_to_miss(self):
        _, shared, _ = split(self.changes, SHOP)
        row = shared_report(shared, SHOP, 3)[0]
        self.assertEqual((row["group"], row["easy_to_miss"]), ("online shoppers", True))
        self.assertFalse(shared_report(shared, SHOP, 2)[0]["easy_to_miss"])
        self.assertEqual(members("online shoppers", SHOP), ["South store"])


class RankingAndGrading(unittest.TestCase):
    def test_score_is_capped(self):
        changes, _ = read_changes("\n".join(["North store: price 1 -> 2"] * 9), SHOP)
        self.assertEqual(score(changes, SHOP["subjects"]), {"North store": -5, "South store": 0})

    def test_ranked_order(self):
        self.assertEqual(ranked({"b": 1, "a": 1, "c": -2}), [("a", 1), ("b", 1), ("c", -2)])

    def test_rank_correlation(self):
        self.assertAlmostEqual(rank_correlation([1, 2, 3], [10, 20, 30]), 1)
        self.assertAlmostEqual(rank_correlation([1, 2, 3], [3, 2, 1]), -1)
        self.assertEqual(rank_correlation([1, 1], [1, 2]), 0)

    def test_calls_are_judged_against_the_middle(self):
        g = grade({"a": -1, "b": 0, "c": 1}, {"a": 0.1, "b": 0.5, "c": 0.4}, shuffles=50)
        self.assertEqual((g["harm_right"], g["harm_calls"], g["help_right"], g["help_calls"]), (1, 1, 0, 1))

    def test_mismatched_names_stop(self):
        with self.assertRaises(ValueError):
            grade({"a": 1}, {"b": 1})


class Sample(unittest.TestCase):
    def test_every_line_is_used(self):
        for season in ["spring", "autumn"]:
            text = report(SAMPLE / f"{season}_changes.txt", SAMPLE / "domain.json", SAMPLE / f"{season}_outcomes.csv")
            self.assertNotIn("NOT USED", text)
            self.assertIn("HOW THE CALLS DID", text)

    def test_domain_loads(self):
        self.assertEqual(len(load_domain(SAMPLE / "domain.json")["subjects"]), 24)


if __name__ == "__main__":
    unittest.main()
