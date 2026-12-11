from datetime import date
from pathlib import Path
import re
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from xml.etree import ElementTree

from scripts import github, update


class Metrics(unittest.TestCase):
    def test_partition_and_denominator(self):
        prs = [dict(merged="2026-01-01", state="closed"), dict(merged=None, state="open"),
               dict(merged=None, state="closed")]
        self.assertEqual(update.totals(prs), (3, 1, 1, 1, "33.3%"))
        self.assertEqual(update.totals([])[-1], "—")
        with self.assertRaises(ValueError):
            update.totals([dict(merged="yesterday", state="open")])

    def test_streak_grace_and_gaps(self):
        for counts, expected in [([], (0, 0)), ([0], (0, 0)), ([1, 2, 0], (2, 2)),
                                 ([1, 2, 0, 0], (0, 2)), ([1, 1, 0, 5], (1, 2))]:
            self.assertEqual(update.streaks(dict(enumerate(counts))), expected)

    def test_markers_preserve_manual_text(self):
        original = "before\n<!-- a:start -->old<!-- a:end -->\nafter"
        expected = original.replace("old", "\n\nnew\n\n")
        for source in (original, expected):
            self.assertEqual(update.replace(source, {"a": "new"}), expected)
        for bad in ("", original * 2, "<!-- a:end --><!-- a:start -->"):
            with self.assertRaises(ValueError):
                update.replace(bad, {"a": "new"})

    def test_untrusted_title(self):
        text = update.title("x\n<!-- activity:end --> [click](file) <img>")
        self.assertNotIn("<", text)
        self.assertNotIn("](", text)
        self.assertNotIn("\n", text)

    def test_merge_order_and_limit(self):
        rows = [dict(merged=f"2026-01-0{i}", title="test", repo="a/b", number=str(i),
                     html_url="https://github.com/a/b/pull/" + str(i)) for i in range(1, 6)]
        result = update.listing(rows, True)
        self.assertEqual(result.count("Merged"), 4)
        self.assertLess(result.index("#5"), result.index("#2"))
        self.assertNotIn("#1", result)

    @patch("scripts.github.fetch")
    def test_pagination(self, fetch):
        rows = [{"id": i} for i in range(101)]
        fetch.side_effect = [dict(total_count=101, items=batch) for batch in (rows[:100], rows[100:])]
        self.assertEqual(github.pages("/search/issues?q=x", True), rows)
        self.assertIn("&page=2", fetch.call_args.args[0])
        fetch.side_effect = [dict(total_count=1001, items=[])]
        with self.assertRaises(ValueError):
            github.pages("/search/issues", True)

    @patch("scripts.github.pages")
    def test_reviews_are_not_authorship(self, pages):
        pr = {"pull_request": {"url": github.API + "/repos/a/b/pulls/1"}}
        pages.side_effect = [[pr], [dict(user={"login": who}, state=state) for who, state in
                                   [(github.USER, "COMMENTED"), (github.USER, "APPROVED"),
                                    (github.USER, "PENDING"), ("someone", "APPROVED")]]]
        self.assertEqual(github.reviews(), (1, 2))

    @patch("scripts.github.fetch")
    def test_graphql_year_boundary_and_missing_day(self, fetch):
        def response(path, body):
            self.assertEqual(path, "/graphql")
            day = body["variables"]["end"][:10]
            weeks = [{"contributionDays": [{"date": day, "contributionCount": 1}]}]
            return {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": weeks}}}}}
        fetch.side_effect = response
        days = github.calendar(date(2025, 12, 31), date(2026, 1, 1))
        self.assertEqual(update.streaks(days), (2, 2))
        with self.assertRaises(KeyError):
            github.calendar(date(2026, 1, 1), date(2026, 1, 2))

    @patch("scripts.github.time.sleep")
    @patch("scripts.github.urlopen")
    def test_rate_limit_is_bounded(self, request, sleep):
        request.side_effect = HTTPError("url", 429, "slow down", {"Retry-After": "7"}, None)
        with self.assertRaises(RuntimeError):
            github.fetch("/test")
        self.assertEqual(request.call_count, 4)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [7, 7, 7])

    @patch("scripts.github.count", return_value=0)
    @patch("scripts.github.reviews", return_value=(0, 0))
    @patch("scripts.github.calendar", return_value={"2026-01-01": 1})
    @patch("scripts.github.pages")
    @patch("scripts.github.fetch")
    def test_external_ownership_and_forks(self, fetch, pages, calendar, reviews, count):
        def pr(repo, number):
            return dict(html_url=f"https://github.com/{repo}/pull/{number}",
                        state="open", pull_request={"merged_at": None})
        pages.side_effect = [
            [pr(github.USER.upper() + "/mine", 1), pr("team/project", 2), pr("team/project", 3)],
            [dict(fork=True, stargazers_count=2),
             dict(fork=False, full_name="owner/source", stargazers_count=3)]]
        fetch.side_effect = [dict(created_at="2026-01-01"),
                             dict(owner=dict(login="team", type="Organization")), {"Python": 42}]
        result = github.collect(date(2026, 1, 1))
        self.assertEqual(len(result["external"]), 2)
        self.assertEqual(result["targets"], 1)
        self.assertEqual(result["orgs"], ["team"])
        self.assertEqual(result["stars"], 5)
        self.assertEqual(result["languages"], {"Python": 42})

    def test_local_links_and_svg(self):
        root = Path(__file__).resolve().parents[1]
        text = (root / "README.md").read_text()
        linked = re.findall(r"\]\(((?:docs|assets)/[^)]+)\)", text)
        linked.extend(re.findall(r'src="(assets/[^"]+)"', text))
        for path in linked:
            self.assertTrue((root / path).is_file(), path)
        for path in (root / "assets").rglob("*.svg"):
            source = path.read_text()
            svg = ElementTree.fromstring(source)
            self.assertIsNotNone(svg.find("{http://www.w3.org/2000/svg}title"))
            self.assertNotRegex(source.lower(), r"<script|<foreignobject|\son\w+=|href=|@import|url\((?!#)")


if __name__ == "__main__":
    unittest.main()
