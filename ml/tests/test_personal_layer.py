"""Synthetic golden checks for the energy-only shadow personal layer."""
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import personal_layer as P  # noqa: E402


class PersonalLayerTests(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).resolve().parents[1] / "fixtures" / "personal_layer_cases.json"
        self.fixture = json.loads(fixture.read_text())
        self.cases = self.fixture["cases"]

    def test_header_gives_the_parameters_used(self):
        self.assertEqual((self.fixture["window_days"], self.fixture["decay_days"], self.fixture["prior_std"],
                          self.fixture["pleasantness_prior_std"], self.fixture["stress_prior_std"],
                          self.fixture["minimum_past_responses"], self.fixture["newton_steps"]),
                         (P.WINDOW.days, P.DECAY_DAYS, P.ENERGY_PRIOR_STD, P.PLEASANTNESS_PRIOR_STD,
                          P.STRESS_PRIOR_STD, P.MIN_LABEL_RESPONSES, P.NEWTON_STEPS))
        import phase7_stress as S
        self.assertEqual(P.STRESS_PRIOR_STD, S.TAU_S)        # the value the simulation adopted

    @staticmethod
    def date(value):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    def observation(self, item):
        return P.Observation(self.date(item["answered_at"]), item["energy"], item["z_energy"],
                             item["label"], item["usable"])

    def test_golden_offsets_and_probabilities(self):
        for case in (c for c in self.cases if "observations" in c):
            offset, probability, count = P.estimate(self.date(case["now"]), case["z_energy"],
                                                     [self.observation(x) for x in case["observations"]],
                                                     case.get("prior_std", P.ENERGY_PRIOR_STD))
            self.assertAlmostEqual(offset, case["offset"], places=12, msg=case["name"])
            self.assertAlmostEqual(probability, case["probability"], places=12, msg=case["name"])
            self.assertEqual(count, case["usable_labelled_count"], case["name"])
            variance = P.posterior_variance(self.date(case["now"]), offset,
                                            [self.observation(x) for x in case["observations"]],
                                            case.get("prior_std", P.ENERGY_PRIOR_STD))
            self.assertAlmostEqual(variance, case["variance"], places=12, msg=case["name"])
            self.assertAlmostEqual(P.confidence(probability, variance), case["confidence"], places=12)

    def test_confidence_is_the_simulation_rule(self):
        # TODO 7.7: the same |p~ - 1/2| as ml/phase7_calibration.py.
        import phase7_calibration as C
        for p, v in ((0.7, 0.0), (0.7, 1.2), (0.2, 4.0), (1.0, 0.5), (0.5, 2.0)):
            self.assertAlmostEqual(P.confidence(p, v), float(C.confidence(p, v)), places=12)
        self.assertAlmostEqual(P.confidence(0.7, 0.0), 0.2)

    def test_past_label_fixture(self):
        for case in (c for c in self.cases if "prior_responses" in c):
            label = P.past_label(self.date(case["now"]), case["energy"],
                                 [self.observation(x) for x in case["prior_responses"]])
            self.assertEqual(label, case["label"], case["name"])

    def test_window_boundary_cases(self):
        cases = {case["name"]: case for case in self.cases}
        self.assertEqual(cases["window_boundaries"]["usable_labelled_count"], 3)   # 14 days kept, `now` not
        self.assertIs(cases["past_label_window_boundaries"]["label"], True)


if __name__ == "__main__":
    unittest.main()
