"""Pilot figures (TODO 7.21, 7.1) drawn from the synthetic export ml/fixtures/pilot_export_example.json,
into a temporary folder (docs/figures/ is left alone)."""

import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_figures as mf                                        # noqa: E402
import pilot_analysis as P                                       # noqa: E402
import pilot_figures as F                                        # noqa: E402

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "pilot_export_example.json"
NAMES = ("pilot-week", "pilot-m1", "pilot-strategies", "pilot-watch")


class PilotFiguresTest(unittest.TestCase):
    def setUp(self):
        self.result = P.summary(P.load(FIXTURE))
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        patcher = patch.object(mf, "OUT", Path(self.folder.name))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_every_figure_is_written_as_pdf_and_svg(self):
        with patch("builtins.print"):
            for figure in (F.week, F.m1, F.strategies, F.watch):
                figure(self.result)
        for name in NAMES:
            for suffix in (".pdf", ".svg"):
                self.assertTrue((Path(self.folder.name) / f"{name}{suffix}").exists(), name + suffix)

    def test_figures_plot_the_analysis_values(self):
        with patch("builtins.print"):
            week = F.week(self.result)
            m1 = F.m1(self.result)
            strategies = F.strategies(self.result)
            watch = F.watch(self.result)
        self.assertAlmostEqual(week["Songs skipped (< 30 s)"], 5 / 14)
        self.assertAlmostEqual(week["Songs skipped (< 30 s), sensitivity"], self.result["sensitivity"]["skip_rate"])
        # Days 1-3 have a single labelled answer: no AUROC, nothing drawn, no error.
        common, personal = m1["Days 1–3"]
        self.assertTrue(math.isnan(common) and math.isnan(personal))
        self.assertEqual(m1["Whole week"], (self.result["checkins"]["auroc"][-1]["common"],
                                            self.result["checkins"]["auroc"][-1]["personal"]))
        self.assertEqual(strategies, {"s1": 0.5})
        self.assertAlmostEqual(watch["Hours with a heart rate"], 60 / 92)

    def test_svg_carries_no_date(self):
        with patch("builtins.print"):
            F.m1(self.result)
        text = (Path(self.folder.name) / "pilot-m1.svg").read_text(encoding="utf-8")
        self.assertNotIn("<dc:date>", text)
        self.assertNotIn("2026", text)


if __name__ == "__main__":
    unittest.main()
