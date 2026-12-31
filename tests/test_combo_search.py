"""The max-combo position search counts runs instead of re-sorting the map for
every arrangement it tries. Its answer has to be the sorted one, always."""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from osu_std_renderer.ruleset import ruleset as R  # noqa: E402

K = R.JudgmentKind


class _Part:
    def __init__(self, kind, time, hit):
        self.kind, self.time, self.hit, self.margin = kind, time, hit, 0.0


class _Sim:
    def __init__(self, rng, idx, t):
        self.idx = idx
        self.kind = rng.choice(["circle"] * 6 + ["slider"] * 3 + ["spinner"])
        self.start = t
        self.end = t + rng.choice([0, 50, 400])
        self.deadline = self.start + rng.choice([80, 120, 120.0])
        self.final = rng.choice([K.HIT300] * 12 + [K.HIT100, K.HIT50, K.MISS])
        # offsets on a coarse grid make equal times, the case that needs care
        self.hit_time = (None if self.final is K.MISS and rng.random() < .5
                         else t + rng.choice([-20, 0, 0, 20, 100, 120]))
        self.quality = rng.random()
        self.parts, self.breaks = [], []
        if self.kind == "slider":
            self.parts = [_Part("head", t, self.final is not K.MISS)]
            for i in range(rng.randrange(3)):
                self.parts.append(_Part(rng.choice(["tick", "repeat"]),
                                        t + 40 * (i + 1), rng.random() > .05))
            self.parts.append(_Part("tail", self.end, rng.random() > .1))


def _longest_sorted(sims, chosen, lazer):
    """Reference: the longest run read off the fully sorted event list."""
    ev = []
    for s in sims:
        def move():
            brk = s.idx in chosen
            if brk:
                t = s.end if s.kind == "spinner" else s.deadline
            else:
                t = s.hit_time if s.hit_time is not None else s.start
            ev.append((t, brk))
        if s.kind == "slider":
            for p in s.parts:
                if p.kind == "head":
                    if lazer:
                        move()
                    elif p.hit:
                        ev.append((s.hit_time if s.hit_time is not None
                                   else p.time, False))
                    else:
                        ev.append((s.deadline, True))
                elif p.kind == "tail":
                    if p.hit:
                        ev.append((p.time, False))
                else:
                    ev.append((p.time, not p.hit))
        else:
            move()
    ev.sort(key=lambda x: x[0])
    run = best = 0
    for _t, brk in ev:
        run = 0 if brk else run + 1
        best = max(best, run)
    return best


def test_counted_runs_equal_sorted_runs():
    """Drives the real pass and checks its own peak_len on every arrangement."""
    checked = 0
    for seed in range(250):
        rng = random.Random(seed)
        lazer = bool(seed % 2)
        t, sims = 0, []
        for i in range(rng.randrange(20, 90)):
            t += rng.choice([20, 40, 100, 200])
            sims.append(_Sim(rng, i, t))

        rs = R.StdRuleset.__new__(R.StdRuleset)
        rs.lazer = lazer
        rs._build_events = lambda _s: ([], -1, [])
        rs._relabel = lambda s, k: setattr(s, "final", k)
        seen = []

        def watch(frame, event, arg):
            if event == "call" and frame.f_code.co_name == "peak_len":
                sel = set(frame.f_locals["sel"])

                def ret(_f, ev, value):
                    if ev == "return":
                        seen.append((sel, value))
                    return ret
                return ret
            return None

        target = rng.randrange(1, len(sims))
        sys.settrace(watch)
        try:
            rs._reconcile_max_combo(sims, target)
        finally:
            sys.settrace(None)
        for sel, value in seen[:60]:
            assert value == _longest_sorted(sims, sel, lazer), (seed, sel)
            checked += 1
    assert checked > 3000, checked


if __name__ == "__main__":
    test_counted_runs_equal_sorted_runs()
    print("ok")
