"""Tuning of the kick finder (work list M10), on the OPEN tracks only (split.json).

capture: play each open track through the production Listener and keep, per tick k (the music at k / 60 s, when it
         arrives): the analyzer's kick stream (`kick_odf_buffer[-1]`), the rise of each band (`dE`), the level of
         each band (`ingestion.multiband_fft_values`), and the kick times production's finder found
         (`_band_kick._k_times`), to check that the replay is exact.
replay:  music/BandKickSignals.py's kick rule, offline, with extra tests; graded with grade.event_score against
         drums.pieces.kick (50 ms; checked truth = levels allowed to grade), as the scoreboard does.

The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-01_kick_false_alarms/tune_kick_fa.py capture
    PY research/scoreboard/runs/2026-12-01_kick_false_alarms/tune_kick_fa.py verify
    PY research/scoreboard/runs/2026-12-01_kick_false_alarms/tune_kick_fa.py look
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
CAPTURE = REPO / "research" / "scoreboard" / "output" / "tune_kick_fa"
TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
OPEN = [t for t in TRACKS["tracks"] if t["id"] in SPLIT["open"]]
FPS = 60.0
DT = 1.0 / FPS


def _capture_one(t: dict) -> str:
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener
    from tools.listener_config import build_listener_infos

    mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / t["file"]))
    n = len(mono) // HOP
    with OfflineClock() as clock:
        listener = Listener(build_listener_infos())
        listener.dynamic_audio_latency = 0.0
        a = listener.analyzer
        nb = a.nb_bands
        y = np.zeros(n, dtype=np.float32)
        rise = np.zeros((n, nb), dtype=np.float32)
        level = np.zeros((n, nb), dtype=np.float32)
        tick_t = np.zeros(n, dtype=np.float64)
        for k in range(n):
            step_listener(listener, mono, k * HOP, clock)
            y[k] = a.kick_odf_buffer[-1]
            rise[k] = a.dE[:nb]
            level[k] = np.asarray(a.ingestion.multiband_fft_values)[:nb]
            tick_t[k] = a._band_kick._ring_t[(a._band_kick._ring_w - 1) % a._band_kick._cap]
        bk = a._band_kick
        kt = np.array([bk._k_times[i % len(bk._k_times)] for i in range(max(0, bk._k_count - len(bk._k_times)), bk._k_count)])
        # production kick times are on the analyzer clock; express them as ticks of the song
        kick_ticks = np.searchsorted(tick_t, kt - 1e-6)
    CAPTURE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CAPTURE / f"{t['id']}.npz", y=y, rise=rise, level=level, tick_t=tick_t, prod_ticks=kick_ticks)
    return f"[{t['id']}] {n} ticks, {bk._k_count} production kicks"


def capture() -> None:
    with ProcessPoolExecutor(max_workers=5) as pool:
        for line in pool.map(_capture_one, OPEN):
            print(line, flush=True)


def load() -> list:
    data = []
    for t in OPEN:
        truth = json.loads((REPO / "research" / "truth" / "tracks" / f"{t['id']}.json").read_text(encoding="utf-8"))
        rows = truth["drums"]["pieces"]["kick"]
        with np.load(CAPTURE / f"{t['id']}.npz") as z:
            cap = {k: z[k] for k in z.files}
        data.append({"id": t["id"], "name": t["file"][:22], "cap": cap, "truth": np.array([r[0] for r in rows]),
                     "strength": np.array([r[1] for r in rows]), "levels": [r[2] for r in rows],
                     "kp": [(r["start"], r["end"]) for r in truth["regions"].get("kick_present", []) if r.get("level") != "W"]})
    return data


# production constants (music/BandKickSignals.py)
P = dict(over_avg=4.0, share_peak=0.5, low_share=0.25, low_w=2.0, avg_s=1.0, peak_fall_s=4.0, refr=0.09)


def detect(cap: dict, over_avg=4.0, share_peak=0.5, low_share=0.25, low_w=2.0, avg_s=1.0, peak_fall_s=4.0,
           refr=0.09, floor=None, extra=None):
    """Production's rule, replayed. Returns (ticks of kicks, value of the stream at each, details).

    floor: optional per-tick array; a kick also needs y > floor[k] (a test added by a variant).
    extra: optional function(k) -> bool, a further test on the candidate tick k.
    """
    y, low = cap["y"].astype(float), cap["rise"][:, 0].astype(float)
    avg = peak = 0.0
    last = -1e9
    out = []
    for k in range(2, len(y)):
        prev, prev2, cur = y[k - 1], y[k - 2], y[k]
        avg += min(1.0, DT / avg_s) * (cur - avg)
        peak = max(cur, peak * 0.5 ** (DT / peak_fall_s))
        t_prev = (k - 1) * DT
        if (prev > prev2 and prev >= cur and prev > over_avg * avg and prev > share_peak * peak
                and t_prev - last >= refr - 1e-9 and low_w * low[k - 1] >= low_share * prev):
            if floor is not None and prev <= floor[k - 1]:
                continue
            if extra is not None and not extra(k - 1):
                continue
            out.append(k - 1)
            last = t_prev
    return np.array(out, dtype=int)


def f1(data: list, ticks_of) -> tuple:
    from research.scoreboard import grade
    from research.scoreboard.scoreboard import _levels_ok

    res, per = [], []
    for d in data:
        ticks = ticks_of(d)
        r = grade.event_score(ticks / FPS, d["truth"], 0.05, _levels_ok(d["levels"]))
        res.append(r)
        per.append(f"{d['id']}:{100 * r['f1']:.0f}")
    return (float(np.mean([r["f1"] for r in res])), float(np.mean([r["found"] for r in res])),
            float(np.nanmean([r["right"] for r in res])), " ".join(per))


def verify() -> None:
    data = load()
    for d in data:
        rep = detect(d["cap"])
        prod = d["cap"]["prod_ticks"]
        same = len(np.intersect1d(rep, prod))
        print(f"[{d['id']}] replay {len(rep)} kicks, production {len(prod)}, identical {same}")
    print("production replayed: F1 %.1f found %.1f right %.1f | %s" % (lambda m, f, r, p: (100 * m, 100 * f, 100 * r, p))(*f1(data, lambda d: detect(d["cap"]))))
    print("production recorded: F1 %.1f found %.1f right %.1f | %s" % (lambda m, f, r, p: (100 * m, 100 * f, 100 * r, p))(*f1(data, lambda d: d["cap"]["prod_ticks"])))


def look() -> None:
    """Invented kicks against real ones: where they are (inside / outside the kick stretches), and what tells them apart."""
    data = load()
    for d in data:
        cap = d["cap"]
        ticks = detect(cap)
        t = ticks / FPS
        tt = d["truth"]
        near = np.array([np.min(np.abs(tt - x)) if len(tt) else 9 for x in t])
        real = near <= 0.05
        inside = np.zeros(len(t), dtype=bool)
        for a, b in d["kp"]:
            inside |= (t >= a) & (t < b)
        y = cap["y"][ticks]
        lvl0 = cap["level"][ticks, 0]
        lowfrac = 2.0 * cap["rise"][ticks, 0] / np.maximum(1e-9, y)
        bass_db = 20 * np.log10(cap["level"][ticks, :4].sum(1) + 1e-9)
        def med(x, m):
            return f"{np.median(x[m]):.3g}" if m.any() else "-"
        missed = np.array([np.min(np.abs(t - x)) > 0.05 if len(t) else True for x in tt])
        print(f"[{d['id']}] {d['name']:22s} found {len(t)}: real {real.sum()} | invented {(~real).sum()} "
              f"(inside kick stretches {(~real & inside).sum()}, outside {(~real & ~inside).sum()}) | truth {len(tt)}, missed {missed.sum()}")
        print(f"      stream value   real {med(y, real)}  invented {med(y, ~real)}")
        print(f"      low-band share real {med(lowfrac, real)}  invented {med(lowfrac, ~real)}")
        print(f"      bass level dB  real {med(bass_db, real)}  invented {med(bass_db, ~real)}")


def long_peak(y: np.ndarray, half_s: float) -> np.ndarray:
    """A loud-peak memory that halves in half_s seconds without a louder value (production's halves in 4 s)."""
    out = np.empty(len(y))
    p, f = 0.0, 0.5 ** (DT / half_s)
    for k, v in enumerate(y):
        p = max(float(v), p * f)
        out[k] = p
    return out


def where() -> None:
    """Invented kicks inside kick stretches: distance to the nearest truth kick, and their place in the beat."""
    data = load()
    bins = (0.05, 0.08, 0.12, 0.2, 0.3, 9)
    for d in data:
        truth = json.loads((REPO / "research" / "truth" / "tracks" / f"{d['id']}.json").read_text(encoding="utf-8"))
        beats = np.array([b["t"] for b in truth["beats"] if b["main"]])
        t = detect(d["cap"]) / FPS
        tt = np.sort(d["truth"])
        inside = np.zeros(len(t), dtype=bool)
        for a, b in d["kp"]:
            inside |= (t >= a) & (t < b)
        dist = np.array([np.min(np.abs(tt - x)) for x in t])
        sel = inside & (dist > 0.05)
        if not sel.any():
            continue
        h = np.histogram(dist[sel], bins=(0.05,) + bins[1:])[0]
        # phase in the beat: 0 = on a beat, 0.5 = halfway
        ph = []
        for x in t[sel]:
            i = np.searchsorted(beats, x) - 1
            if 0 <= i < len(beats) - 1:
                ph.append((x - beats[i]) / (beats[i + 1] - beats[i]))
        ph = np.array(ph)
        hp = np.histogram(ph, bins=(0, 0.125, 0.375, 0.625, 0.875, 1.0))[0]
        # truth kicks near our invented ones of a lower level?
        print(f"[{d['id']}] {d['name']:22s} invented inside {sel.sum():3d}; distance to a truth kick "
              f"50-80ms {h[0]} 80-120 {h[1]} 120-200 {h[2]} 200-300 {h[3]} >300 {h[4]} | place in the beat: "
              f"on {hp[0] + hp[4]} quarter {hp[1]} half {hp[2]} three-quarter {hp[3]}")


def features(cap: dict, ticks: np.ndarray, after: int = 9) -> dict:
    """Per candidate kick tick k (stream peak):
    click  = rise of the bands above the 8th (all positive rises summed) / kick stream value: attack higher up
    decay  = level of the three lowest bands `after` ticks later / their level at the peak (max of k, k+1)
    sub    = share of the lowest band in the level of the three lowest bands at the peak
    """
    rise, lvl, y = cap["rise"].astype(float), cap["level"].astype(float), cap["y"].astype(float)
    n = len(y)
    k = ticks
    k2 = np.minimum(n - 1, k + after)
    low_now = np.maximum(lvl[k, :3].sum(1), lvl[np.minimum(n - 1, k + 1), :3].sum(1))
    return {"click": np.clip(rise[k, 8:], 0, None).sum(1) / np.maximum(1e-9, y[k]),
            "decay": lvl[k2, :3].sum(1) / np.maximum(1e-9, low_now),
            "sub": lvl[k, 0] / np.maximum(1e-9, lvl[k, :3].sum(1))}


def auc(pos: np.ndarray, neg: np.ndarray) -> float:
    """Chance that a random real kick has a larger value than a random invented one (0.5 = no help)."""
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    allv = np.concatenate((pos, neg))
    r = np.argsort(np.argsort(allv)) + 1
    return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def separate() -> None:
    data = load()
    pooled = {}
    for after in (6, 9, 12):
        for d in data:
            ticks = detect(d["cap"])
            t = ticks / FPS
            real = np.array([np.min(np.abs(d["truth"] - x)) <= 0.05 for x in t])
            f = features(d["cap"], ticks, after)
            for name, v in f.items():
                key = (name, after)
                pooled.setdefault(key, ([], []))
                pooled[key][0].append(v[real]); pooled[key][1].append(v[~real])
                if after == 9:
                    d.setdefault("auc", {})[name] = auc(v[real], v[~real])
    for (name, after), (p, q) in sorted(pooled.items()):
        p, q = np.concatenate(p), np.concatenate(q)
        print(f"{name:6s} after {after:2d} ticks: real median {np.median(p):.3f}, invented {np.median(q):.3f}, AUC {auc(p, q):.2f}")
    for d in data:
        print(f"[{d['id']}] " + "  ".join(f"{k} {v:.2f}" for k, v in d["auc"].items()))


def detect_decay(cap: dict, decay_max: float, after: int = 9, floor=None, **kw) -> np.ndarray:
    """Production's rule, then each kick must also decay: the level of the three lowest bands `after` ticks later is
    at most decay_max times their level at the peak (the larger of the peak tick and the next). The refractory time
    counts from the last kick that passed production's tests (decided before the decay is known, as live)."""
    ticks = detect(cap, floor=floor, **kw)
    if len(ticks) == 0:
        return ticks
    lvl = cap["level"].astype(float)
    n = len(lvl)
    low = lvl[:, :3].sum(1)
    peak = np.maximum(low[ticks], low[np.minimum(n - 1, ticks + 1)])
    later = low[np.minimum(n - 1, ticks + after)]
    return ticks[later <= decay_max * np.maximum(1e-9, peak)]


def sweep_decay() -> None:
    data = load()
    for d in data:
        d["lp40"] = long_peak(d["cap"]["y"].astype(float), 40.0)
    rows = [_row(data, "production", lambda d: detect(d["cap"]))]
    for after in (6, 9, 12, 15):
        for dm in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
            rows.append(_row(data, f"decay {after:2d} ticks <= {dm:.1f}", lambda d, a=after, m=dm: detect_decay(d["cap"], m, a)))
            for share in (0.2, 0.3):
                rows.append(_row(data, f"decay {after:2d} <= {dm:.1f} + long peak {share}",
                                 lambda d, a=after, m=dm, s=share: detect_decay(d["cap"], m, a, floor=s * d["lp40"])))
    rows.sort(key=lambda r: -r[0])
    print("  F1 found right | variant | track by track")
    for m, fo, r, name, per in rows[:30]:
        print(f"{100 * m:5.1f} {100 * fo:5.1f} {100 * r:5.1f} | {name:34s} | {per}")


def _row(data, name, f):
    m, fo, r, per = f1(data, f)
    return (m, fo, r, name, per)


def sweep() -> None:
    """Family 1: kicks must also reach a share of a loud peak with a long memory."""
    data = load()
    for d in data:
        y = d["cap"]["y"].astype(float)
        d["lp"] = {h: long_peak(y, h) for h in (10.0, 20.0, 40.0, 80.0)}
    rows = [_row(data, "production", lambda d: detect(d["cap"]))]
    for h in (10.0, 20.0, 40.0, 80.0):
        for share in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4):
            rows.append(_row(data, f"long peak {h:4.0f} s, share {share:.2f}",
                             lambda d, h=h, s=share: detect(d["cap"], floor=s * d["lp"][h])))
    for pf in (6.0, 8.0, 12.0, 20.0):
        rows.append(_row(data, f"production peak falls in {pf:.0f} s", lambda d, pf=pf: detect(d["cap"], peak_fall_s=pf)))
    rows.sort(key=lambda r: -r[0])
    print("  F1 found right | variant | track by track")
    for m, fo, r, name, per in rows[:25]:
        print(f"{100 * m:5.1f} {100 * fo:5.1f} {100 * r:5.1f} | {name:34s} | {per}")


if __name__ == "__main__":
    {"capture": capture, "verify": verify, "look": look, "sweep": sweep, "where": where, "separate": separate, "sweep_decay": sweep_decay}[sys.argv[1]]()
