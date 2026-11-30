"""Synthetic checks for E3 (no MuSe row, no Apple model)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import phase7_embed as E


class EmbedTests(unittest.TestCase):
    def test_text_uses_the_most_frequent_genre_of_the_artist(self):
        reference = pd.DataFrame({
            "match_key": ["a\tband", "b\tband", "c\tband", "d\tsolo", "e\tsolo", "f\tnone"],
            "genre": ["rock", "pop", "rock", "jazz", "blues", ""]})
        genres = E.artist_genres(reference)
        self.assertEqual(genres, {"band": "rock", "solo": "blues"})          # tie: alphabetical
        self.assertEqual(E.song_text("Song\nOne ", "Band", genres.get("band")), "Song One — Band — rock")
        self.assertEqual(E.song_text("Song", "Nobody", genres.get("nobody")), "Song — Nobody")

    def test_neighbours_are_cosine_and_sorted(self):
        reference = np.array([[1, 0], [0, 1], [1, 1], [-1, 0]], float)
        index, similarity = E.neighbours(np.array([[2, 0.1]]), reference, kmax=3)
        self.assertEqual(index[0].tolist(), [0, 2, 1])
        self.assertTrue(np.all(np.diff(similarity[0]) <= 0))

    def test_prediction_is_weighted_by_positive_similarity(self):
        index = np.array([[0, 1, 2], [0, 1, 2]])
        similarity = np.array([[0.9, 0.3, -0.5], [-0.1, -0.2, -0.3]])
        values = np.array([1.0, 0.0, 0.5])
        prediction = E.knn_predict(index, similarity, values, 3)
        self.assertAlmostEqual(prediction[0], 0.9 / 1.2)                    # the negative one weighs 0
        self.assertAlmostEqual(prediction[1], 0.5)                          # all weights 0: plain mean
        self.assertAlmostEqual(E.knn_predict(index, similarity, values, 1)[0], 1.0)

    def test_k_is_chosen_per_dimension_with_the_smaller_on_ties(self):
        rng = np.random.default_rng(0)
        reference = pd.DataFrame({"energy": rng.random(60), "positivity": rng.random(60)})
        dev = pd.DataFrame({"energy": rng.random(8), "positivity": rng.random(8)})
        index = np.tile(np.arange(60), (8, 1))
        similarity = np.ones((8, 60))
        chosen = E.choose_k(index, similarity, reference, dev)
        # Every dev song gets the same prediction for each k: Spearman is NaN or equal, smaller k wins.
        self.assertEqual(set(chosen), {"energy", "positivity"})
        self.assertTrue(all(c["k"] in E.KS for c in chosen.values()))

    def test_the_three_variants_use_the_same_songs_and_the_fallbacks(self):
        test = pd.DataFrame({"energy": [.1, .5, .9, .3], "positivity": [.2, .4, .6, .8]})
        llm = pd.DataFrame({"energy": [.2, .4, np.nan, .3], "positivity": [.1, .5, np.nan, .7]})
        knn = pd.DataFrame({"energy": [.1, .6, .8, .2], "positivity": [.3, .3, .5, .9]})
        result = E.evaluate(test, llm, knn, np.array([True, True, False, False]))
        self.assertEqual({v["n"] for v in result["main"]["energy"].values()}, {3})
        self.assertEqual({v["n"] for v in result["all_songs"]["energy"].values()}, {4})
        # No LLM pair: the LLM counts as 0.5 and the mean as the kNN alone.
        self.assertAlmostEqual(result["all_songs"]["energy"]["llm"]["mae"], np.mean([.1, .1, .4, 0]))
        self.assertAlmostEqual(result["all_songs"]["energy"]["blend"]["mae"], np.mean([.05, .0, .1, .05]))
        self.assertEqual(result["artist_in_reference"]["energy"]["knn"]["n"], 2)

    def test_app_vectors_are_unit_float16_rows(self):
        rows = E.unit_f16(np.array([[3., 4.], [0., 0.]], dtype=np.float32))
        self.assertEqual(rows.dtype, np.dtype("<f2"))
        np.testing.assert_allclose(rows.astype(float), [[.6, .8], [0., 0.]], atol=1e-3)

    def test_decision_rule(self):
        def main(llm, knn, blend):
            return {d: {"llm": {"spearman": llm[i]}, "knn": {"spearman": knn[i]}, "blend": {"spearman": blend[i]}}
                    for i, d in enumerate(E.DIMENSIONS)}
        self.assertTrue(E.decide(main((.26, .32), (.32, .31), (.20, .20)))["adopted"])
        self.assertEqual(E.decide(main((.26, .32), (.32, .31), (.20, .20)))["candidate"], "knn")
        self.assertFalse(E.decide(main((.26, .32), (.32, .29), (.20, .20)))["adopted"])   # loses .03
        self.assertFalse(E.decide(main((.26, .32), (.30, .35), (.20, .20)))["adopted"])   # +.04, +.03
        decision = E.decide(main((.26, .32), (.20, .20), (.27, .38)))
        self.assertEqual((decision["candidate"], decision["adopted"], decision["origin_if_adopted"]), ("blend", True, "blend"))


if __name__ == "__main__":
    unittest.main()
