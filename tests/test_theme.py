# -*- coding: utf-8 -*-
"""水墨主题 tokens 与布局约束自测。"""

import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui import theme

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
COLOR_NAMES = ("PAPER", "CARD", "WASH", "FIELD", "INK", "INK_MID", "INK_LT",
               "GRN", "GRN_D", "GRN_LT", "ERR", "ON_ACC", "BAMBOO")


class TestTokens(unittest.TestCase):
    def test_color_tokens_are_hex(self):
        for name in COLOR_NAMES:
            self.assertRegex(getattr(theme, name), HEX_RE, name)

    def test_palette_is_black_white_green(self):
        # 强调色系必须是绿（g 分量最大），墨系近中性，纸系暖白
        g = theme.GRN
        self.assertGreater(int(g[3:5], 16), int(g[1:3], 16))
        self.assertGreater(int(g[3:5], 16), int(g[5:7], 16))

    def test_spacing_scale(self):
        sp = theme.SPACING
        self.assertTrue(all(s % 4 == 0 for s in sp))
        self.assertTrue(all(a < b for a, b in zip(sp, sp[1:])))

    def test_window_size(self):
        self.assertEqual((theme.WIN_W, theme.WIN_H), (1250, 760))

    def test_font_candidates(self):
        self.assertIn("Microsoft YaHei", theme.FONT_CANDIDATES)
        self.assertTrue(any("Kai" in f or "楷" in f for f in theme.FONT_CANDIDATES))


class TestLayout(unittest.TestCase):
    def test_boxes_inside_window(self):
        for key, box in theme.LAYOUT.items():
            if len(box) != 4:
                continue
            x, y, w, h = box
            self.assertGreaterEqual(x, 0, key)
            self.assertGreaterEqual(y, 0, key)
            self.assertGreater(w, 0, key)
            self.assertGreater(h, 0, key)
            self.assertLessEqual(x + w, theme.WIN_W, key)
            self.assertLessEqual(y + h, theme.WIN_H, key)

    def test_left_column_no_overlap(self):
        keys = ["entry", "combo_from", "btn_load", "btn_step", "scale", "log"]
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                a = theme.LAYOUT[keys[i]]
                b = theme.LAYOUT[keys[j]]
                overlap = not (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0]
                               or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])
                self.assertFalse(overlap, "{} 与 {} 重叠".format(keys[i], keys[j]))

    def test_assets_exist_all_tiers(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(theme.__file__)))
        for s in theme.ASSET_SCALES:
            for rel in theme.asset_pair(s):
                p = os.path.join(root, rel.replace("/", os.sep))
                self.assertTrue(os.path.exists(p), rel)

    def test_snap_scale(self):
        self.assertEqual(theme.snap_scale(1.0), 1.0)
        self.assertEqual(theme.snap_scale(1.5), 1.5)
        self.assertEqual(theme.snap_scale(1.4), 1.5)
        self.assertEqual(theme.snap_scale(1.31), 1.25)
        self.assertEqual(theme.snap_scale(1.9), 2.0)
        self.assertEqual(theme.snap_scale(3.0), 2.0)      # 超上限吸附到最大档


if __name__ == "__main__":
    unittest.main(verbosity=2)
