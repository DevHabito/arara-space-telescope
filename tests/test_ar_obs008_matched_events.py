import unittest

from scripts.ar_obs008_matched_events import matched_fraction, summarize


class MatchedEventsTests(unittest.TestCase):
    def test_aperture_matches_but_images_differ(self):
        results = summarize()
        self.assertEqual(len(results), 3)
        for name, pair in results.items():
            with self.subTest(name=name):
                self.assertLess(pair["aperture_flux_mismatch"], 1e-9)
                self.assertGreater(pair["rms_pixel_difference"], 0.0)
                self.assertAlmostEqual(pair["left_depth_fraction"], 0.005)

    def test_telemetry_does_not_separate_local_gain_pair(self):
        pair = summarize()["transit_vs_gain"]
        self.assertEqual(pair["left_pointing_explained_loss"], 0.0)
        self.assertEqual(pair["right_pointing_explained_loss"], 0.0)

    def test_matching_rejects_infeasible_loss(self):
        with self.assertRaises(ValueError):
            matched_fraction(2, 1)
