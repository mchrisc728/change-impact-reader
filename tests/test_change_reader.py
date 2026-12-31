import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from change_reader.__main__ import main, report
from change_reader.compare import as_changes, compare, mark
from change_reader.domain import load_domain
from change_reader.grade import grade, rank_correlation
from change_reader.rank import ranked, score
from change_reader.read import read_changes
from change_reader.show import as_html, as_text
from change_reader.tag import members, shared_report, split

SAMPLE = Path(__file__).parents[1] / "sample_data"

# A second, unrelated kind of list. It checks that nothing in the code is about games.
SHOP = {
    "lower_is_better": ["price", "wait"], "lower_is_better_except": ["price match"],
    "group_rules": [{"words": ["delivery"], "group": "online shoppers"}], "default_group": "all shoppers",
    "subjects": {"North store": [], "South store": ["online shoppers"]},
    "shared": {"Loyalty card": 40}, "easy_to_miss": {"min_reach": 10, "min_list_length": 3},
}


class Comparing(unittest.TestCase):
    def pair(self, name, old, new, key=None):
        with tempfile.TemporaryDirectory() as d:
            for side, text in (("a", old), ("b", new)):
                (Path(d) / side).mkdir()
                (Path(d) / side / name).write_bytes(text if isinstance(text, bytes) else text.encode())
            return compare(Path(d) / "a", Path(d) / "b", key)[0]

    def facts(self, result):
        return {(d.kind, d.where, d.old, d.new) for d in result.diffs}

    def test_sample_folders(self):
        r = {x.name: x for x in compare(SAMPLE / "before", SAMPLE / "after")}
        self.assertEqual({n: x.status for n, x in r.items()}, {
            "contact.txt": "same", "flyer.txt": "removed", "spring_flyer.txt": "added", "opening_hours.txt": "renamed",
            "prices.csv": "changed", "returns.txt": "changed", "settings.json": "changed"})
        self.assertIn(("changed", "Desk lamp: price", "24.00", "26.40"), self.facts(r["prices.csv"]))
        self.assertEqual(len(r["prices.csv"].diffs), 9)

    def test_row_order_and_number_format_are_not_changes(self):
        self.assertEqual(self.pair("t.csv", "id,n\nx,10\ny,2\n", "id,n\ny,2.0\nx,10.0\n").diffs, [])

    def test_codes_are_not_numbers(self):
        self.assertEqual(self.facts(self.pair("t.csv", "id,zip\nx,007\n", "id,zip\nx,7\n")), {("changed", "x: zip", "007", "7")})

    def test_table_without_a_key_goes_line_by_line(self):
        r = self.pair("t.csv", "a,b\n1,2\n1,2\n", "a,b\n1,2\n1,2\n1,3\n")
        self.assertIn("line by line", r.note)
        self.assertEqual(self.facts(r), {("added", "line 4", "", "1,3")})

    def test_json_lists_match_by_name(self):
        r = self.pair("t.json", '{"s":[{"id":1,"v":2},{"id":2,"v":3}]}', '{"s":[{"id":2,"v":3},{"id":1,"v":5}]}')
        self.assertEqual(self.facts(r), {("changed", "s[1].v", "2", "5")})

    def test_broken_json_is_still_compared(self):
        self.assertIn("not valid JSON", self.pair("t.json", "{oops", "{oops now").note)

    def test_moved_line_is_not_a_change(self):
        self.assertEqual(self.pair("t.txt", "one\ntwo\nthree\n", "three\none\ntwo\n").diffs, [])

    def test_words_are_marked(self):
        self.assertEqual([p for p in mark("within 30 days", "within 14 days") if p[1] != "same"], [("30 ", "old"), ("14 ", "new")])

    def test_percent_needs_one_number_and_the_same_unit(self):
        r = self.pair("t.csv", "id,a,b,c\nx,26s,9:00,5kg\n", "id,a,b,c\nx,13s,8:00,5lb\n")
        self.assertEqual({d.where: d.percent for d in r.diffs}, {"x: a": -50, "x: b": None, "x: c": None})

    def test_binary_files(self):
        self.assertIn("not text", self.pair("t.bin", b"\0a", b"\0bc").note)

    def test_page_escapes_what_it_shows(self):
        page = as_html([self.pair("t.txt", "a b c <b>x</b>", "a b c <script>x</script>")])
        self.assertNotIn("<script>", page)

    def test_comparison_feeds_the_impact_steps(self):
        lines = as_changes(compare(SAMPLE / "before", SAMPLE / "after"))
        changes, unread = read_changes("\n".join(lines), SHOP)
        self.assertEqual((len(changes), unread), (5, []))

    def test_commands(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["compare", str(SAMPLE / "before"), str(SAMPLE / "after")])
        self.assertIn("6 added, 3 removed, 9 changed", out.getvalue())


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
