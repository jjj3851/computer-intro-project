# -*- coding: utf-8 -*-
"""竹影动画纯函数自测（不依赖 GUI）。"""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui.bamboo import drift_pos, gust_amp, leaf_points, leaf_sway


class TestLeafSway(unittest.TestCase):
    def test_zero_at_origin(self):
        self.assertAlmostEqual(leaf_sway(0.0, 0.0), 0.0)

    def test_bounded_by_amplitudes(self):
        limit = 0.10 * 2.0 + 1.0 * 0.45 + 1e-9
        for i in range(60):
            v = leaf_sway(i * 0.13, 1.1, gust=1.0, amp_scale=2.0)
            self.assertLessEqual(abs(v), limit)

    def test_gust_increases_amplitude(self):
        ts = [i * 0.2 for i in range(40)]
        base = max(abs(leaf_sway(t, 0.7)) for t in ts)
        gusted = max(abs(leaf_sway(t, 0.7, gust=1.0)) for t in ts)
        self.assertGreater(gusted, base)

    def test_breath_scale_increases_amplitude(self):
        ts = [i * 0.2 for i in range(40)]
        base = max(abs(leaf_sway(t, 0.3)) for t in ts)
        breathed = max(abs(leaf_sway(t, 0.3, amp_scale=2.4)) for t in ts)
        self.assertGreater(breathed, base)


class TestGustAmp(unittest.TestCase):
    def test_none_is_zero(self):
        self.assertEqual(gust_amp(100.0, None), 0.0)

    def test_peak_at_wavefront(self):
        self.assertAlmostEqual(gust_amp(500.0, 500.0), 1.0)

    def test_decays_with_distance(self):
        self.assertLess(gust_amp(500.0, 0.0), 0.01)
        self.assertLess(gust_amp(0.0, 500.0), 0.01)

    def test_symmetric(self):
        self.assertAlmostEqual(gust_amp(400.0, 500.0), gust_amp(600.0, 500.0))


class TestDriftPos(unittest.TestCase):
    def test_within_bounds(self):
        for seed in (1, 2, 3):
            for t in (0.0, 1.5, 7.3, 40.0):
                x, y, _rot = drift_pos(t, seed)
                self.assertGreaterEqual(x, -80)
                self.assertLessEqual(x, 1250 + 80)
                self.assertGreaterEqual(y, 0)
                self.assertLessEqual(y, 760)

    def test_moves_over_time(self):
        x0, _, _ = drift_pos(0.0, 42)
        x1, _, _ = drift_pos(0.5, 42)
        self.assertNotAlmostEqual(x0, x1)

    def test_deterministic(self):
        self.assertEqual(drift_pos(3.3, 7), drift_pos(3.3, 7))


class TestLeafPoints(unittest.TestCase):
    def test_eight_coordinates(self):
        pts = leaf_points(100, 100, 0.5, 30, 4)
        self.assertEqual(len(pts), 8)

    def test_starts_at_attach_point(self):
        pts = leaf_points(50, 60, 1.0, 20, 3)
        self.assertEqual((pts[0], pts[1]), (50, 60))

    def test_tip_scales_with_length(self):
        p1 = leaf_points(0, 0, 0.0, 10, 2)
        p2 = leaf_points(0, 0, 0.0, 20, 2)
        self.assertGreater(p2[4], p1[4])      # 顶点 x 随叶长增大


if __name__ == "__main__":
    unittest.main(verbosity=2)
