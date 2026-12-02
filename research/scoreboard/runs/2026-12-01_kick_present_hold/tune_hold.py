"""Tuning of the "hold" rule for kick_present (work list M13), on the OPEN tracks only (split.json).

Replays offline, from production's recorded kicks (research/scoreboard/output/MultiBandOnsetAudioAnalyzer/<id>.npz,
`kick` slot at speaker time), a rule that can be decided LIVE with the 5 s look-ahead:

    loose(u)  = a kick within 2 s before u and within 2 s after u            (production's rule)
    strict(u) = at least N kicks in (u - W, u] and at least N in (u, u + W]
    answer(s) = loose(s) and, in the loose stretch that holds s, some instant u with loose(u) and strict(u),
                u from the start of the stretch up to s + L - W (the latest instant whose strict value is
                already known at speaker instant s, with L = 5 s of look-ahead)

The stretch must be loose without a break from s to u, so for u after s only the part of the stretch already known
counts (loose(u) needs kicks up to u + 2 s <= s + L). Graded with the scoreboard's own grading against
regions.kick_present, checked truth only. Also reported: the "ideal" version that sees the whole stretch.

The check tracks are never read here.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-12-01_kick_present_hold/tune_hold.py sweep
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
sys.path.insert(0, str(HERE.parent / "2026-12-01_kick_present_strict"))
from tune_kick_present import FPS, load, present, score, stretches  # noqa: E402

L_S = 5.0


def hold(kick: np.ndarray, gap_s: float, need: int, live: bool = True, loose_gap: float = 2.0,
         lead_s: float | None = None) -> np.ndarray:
    """lead_s: how far ahead of s a strict instant may be (at most L - W live; default L - W)."""
    n = len(kick)
    loose = present(kick, loose_gap, 1)
    strict = present(kick, gap_s, need) & loose
    out = np.zeros(n, dtype=bool)
    ahead = int(round((L_S - gap_s if lead_s is None else min(lead_s, L_S - gap_s)) * FPS))
    sc = np.concatenate(([0], np.cumsum(strict)))
    for a, b in stretches(loose):
        if not live:
            if sc[b] > sc[a]:
                out[a:b] = True
            continue
        s = np.arange(a, b)
        last = np.minimum(b, s + ahead + 1)                 # strict known up to s + L - W, inside the stretch
        out[a:b] = (sc[last] - sc[a]) > 0
    return out


def sweep() -> None:
    from research.scoreboard import grade

    data = load()
    rows = []
    variants = [("production", lambda d: present(d["kick"]))]
    for w, nd in itertools.product((2.5, 3.0, 3.5, 4.0, 5.0), (2, 3, 4, 5)):
        if nd > w + 1 or nd < w - 1.5:
            continue
        variants.append((f"hold live   W {w} N {nd}", lambda d, w=w, nd=nd: hold(d["kick"], w, nd, True)))
        variants.append((f"hold ideal  W {w} N {nd}", lambda d, w=w, nd=nd: hold(d["kick"], w, nd, False)))
    for name, f in variants:
        m, on, off, per = score(data, f)
        dl = [grade.state_score(f(d), d["mask"], FPS)["edge_delay_s"] for d in data if d["graded"]]
        rows.append((m, on, off, float(np.nanmedian(dl)), name, per))
    rows.sort(key=lambda r: -r[0])
    print("score  on   off   edge | rule | track by track")
    for m, on, off, e, name, per in rows:
        print(f"{100 * m:5.1f} {100 * on:4.0f} {100 * off:4.0f} {e:+.2f} | {name:22s} | {per}")


def sweep2() -> None:
    """Around the best of `sweep`: the density (N / W), the window, and the lead time."""
    from research.scoreboard import grade

    data = load()
    rows = []
    for w, nd, lead in itertools.product((3.0, 3.5, 4.0, 4.5, 5.0), (4, 5, 6, 7), (0.0, 0.5, 1.0, 1.5, 2.0)):
        if not 1.0 <= nd / w <= 1.75 or lead > L_S - w + 1e-9:
            continue
        f = lambda d, w=w, nd=nd, lead=lead: hold(d["kick"], w, nd, True, 2.0, lead)
        m, on, off, per = score(data, f)
        dl = [grade.state_score(f(d), d["mask"], FPS)["edge_delay_s"] for d in data if d["graded"]]
        rows.append((m, on, off, float(np.nanmedian(dl)), f"W {w} N {nd} lead {lead}", per))
    rows.sort(key=lambda r: -r[0])
    print("score  on   off   edge | rule | track by track")
    for m, on, off, e, name, per in rows[:30]:
        print(f"{100 * m:5.1f} {100 * on:4.0f} {100 * off:4.0f} {e:+.2f} | {name:22s} | {per}")


if __name__ == "__main__":
    {"sweep": sweep, "sweep2": sweep2}[sys.argv[1]]()
