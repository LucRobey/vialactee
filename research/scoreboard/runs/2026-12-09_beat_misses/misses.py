"""M29, OPEN tracks only: why does production miss the truth's beats?

Inputs as in run 2026-12-09_beat_confidence (`measure.load`): production's beats after M20 (speaker time, song clock),
the truth's main beats with their grading flag, the no-beat stretches, the onset curve y of the tempo comb.

Each missed checked truth beat at time r (no beat of ours paired with it by the grader, 50 ms) gets one cause, tested in
this order, with Tt the truth's local period (half the distance between its neighbours) and d the distance to our
nearest beat:
- start      : r within 8 s of the first truth beat of the song (the analyzer is still settling);
- edge       : r within 4 s after the end of a no-beat stretch;
- misplaced  : d <= Tt / 4 (we have a beat for it, but more than 50 ms away);
- gap        : no beat of ours within 1.5 Tt (a hole in our beats);
- slow grid  : our local period around r is 1.7 to 2.3 times Tt (we play every other beat: M20 halving or half tempo);
- off-beat   : d >= 0.35 Tt (our beats run at the right speed but on the "and");
- other.
The "oracle" replay adds the missed truth beats of one cause to ours (for `misplaced`, moves our nearest beat onto it)
and grades again: what fixing that cause perfectly would be worth.

    PY research/scoreboard/runs/2026-12-09_beat_misses/misses.py table
    PY research/scoreboard/runs/2026-12-09_beat_misses/misses.py where <id>     # the miss stretches of one song
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-09_beat_confidence"))
import measure as m  # noqa: E402
from measure import grade  # noqa: E402

CAUSES = ("start", "edge", "misplaced", "gap", "slow grid", "off-beat", "other")


def local_period(t: np.ndarray, i: int) -> float:
    a, b = max(0, i - 1), min(len(t) - 1, i + 1)
    return (t[b] - t[a]) / max(1, b - a)


def our_period(p: np.ndarray, r: float) -> float:
    j = int(np.searchsorted(p, r))
    a, b = max(0, j - 2), min(len(p), j + 2)
    seg = p[a:b]
    return float(np.median(np.diff(seg))) if len(seg) >= 2 else np.nan


def classify(d: dict) -> list:
    p, bt, ok = d["p"], d["bt"], d["ok"]
    pair, _ = grade.match_events(p, bt, m.TOL)
    first = bt[0] if len(bt) else 0.0
    ends = [e for _, e in d["nbr"]]
    rows = []
    for i, r in enumerate(bt):
        if pair[i] >= 0 or not ok[i]:
            continue
        Tt = local_period(bt, i)
        dist = float(np.min(np.abs(p - r))) if len(p) else np.inf
        Tp = our_period(p, r)
        if r - first < 8.0:
            c = "start"
        elif any(0.0 <= r - e < 4.0 for e in ends):
            c = "edge"
        elif dist <= Tt / 4:
            c = "misplaced"
        elif dist > 1.5 * Tt:
            c = "gap"
        elif 1.7 <= Tp / Tt <= 2.3:
            c = "slow grid"
        elif dist >= 0.35 * Tt:
            c = "off-beat"
        else:
            c = "other"
        k = int(round(r * m.FPS + m.LAG))
        loc = d["y"][max(0, k - 120):k + 120]
        hit = float(d["y"][max(0, k - 3):k + 4].max() / (np.median(loc) + 1e-9)) if len(loc) else np.nan
        rows.append({"i": i, "t": r, "cause": c, "dist": dist, "Tt": Tt, "ratio": Tp / Tt, "hit": hit})
    return rows


def oracle(d: dict, rows: list, cause: str) -> np.ndarray:
    p = list(d["p"])
    for x in rows:
        if x["cause"] != cause:
            continue
        if cause == "misplaced":
            j = int(np.argmin(np.abs(np.asarray(p) - x["t"])))
            p[j] = x["t"]
        else:
            p.append(x["t"])
    return np.sort(np.array(p))


def table(data: list) -> None:
    tot = {c: 0 for c in CAUSES}
    base = [m.score(d, d["p"]) for d in data]
    allrows = {}
    print(f"{'song':26s} {'truth':>5s} {'miss':>5s} | " + " ".join(f"{c:>9s}" for c in CAUSES))
    for d in data:
        rows = classify(d); allrows[d["id"]] = rows
        n_ok = int(d["ok"].sum())
        cnt = {c: sum(1 for x in rows if x["cause"] == c) for c in CAUSES}
        for c in CAUSES:
            tot[c] += cnt[c]
        print(f"[{d['id']}] {d['name']:21s} {n_ok:5d} {len(rows):5d} | " + " ".join(f"{cnt[c]:9d}" for c in CAUSES))
    n = sum(tot.values())
    print(f"{'all open songs':26s} {'':5s} {n:5d} | " + " ".join(f"{tot[c]:9d}" for c in CAUSES))
    print(f"{'share':26s} {'':5s} {'':5s} | " + " ".join(f"{100 * tot[c] / max(1, n):8.0f}%" for c in CAUSES))
    f0 = 100 * np.mean([r["f1"] for r in base]); fo0 = 100 * np.mean([r["found"] for r in base])
    print(f"\nproduction: F1 {f0:.1f}, found {fo0:.1f}%")
    for c in CAUSES:
        rs = [m.score(d, oracle(d, allrows[d["id"]], c)) for d in data]
        f = 100 * np.mean([r["f1"] for r in rs]); fo = 100 * np.mean([r["found"] for r in rs])
        print(f"oracle fix of '{c:9s}': F1 {f:5.1f} ({f - f0:+.1f}), found {fo:5.1f}% | "
              + " ".join(f"{d['id']}:{100 * r['f1']:.0f}" for d, r in zip(data, rs)))
    hits = {c: [x["hit"] for rows in allrows.values() for x in rows if x["cause"] == c] for c in CAUSES}
    print("\nonset at the missed beat (largest within 50 ms / median of +-2 s), median per cause:")
    print("  " + " ".join(f"{c}: {np.median(v):.1f}" for c, v in hits.items() if v))
    dists = [x["dist"] * 1000 for rows in allrows.values() for x in rows if x["cause"] == "misplaced"]
    if dists:
        print(f"misplaced: distance to our beat, ms: p25 {np.percentile(dists, 25):.0f}, median {np.median(dists):.0f}, p75 {np.percentile(dists, 75):.0f}")


def where(data: list, tid: str) -> None:
    d = [x for x in data if x["id"] == tid][0]
    rows = classify(d)
    # group consecutive misses (within 3 s) into stretches
    cur = None
    for x in rows:
        if cur and x["t"] - cur["end"] < 3.0:
            cur["end"] = x["t"]; cur["n"] += 1; cur["causes"][x["cause"]] = cur["causes"].get(x["cause"], 0) + 1
            cur["ratio"].append(x["ratio"]); cur["dist"].append(x["dist"])
        else:
            if cur:
                _show(cur)
            cur = {"start": x["t"], "end": x["t"], "n": 1, "causes": {x["cause"]: 1}, "ratio": [x["ratio"]], "dist": [x["dist"]]}
    if cur:
        _show(cur)


def _show(c: dict) -> None:
    print(f"{c['start']:7.1f}-{c['end']:7.1f} s  {c['n']:3d} missed  {c['causes']}  our/truth period {np.nanmedian(c['ratio']):.2f}  "
          f"dist median {np.median(c['dist']) * 1000:.0f} ms")


if __name__ == "__main__":
    data = m.load()
    if sys.argv[1] == "table":
        table(data)
    else:
        where(data, sys.argv[2])
