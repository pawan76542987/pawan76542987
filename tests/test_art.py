import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from scripts.art import render


class ChartTests(unittest.TestCase):
    def test_safe_and_stable(self):
        days = {"2026-01-03": 3, "2026-01-04": 4}
        languages = {"C&<": 2, "Python": 2}
        charts = render(days, languages, 1, 3)
        self.assertEqual(charts, render(dict(days, **{"2026-01-05": 0}),
                                        dict(reversed(list(languages.items()))), 1, 3))
        self.assertIn("Current 1 day. Longest 3 days.", charts["streak.svg"])
        self.assertIn("7 contributions", charts["activity.svg"])
        self.assertIn("Peak  4", charts["activity.svg"])
        self.assertIn("C&amp;&lt; 50.0%", charts["languages.svg"])
        header = Path(__file__).resolve().parents[1] / "assets/header.svg"
        for source in [header.read_text(), *charts.values()]:
            root = ET.fromstring(source)
            self.assertEqual(root.attrib["role"], "img")
            for element in root.iter():
                self.assertNotIn(element.tag.split("}")[-1], {"script", "foreignObject", "image"})
                for attr in element.attrib:
                    self.assertFalse(attr.startswith("on") or attr.endswith("href"))

    def test_no_activity_and_small_shares(self):
        charts = render({"2026-01-01": 0}, {}, 0, 0)
        self.assertIn("No language data", charts["languages.svg"])
        self.assertNotIn("@keyframes", charts["snake.svg"])
        chart = render({"2026-01-01": 1}, dict(A=99999, B=1, C=1, D=1, E=1, F=1), 1, 1)
        self.assertIn("Remaining languages &lt;0.1%", chart["languages.svg"])
