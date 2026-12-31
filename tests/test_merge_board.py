"""The shared-field leaderboard: fonts ship with the engine, and the glyph cache
must not change a single pixel."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from osu_std_renderer import merge  # noqa: E402


class _Hud:
    def __init__(self, rate):
        self.rate = rate

    def score_at(self, t):
        return max(0.0, min(t, 20000.0)) * self.rate

    def acc_at(self, t):
        return 0.9 + 0.1 / (1.0 + t / 1000.0)


def _board():
    names = ["R3D", "a very long player name", "Ünï", "x"]
    return merge.MergeBoard(
        [(n, c, _Hud(30 + 7 * i), 15000.0 if i == 3 else 20000.0)
         for i, (n, c) in enumerate(zip(names, merge._colors(4)))], 1080)


def test_fonts_come_with_the_engine():
    for name in ("JetBrainsMono-400.ttf", "JetBrainsMono-600.ttf",
                 "Sora-600.ttf"):
        assert (merge._FONTS / name).is_file()


def test_cached_glyphs_draw_the_same_board():
    from PIL import ImageFont

    def plain(name, size):
        font = ImageFont.truetype(str(merge._FONTS / name), max(6, int(size)))
        font.set_variation_by_axes([int(name[:-4].rsplit("-", 1)[-1])])
        return font

    cached = _board()
    real, merge._font = merge._font, plain
    try:
        fresh = _board()
    finally:
        merge._font = real
    for t in range(0, 18000, 170):
        w1, h1, a = cached.render(float(t))
        w2, h2, b = fresh.render(float(t))
        assert (w1, h1) == (w2, h2) and np.array_equal(a, b), t


if __name__ == "__main__":
    test_fonts_come_with_the_engine()
    test_cached_glyphs_draw_the_same_board()
    print("ok")
