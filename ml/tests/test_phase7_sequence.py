"""Synthetic checks for the M4 sequence track (no real data)."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import features as F                                             # noqa: E402
import phase7_sequence as S                                      # noqa: E402
from train import folds                                          # noqa: E402

MIN = F.MIN_MS


def local_ms(day, hour, minute=0, second=0):
    """ms UTC of a local (Korean) time; day = local days since 1970-01-01."""
    return int(((day * 1440 + hour * 60 + minute) * 60 + second) * 1000 - F.KST_MS)


def history(days, rng):
    """Heart rate every 5 min, 08:00-24:00, on local days 0 .. days - 1: enough for a reference at 7 days."""
    ts = np.array([local_ms(d, 8) + i * 5 * MIN for d in range(days) for i in range(16 * 12)], dtype=np.int64)
    return ts, 60 + rng.normal(0, 4, len(ts))


def last_hour(t, hr_bins, step_bins):
    """Readings in the hour before t: 11 heart rates in each bin of hr_bins, one step record per step_bins."""
    start = t - 60 * MIN
    hr_ts = np.array([start + k * MIN + s * 1000 for k in hr_bins for s in range(5, 60, 5)], dtype=np.int64)
    st_ts = np.array([start + k * MIN + 30_000 for k in step_bins], dtype=np.int64)
    return hr_ts, 70 + (hr_ts - start) / MIN * 0.1, st_ts, np.array([float(v) for v in step_bins.values()])


def synthetic(prefixes=("D1", "D2"), people=6, rows=30, seed=3):
    """Random rows with the v2 columns the track reads, and random sequences; no real person."""
    rng = np.random.default_rng(seed)
    frames = []
    for prefix in prefixes:
        for i in range(people):
            table = pd.DataFrame(rng.normal(size=(rows, len(F.FEATURES_V2))), columns=F.FEATURES_V2)
            table.insert(0, "participant", f"{prefix}_P{i:02d}")
            table.insert(1, "t", local_ms(100, 9) + np.arange(rows) * 3 * 3600 * 1000)
            table["arousal_high"] = rng.integers(0, 2, rows)
            table.loc[rng.random(rows) < .25, "raw_hr_30"] = np.nan
            frames.append(table)
    return pd.concat(frames, ignore_index=True)


def random_sequences(n, seed=4):
    rng = np.random.default_rng(seed)
    hr_known, steps_known = rng.random((n, S.MINUTES)) < .7, rng.random((n, S.MINUTES)) < .8
    return {"hr": np.where(hr_known, rng.normal(size=(n, S.MINUTES)), np.nan),
            "steps": np.where(steps_known, rng.exponential(1, (n, S.MINUTES)), np.nan),
            "hr_known": hr_known, "steps_known": steps_known, "ref_known": hr_known.any(axis=1)}


class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(0)
        self.t = local_ms(9, 12)                                  # day 9, 12:00: 9 days of history

    def sequences(self, days, hr_bins, step_bins):
        past_ts, past_v = history(days, self.rng)
        hr_ts, hr_v, st_ts, st_v = last_hour(self.t, hr_bins, step_bins)
        hr_ts, hr_v = np.r_[past_ts[past_ts <= self.t - 60 * MIN], hr_ts], np.r_[past_v[past_ts <= self.t - 60 * MIN], hr_v]
        return S.answer_sequences([self.t], hr_ts, hr_v, st_ts, st_v), (hr_ts, hr_v, st_ts, st_v)

    def test_unknown_minutes_stay_unknown(self):
        hr_bins = [*range(0, 20), *range(40, 60)]                 # watch off in bins 20-39
        step_bins = {10: 30, 25: 12}                              # bin 25: steps without heart rate
        seq, (hr_ts, hr_v, st_ts, st_v) = self.sequences(9, hr_bins, step_bins)
        hr_known = np.zeros(60, bool)
        hr_known[hr_bins] = True
        self.assertTrue(seq["ref_known"][0])
        np.testing.assert_array_equal(seq["hr_known"][0], hr_known)
        self.assertTrue(np.all(np.isnan(seq["hr"][0, 20:40])))
        # Known minutes: the minute's mean heart rate, z-scored with the reference of z_hr_30.
        hr5_ts, hr5_v = F.resample_hr(hr_ts, hr_v)
        grid_t = F.grid_points(self.t - F.REFERENCE_DAYS * F.DAY_MS, self.t)
        grid = F.window_values(hr5_ts, hr5_v, st_ts, st_v, grid_t)["hr_30"]
        mean, sd = F.past_reference(self.t, grid_t, grid, F.local_minute(grid_t) // 1440)
        start = self.t - 60 * MIN
        for k in (0, 19, 45):
            inside = (hr_ts > start + k * MIN) & (hr_ts <= start + (k + 1) * MIN)
            self.assertAlmostEqual(seq["hr"][0, k], (hr_v[inside].mean() - mean) / sd)
        # Steps: a record -> log(1 + steps); worn without a record -> 0; neither -> unknown.
        self.assertAlmostEqual(seq["steps"][0, 10], np.log1p(30))
        self.assertAlmostEqual(seq["steps"][0, 25], np.log1p(12))
        self.assertEqual(seq["steps"][0, 5], 0.)
        steps_known = hr_known.copy()
        steps_known[25] = True
        np.testing.assert_array_equal(seq["steps_known"][0], steps_known)
        self.assertTrue(np.all(np.isnan(seq["steps"][0, ~steps_known])))
        # Model inputs keep the masks; the MLP's unknown heart rate is 0, its unknown steps stay NaN.
        x = S.mlp_inputs(seq, np.zeros((1, 3)))
        np.testing.assert_array_equal(x[0, 20:40], 0.)
        np.testing.assert_array_equal(x[0, 120:180], hr_known)
        self.assertTrue(np.all(np.isnan(x[0, 60:120][~steps_known])))

    def test_no_reference_means_whole_hr_channel_unknown(self):
        seq, _ = self.sequences(3, range(60), {})                 # 3 days of history < 7
        self.assertFalse(seq["ref_known"][0])
        self.assertFalse(seq["hr_known"].any())
        self.assertTrue(np.all(np.isnan(seq["hr"])))
        np.testing.assert_array_equal(seq["steps"][0], 0.)        # worn, no step: 0 steps, known
        self.assertTrue(seq["steps_known"].all())

    def test_window_statistics_on_a_known_series(self):
        values = np.tile(2 + .5 * np.arange(60.), (3, 1))
        known = np.ones((3, 60), bool)
        known[0, [2, 3, 11]] = False                              # holes: the line stays a line
        known[1] = False                                          # nothing known
        known[2] = False
        known[2, 7] = True                                        # a single known minute
        mean, slope, sd, coverage = S.window_stats(values, known, 0, 15)
        kept = values[0, :15][known[0, :15]]
        self.assertAlmostEqual(slope[0], .5)
        self.assertAlmostEqual(mean[0], kept.mean())
        self.assertAlmostEqual(sd[0], kept.std())
        self.assertAlmostEqual(coverage[0], 12 / 15)
        self.assertTrue(np.isnan(mean[1]) and np.isnan(slope[1]) and np.isnan(sd[1]) and coverage[1] == 0)
        self.assertEqual(mean[2], values[2, 7])
        self.assertTrue(np.isnan(slope[2]) and np.isnan(sd[2]))
        # Windows: 5, 15, 30 min, stride 5, the last of each length ending at t.
        windows = S.windows()
        self.assertEqual([sum(e - s == w for s, e in windows) for w in S.WINDOWS], [12, 10, 7])
        self.assertTrue(all(e % S.STRIDE == 0 and e <= 60 and s >= 0 for s, e in windows))
        self.assertIn((55, 60), windows)
        self.assertIn((30, 60), windows)
        # Filter inputs: an unknown heart-rate mean is the usual level 0; the coverage says it is unknown.
        seq = {"hr": values, "hr_known": known, "steps": values, "steps_known": known}
        x = S.filter_inputs(seq, np.zeros((3, 3)))
        self.assertEqual(x.shape, (3, len(windows) * 8 + 3))
        self.assertEqual(x[1, 0], 0.)                             # hr mean of the first window, row 1
        self.assertEqual(x[1, 3], 0.)                             # its coverage
        self.assertTrue(np.isnan(x[1, 4]))                        # steps mean: imputed later


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.table = synthetic(people=7)
        self.seq = random_sequences(len(self.table))
        self.time = self.table[list(S.TIME)].to_numpy(dtype=float)

    def test_nested_selection_never_mixes_participants(self):
        x = S.filter_inputs(self.seq, self.time)
        outer_train, outer_test = folds(self.table.participant)[0]
        calls, original = [], S.app_logits

        def spy(kind, config, table, x_, train_rows, test_rows):
            calls.append((config["C"], np.asarray(train_rows), np.asarray(test_rows)))
            return original(kind, config, table, x_, train_rows, test_rows)

        with patch.object(S, "app_logits", spy):
            config, scores = S.select("filters", self.table, x, outer_train, n_jobs=1)
        self.assertIn(config, S.KINDS["filters"]["configs"])
        self.assertEqual(len(calls), len(S.CS) * 5)
        people = self.table.participant.to_numpy()
        outside = set(people[outer_test])
        for c in S.CS:
            tested = []
            for _, train_rows, test_rows in (call for call in calls if call[0] == c):
                self.assertFalse(set(people[train_rows]) & set(people[test_rows]))
                self.assertFalse((set(people[train_rows]) | set(people[test_rows])) & outside)
                tested.append(test_rows)
            tested = np.concatenate(tested)
            self.assertEqual(sorted(tested), sorted(outer_train))   # each training row tested once
        self.assertEqual(len(scores), len(S.CS))

    def test_app_rule_keeps_time_only_without_recent_heart_rate(self):
        x = S.mlp_inputs(self.seq, self.time)
        train, test = folds(self.table.participant)[0]
        with self.assertRaises(ValueError):
            S.app_logits("filters", {"C": 1.}, self.table, x, train, np.r_[test, train[:1]])
        with patch.object(S, "MAX_ITER", 5):
            z, _ = S.app_logits("mlp", S.KINDS["mlp"]["configs"][0], self.table, x, train, test)
        fallback = self.table.raw_hr_30.iloc[test].isna().to_numpy()
        time_only = S.logits(S.fit(self.table.iloc[train], S.TIME, "arousal"), self.table.iloc[test], S.TIME)
        np.testing.assert_allclose(z[fallback], time_only[fallback])
        self.assertTrue(np.all(np.isfinite(z)))


class ConfirmD3Tests(unittest.TestCase):
    def test_confirm_d3_fits_without_d3(self):
        tables = {wave: synthetic((wave,), people=6 if wave != "D3" else 4, seed=i)
                  for i, wave in enumerate(("D1", "D2", "D3"))}
        fitted, applied = [], []
        fit, app_logits = S.fit, S.app_logits

        def fake_waves(folder=None, waves=("D1", "D2")):
            return pd.concat([tables[w] for w in waves], ignore_index=True)

        def fake_sequences(wave, table, **_):
            return random_sequences(len(table), seed=len(table))

        def spy_fit(table, columns, target):
            fitted.append(set(table.participant))
            return fit(table, columns, target)

        def spy_app(kind, config, table, x, train_rows, test_rows):
            applied.append((set(table.participant.iloc[train_rows]), set(table.participant.iloc[test_rows])))
            return app_logits(kind, config, table, x, train_rows, test_rows)

        with patch.object(S, "load_waves", fake_waves), patch.object(S, "load_sequences", fake_sequences), \
                patch.object(S, "fit", spy_fit), patch.object(S, "app_logits", spy_app), \
                patch.object(S, "write_proof", lambda path, compute: compute()):
            result = S.confirm_d3("filters", out=Path("unused.json"), n_jobs=1)
        d3 = set(tables["D3"].participant)
        self.assertTrue(fitted and applied)
        self.assertTrue(all(not (people & d3) for people in fitted))
        self.assertTrue(all(not (train & d3) for train, _ in applied))
        self.assertEqual(applied[-1][1], d3)                       # only the final scoring touches D-3
        self.assertTrue(all(not (test & d3) for _, test in applied[:-1]))
        self.assertEqual(result["d3"]["rows"], len(tables["D3"]))
        self.assertIn(result["chosen"], [S.label(c) for c in S.KINDS["filters"]["configs"]])


if __name__ == "__main__":
    unittest.main()
