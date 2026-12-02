"""Tuning of the kick_present rule, on the OPEN tracks only (split.json).

kick_present is a function of the kick times alone (production: a kick within 2 s before AND within 2 s after the
instant). The production recording (research/scoreboard/output/MultiBandOnsetAudioAnalyzer/<id>.npz) holds the
`kick` slot at speaker time, one value per tick (60 a second): the strength of each kick found, 0 elsewhere.
So every rule below is replayed offline from those kicks and graded against regions.kick_present with the
scoreboard's own grading (grade.state_score, checked truth only, as scoreboard.py does).

The check tracks are never read here.

Run from the repository root:
    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-12-01_kick_present_strict/tune_kick_present.py look
    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-12-01_kick_present_strict/tune_kick_present.py sweep
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
REC = REPO / "research" / "scoreboard" / "output" / "MultiBandOnsetAudioAnalyzer"
TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
OPEN = [t for t in TRACKS["tracks"] if t["id"] in SPLIT["open"]]
FPS = 60.0


def load() -> list:
    from research.scoreboard import grade
    from research.scoreboard.scoreboard import _span_grade

    data = []
    for t in OPEN:
        truth = json.loads((REPO / "research" / "truth" / "tracks" / f"{t['id']}.json").read_text(encoding="utf-8"))
        with np.load(REC / f"{t['id']}.npz", allow_pickle=True) as z:
            kick = np.nan_to_num(z["kick"].astype(float))
            prod = np.nan_to_num(z["kick_present"].astype(float)) > 0
        n = len(kick)
        regions = [r for r in truth["regions"].get("kick_present", []) if r.get("level") != "W"]
        mask = grade.regions_to_mask([(r["start"], r["end"]) for r in regions], n, FPS)
        truth_kicks = np.array([k[0] for k in truth["drums"]["pieces"]["kick"]], dtype=float)
        data.append({"id": t["id"], "name": t["file"][:24], "kick": kick, "prod": prod, "mask": mask,
                     "graded": bool(_span_grade(regions, "kick_present")), "truth_kicks": truth_kicks})
    return data


def present(kick: np.ndarray, gap_s: float = 2.0, need: int = 1, min_strength: float = 0.0,
            span_s: float = 0.0, hold_s: float = 0.0) -> np.ndarray:
    """kick_present per tick, from the kick strengths per tick.

    A kick counts when its strength is at least min_strength. The instant is "on" when there are at least `need`
    counted kicks in the gap_s before it (the instant included) and `need` in the gap_s after it.
    span_s > 0: also the run of kicks around it must be long, see below (not used when 0).
    """
    n = len(kick)
    at = np.flatnonzero(kick >= max(min_strength, 1e-9))
    if len(at) == 0:
        return np.zeros(n, dtype=bool)
    idx = np.arange(n)
    g = int(round(gap_s * FPS))
    cnt = np.concatenate(([0], np.cumsum(np.isin(idx, at))))          # cnt[i] = kicks in ticks [0, i)
    before = cnt[idx + 1] - cnt[np.maximum(0, idx - g)]               # kicks in (i - g, i]
    after = cnt[np.minimum(n, idx + 1 + g)] - cnt[idx + 1]            # kicks in (i, i + g]
    on = (before >= need) & (after >= need)
    if hold_s > 0:                                                    # fill holes shorter than hold_s
        h = int(round(hold_s * FPS))
        edges = np.flatnonzero(np.diff(on.astype(np.int8)))
        k = 0
        while k + 1 < len(edges):
            a, b = edges[k], edges[k + 1]
            if not on[a + 1] and b - a <= h:
                on[a + 1:b + 1] = True
            k += 1
    return on


def score(data: list, est_of) -> tuple:
    from research.scoreboard import grade

    scores, per, on_s, off_s = [], [], [], []
    for d in data:
        if not d["graded"]:
            continue
        res = grade.state_score(est_of(d), d["mask"], FPS)
        scores.append(res["balanced"])
        on_s.append(res["when_on"])
        off_s.append(res["when_off"])
        per.append(f"{d['id']}:{100 * res['balanced']:.0f}")
    return float(np.mean(scores)), float(np.mean(on_s)), float(np.mean(off_s)), " ".join(per)


def stretches(b: np.ndarray) -> list:
    e = np.flatnonzero(np.diff(np.concatenate(([0], b.astype(np.int8), [0]))))
    return list(zip(e[::2], e[1::2]))


def look() -> None:
    data = load()
    m, on, off, per = score(data, lambda d: d["prod"])
    print(f"production as recorded: {100 * m:.1f} (on {100 * on:.0f}%, off {100 * off:.0f}%)  {per}")
    m, on, off, per = score(data, lambda d: present(d["kick"]))
    print(f"production replayed:    {100 * m:.1f} (on {100 * on:.0f}%, off {100 * off:.0f}%)  {per}")
    for d in data:
        if not d["graded"]:
            continue
        wrong = d["prod"] & ~d["mask"]
        print(f"\n[{d['id']}] {d['name']}  graded; truth off {np.mean(~d['mask']) * 100:.0f}% of the song,"
              f" wrongly on {wrong.sum() / FPS:.1f} s")
        for a, b in stretches(~d["mask"]):
            if b - a < 30:
                continue
            seg = slice(a, b)
            k = d["kick"][seg]
            ks = k[k > 0]
            tk = d["truth_kicks"]
            ntk = int(np.sum((tk >= a / FPS) & (tk < b / FPS)))
            print(f"   truth off {a / FPS:6.1f}-{b / FPS:6.1f} s: on {np.mean(d['prod'][seg]) * 100:3.0f}%  "
                  f"our kicks {len(ks):3d} ({len(ks) / ((b - a) / FPS):.1f}/s, median strength "
                  f"{np.median(ks) if len(ks) else 0:.2f})  truth kicks {ntk}")
        ins = d["kick"][d["mask"]]
        ks = ins[ins > 0]
        print(f"   inside truth on: our kicks {len(ks) / max(1e-9, d['mask'].sum() / FPS):.1f}/s, median strength"
              f" {np.median(ks) if len(ks) else 0:.2f}")


def sweep() -> None:
    data = load()
    rows = []
    for gap_s, need, ms, hold in itertools.product((1.0, 1.5, 2.0, 2.5, 3.0), (1, 2, 3, 4),
                                                   (0.0, 0.6, 0.7, 0.8), (0.0, 1.0)):
        m, on, off, per = score(data, lambda d: present(d["kick"], gap_s, need, ms, 0.0, hold))
        rows.append((m, on, off, gap_s, need, ms, hold, per))
    rows.sort(key=lambda r: -r[0])
    print("score  on   off | gap_s need min_strength hold_s | track by track")
    for m, on, off, gap_s, need, ms, hold, per in rows[:40]:
        print(f"{100 * m:5.1f} {100 * on:4.0f} {100 * off:4.0f} | {gap_s:4.1f} {need:3d} {ms:5.2f} {hold:4.1f} | {per}")
    base = [r for r in rows if r[3] == 2.0 and r[4] == 1 and r[5] == 0.0 and r[6] == 0.0][0]
    print(f"\nproduction rule: {100 * base[0]:.1f} {base[7]}")


def regular(kick: np.ndarray, gap_s: float, need: int, tol: float) -> np.ndarray:
    """Variant: as present(), and the kicks around the instant are evenly spaced: the median gap between the
    kicks of the window (gap_s each side) times the number of gaps is close to their total span, and no gap
    in the window is longer than (1 + tol) times the median gap times 2 (a missed kick is forgiven once)."""
    on = present(kick, gap_s, need)
    at = np.flatnonzero(kick > 0)
    g = int(round(gap_s * FPS))
    out = on.copy()
    for i in np.flatnonzero(on):
        lo, hi = np.searchsorted(at, i - g + 1), np.searchsorted(at, i + g + 1)
        k = at[lo:hi]
        d = np.diff(k)
        if len(d) < 2:
            out[i] = False
            continue
        med = np.median(d)
        out[i] = bool(np.mean(np.abs(d - med) <= tol * med) >= 0.5)
    return out


def sweep2() -> None:
    data = load()
    rows = []
    for gap_s, need in itertools.product((2.5, 3.0, 3.5, 4.0, 5.0), (2, 3, 4, 5, 6)):
        m, on, off, per = score(data, lambda d: present(d["kick"], gap_s, need))
        rows.append((m, on, off, f"count each side   gap {gap_s} need {need}", per))
    for gap_s, need, tol in itertools.product((2.0, 3.0), (2, 3), (0.1, 0.2)):
        m, on, off, per = score(data, lambda d: regular(d["kick"], gap_s, need, tol))
        rows.append((m, on, off, f"regular spacing   gap {gap_s} need {need} tol {tol}", per))
    rows.sort(key=lambda r: -r[0])
    print("score  on   off | rule | track by track")
    for m, on, off, name, per in rows:
        print(f"{100 * m:5.1f} {100 * on:4.0f} {100 * off:4.0f} | {name:40s} | {per}")


def dense_near(kick: np.ndarray, gap_s: float, half_s: float, need: int, reach_s: float) -> np.ndarray:
    """Variant: production's rule (a kick within gap_s before and after), kept only near a dense run of kicks.

    An instant is "dense" when the window of half_s before to half_s after it holds at least `need` kicks.
    The answer is on when production's rule is on AND a dense instant lies within reach_s of it, either side.
    """
    n = len(kick)
    is_k = (kick > 0).astype(np.int64)
    cnt = np.concatenate(([0], np.cumsum(is_k)))
    idx = np.arange(n)
    h = int(round(half_s * FPS))
    dense = (cnt[np.minimum(n, idx + h + 1)] - cnt[np.maximum(0, idx - h)]) >= need
    r = int(round(reach_s * FPS))
    dc = np.concatenate(([0], np.cumsum(dense)))
    near = (dc[np.minimum(n, idx + r + 1)] - dc[np.maximum(0, idx - r)]) > 0
    return present(kick, gap_s, 1) & near


def sweep3() -> None:
    from research.scoreboard import grade

    data = load()
    rows = []
    for half_s, rate, reach_s in itertools.product((1.5, 2.0, 2.5, 3.0, 4.0), (0.8, 1.0, 1.2), (0.0, 1.0, 2.0, 3.0)):
        need = int(round(rate * 2 * half_s))
        f = lambda d: dense_near(d["kick"], 2.0, half_s, need, reach_s)
        m, on, off, per = score(data, f)
        dl = [grade.state_score(f(d), d["mask"], FPS)["edge_delay_s"] for d in data if d["graded"]]
        rows.append((m, on, off, f"window +-{half_s} s, {need} kicks, reach {reach_s} s", float(np.nanmedian(dl)), per))
    rows.sort(key=lambda r: -r[0])
    print("score  on   off  edge | rule | track by track")
    for m, on, off, name, e, per in rows[:30]:
        print(f"{100 * m:5.1f} {100 * on:4.0f} {100 * off:4.0f} {e:+.2f} | {name:36s} | {per}")


def hysteresis(kick: np.ndarray, gap_s: float, need: int) -> np.ndarray:
    """Explored AFTER the check (for the next run, not graded in this one): every stretch where production's
    rule is on is kept whole if the strict rule (need kicks in gap_s on each side) is on somewhere inside it."""
    loose = present(kick, 2.0, 1)
    strict = present(kick, gap_s, need)
    out = np.zeros_like(loose)
    for a, b in stretches(loose):
        if strict[a:b].any():
            out[a:b] = True
    return out


def after_check() -> None:
    from research.scoreboard import grade

    data = load()
    for label, f in (("production", lambda d: present(d["kick"])),
                     ("3 in 3 s (graded)", lambda d: present(d["kick"], 3.0, 3)),
                     ("hysteresis 3 in 3 s", lambda d: hysteresis(d["kick"], 3.0, 3)),
                     ("hysteresis 4 in 4 s", lambda d: hysteresis(d["kick"], 4.0, 4)),
                     ("hysteresis 5 in 5 s", lambda d: hysteresis(d["kick"], 5.0, 5))):
        m, on, off, per = score(data, f)
        dl = [grade.state_score(f(d), d["mask"], FPS)["edge_delay_s"] for d in data if d["graded"]]
        print(f"{label:22s} {100 * m:5.1f}  on {100 * on:3.0f}%  off {100 * off:3.0f}%  edge {np.nanmedian(dl):+.2f} s | {per}")


def edges() -> None:
    """Edge delays and false share on the rule chosen, against production."""
    from research.scoreboard import grade

    data = load()
    for label, f in (("production", lambda d: present(d["kick"])), ("3 in 3 s", lambda d: present(d["kick"], 3.0, 3))):
        dl = []
        for d in data:
            if d["graded"]:
                r = grade.state_score(f(d), d["mask"], FPS)
                dl.append(r["edge_delay_s"])
        print(label, "median edge delay per track:", " ".join(f"{x:+.2f}" for x in dl))


if __name__ == "__main__":
    {"look": look, "sweep": sweep, "sweep2": sweep2, "sweep3": sweep3, "edges": edges, "after_check": after_check}[sys.argv[1]]()
