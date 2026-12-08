"""Second pass on `no_beat` (M11), on the OPEN tracks only (split.json).

capture: play each open track through the production Listener and keep, per tick at ARRIVAL time (tick k is the
         music at k / 60 s): the tempo judge's confidence, the onset streams (all bands, kick, snare, hat), the 32
         band rises, the kicks (production slot, shifted back from speaker time) and production's no_beat slot
         (shifted back too).
look:    what production's rule sees inside and around each truth no-beat stretch.
sweep:   replay candidate rules offline and grade them with the scoreboard's own state_score.

The check tracks are never read here.

    research/analyzer_trials/.venv/Scripts/python.exe research/scoreboard/runs/2026-12-08_no_beat_pulse/tune_no_beat_pulse.py capture
"""
from __future__ import annotations

import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
CAPTURE = REPO / "research" / "scoreboard" / "output" / "tune_no_beat_pulse"
TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
OPEN = [t for t in TRACKS["tracks"] if t["id"] in SPLIT["open"]]
FPS = 60.0
LEAD = 300                           # 5 s of look-ahead, in ticks
HALF = 150


def _capture_one(t: dict) -> str:
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener
    from tools.listener_config import build_listener_infos

    mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / t["file"]))
    n = len(mono) // HOP
    cols = ("conf", "odf", "kick_stream", "snare_stream", "hat_stream", "power", "kick", "prod_nb", "bpm")
    out = {c: np.zeros(n, dtype=np.float32) for c in cols}
    out["dE"] = np.zeros((n, 32), dtype=np.float32)
    out["bands"] = np.zeros((n, 32), dtype=np.float32)
    out["rise_in"] = np.zeros(n, dtype=np.float32)       # what BandKickSignals.update receives, at the call
    out["low3_in"] = np.zeros(n, dtype=np.float32)
    out["calls"] = np.zeros(n, dtype=np.float32)
    seen = {"rise": 0.0, "low3": 0.0, "calls": 0}
    with OfflineClock() as clock:
        listener = Listener(build_listener_infos())
        listener.dynamic_audio_latency = 0.0
        a = listener.analyzer
        bk = a._band_kick
        real_update = bk.update

        def spy(now, dt, bands, kick_stream, low_rise, signals, confidence=1.0):
            seen["rise"] = float(kick_stream)
            seen["low3"] = float(bands[0]) + float(bands[1]) + float(bands[2])
            seen["calls"] += 1
            real_update(now, dt, bands, kick_stream, low_rise, signals, confidence)
        bk.update = spy
        for k in range(n + LEAD):
            seen["calls"] = 0
            step_listener(listener, mono, k * HOP, clock)
            if k < n:
                out["rise_in"][k] = seen["rise"]
                out["low3_in"][k] = seen["low3"]
                out["calls"][k] = seen["calls"]
                out["conf"][k] = a.confidence_score
                out["odf"][k] = a.odf_buffer[-1]
                out["kick_stream"][k] = a.kick_odf_buffer[-1]
                dE = a.dE
                out["snare_stream"][k] = sum(w * dE[b] for b, w in zip(a.snare_bands, a.snare_weights))
                out["hat_stream"][k] = sum(0.30 * dE[b] for b in a.hat_bands)
                out["dE"][k] = dE[:32]
                fv = a.ingestion.multiband_fft_values
                out["bands"][k] = fv[:32]
                out["power"][k] = float(np.sum(fv))
                out["bpm"][k] = a.bpm
            i = k - LEAD                                  # the production slots speak at speaker time
            if 0 <= i < n:
                if listener.signals.kick:
                    out["kick"][i] = float(listener.signals.kick)
                out["prod_nb"][i] = float(bool(listener.signals.no_beat))
    CAPTURE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CAPTURE / f"{t['id']}.npz", **out)
    return f"[{t['id']}] {n} ticks"


def capture() -> None:
    with ProcessPoolExecutor(max_workers=5) as pool:
        for line in pool.map(_capture_one, OPEN):
            print(line, flush=True)


def load() -> list:
    from research.scoreboard import grade

    data = []
    for t in OPEN:
        truth = json.loads((REPO / "research" / "truth" / "tracks" / f"{t['id']}.json").read_text(encoding="utf-8"))
        with np.load(CAPTURE / f"{t['id']}.npz") as z:
            cap = {k: z[k].astype(float) for k in z.files}
        n = len(cap["conf"])
        regions = truth["regions"].get("no_beat", [])
        mask = grade.regions_to_mask([(r["start"], r["end"]) for r in regions], n, FPS)
        silence = grade.regions_to_mask([(r["start"], r["end"]) for r in truth["regions"].get("silence", [])], n, FPS)
        data.append({"id": t["id"], "name": t["file"][:24], "cap": cap, "mask": mask, "silence": silence, "regions": regions})
    return data


# ---------------------------------------------------------------------------------------------------------------
# Offline replay of the rules (speaker-time instant i may use everything up to i + 5 s; all windows here are centred
# and at most 2.5 s wide on each side, so they fit in the look-ahead).

def cmean(x: np.ndarray, w: int) -> np.ndarray:
    """Mean of x over [i - w, i + w] (clipped at the ends of the song)."""
    c = np.concatenate(([0.0], np.cumsum(x)))
    n = len(x)
    i = np.arange(n)
    a, b = np.clip(i - w, 0, n), np.clip(i + w + 1, 0, n)
    return (c[b] - c[a]) / np.maximum(1, b - a)


def kick_gap(kick: np.ndarray) -> np.ndarray:
    """Per tick: seconds from the kick before to the kick after (the kick after is looked for up to 2.5 s ahead)."""
    n = len(kick)
    at = np.flatnonzero(kick > 0)
    idx = np.arange(n)
    since = np.full(n, 1e9)
    until = np.full(n, 1e9)
    if len(at):
        pos = np.searchsorted(at, idx, side="right")
        since[pos > 0] = (idx[pos > 0] - at[pos[pos > 0] - 1]) / FPS
        nxt = pos < len(at)
        until[nxt] = (at[pos[nxt]] - idx[nxt]) / FPS
    return since + np.minimum(until, HALF / FPS)


def attack_share(cap: dict, w_s: float, low_bands: int = 3, num: str = "kick") -> np.ndarray:
    """Share of the low end that is attack: mean kick-stream rise over the mean level of the lowest bands, both
    over w_s seconds on each side of the instant."""
    w = int(round(w_s * FPS))
    rise = cap["kick_stream"] if num == "kick" else cap["dE"][:, :low_bands].sum(1)
    level = cap["bands"][:, :low_bands].sum(1)
    return cmean(rise, w) / (cmean(level, w) + 1e-6)


def majority(raw: np.ndarray, window_s: float, share: float = 0.5) -> np.ndarray:
    w = int(round(window_s * FPS))
    if w == 0:
        return raw.astype(bool)
    padded = np.concatenate((np.ones(w), raw.astype(float), np.full(w, float(raw[-1]))))   # before the song: no beat
    csum = np.concatenate(([0.0], np.cumsum(padded)))
    return (csum[2 * w + 1:] - csum[:-2 * w - 1]) / (2 * w + 1) > share


def production(cap: dict) -> np.ndarray:
    n = len(cap["conf"])
    conf_mid = cap["conf"][np.clip(np.arange(n) + HALF, 0, n - 1)]
    return majority((kick_gap(cap["kick"]) > 2.0) & (conf_mid < 0.45), 2.5)


def grade_rule(data: list, est_of) -> tuple:
    """Mean balanced score over the graded open tracks, the per-track detail, and the share of 'no beat' on the
    open tracks that have no stretch (not graded by the scoreboard, measured here)."""
    from research.scoreboard import grade

    scores, per, false_on = [], [], []
    for d in data:
        est = est_of(d)
        if d["mask"].any():
            r = grade.state_score(est, d["mask"], FPS)
            scores.append(r["balanced"])
            per.append(f"{d['id']}:{100 * r['balanced']:.0f}")
        else:
            false_on.append(float(np.mean(est[~d["silence"]])))
            per.append(f"{d['id']}:on{100 * false_on[-1]:.0f}%")
    return 100 * float(np.mean(scores)), 100 * float(np.max(false_on)) if false_on else 0.0, " ".join(per)


def sweep() -> None:
    data = load()
    m, f, per = grade_rule(data, lambda d: production(d["cap"]))
    print(f"production replayed: {m:5.1f}  worst false {f:3.0f}%  {per}")
    rows = []
    for w_s, thr, win, gap_s, mode in itertools.product((1.0, 2.0, 2.5), (0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12),
                                                       (0.0, 1.0, 2.5), (0.0, 1.0, 2.0), ("kick", "low")):
        def est(d, w_s=w_s, thr=thr, win=win, gap_s=gap_s, mode=mode):
            a = attack_share(d["cap"], w_s, num=mode)
            raw = a < thr
            if gap_s > 0:
                raw &= kick_gap(d["cap"]["kick"]) > gap_s
            return majority(raw, win)
        m, f, per = grade_rule(data, est)
        rows.append((m, f, w_s, thr, win, gap_s, mode, per))
    rows.sort(key=lambda r: -r[0])
    print("score false | w_s thr window gap mode | per track")
    for r in rows[:40]:
        print(f"{r[0]:5.1f} {r[1]:4.0f}% | {r[2]:3.1f} {r[3]:.2f} {r[4]:3.1f} {r[5]:3.1f} {r[6]:4s} | {r[7]}")


def usual_attack(a: np.ndarray, prior: float, prior_s: float) -> np.ndarray:
    """The song's usual attack share at each instant, from what has been heard (up to 5 s ahead): the running mean
    of the attack share, starting from `prior` as if `prior_s` seconds of it had been heard already."""
    n = len(a)
    heard = np.concatenate((a[LEAD:], np.full(LEAD, a[-1])))      # at instant i the audio up to i + 5 s is known
    csum = np.cumsum(heard) + np.arange(1, n + 1) * 0.0
    count = np.arange(1, n + 1) + LEAD
    csum = np.cumsum(np.concatenate((a[:LEAD], heard)))[LEAD:]
    p = prior_s * FPS
    return (prior * p + csum) / (p + count)


def sweep2() -> None:
    data = load()
    rows = []
    for d in data:
        c = d["cap"]; n = len(c["conf"])
        d["conf_mid"] = c["conf"][np.clip(np.arange(n) + HALF, 0, n - 1)]
        d["gap"] = kick_gap(c["kick"])
        d["att"] = {w: attack_share(c, w, num="low") for w in (1.0, 2.0)}
    for w_s, thr, win, gap_s, conf_max, rel, prior_s in itertools.product(
            (1.0, 2.0), (0.06, 0.08, 0.10, 0.5, 0.6, 0.7, 0.8), (2.5,), (1.5, 2.0), (0.0, 0.45), (False, True), (0.0, 30.0, 120.0)):
        if rel != (thr < 1.0) is False:
            pass
        if (not rel and thr >= 0.5) or (rel and thr < 0.5) or (not rel and prior_s > 0):
            continue
        def est(d, w_s=w_s, thr=thr, win=win, gap_s=gap_s, conf_max=conf_max, rel=rel, prior_s=prior_s):
            a = d["att"][w_s]
            low = a < thr if not rel else a < thr * usual_attack(a, 0.10, prior_s)
            raw = (d["gap"] > gap_s) & (low | (d["conf_mid"] < conf_max))
            return majority(raw, win)
        m, f, per = grade_rule(data, est)
        rows.append((m, f, w_s, thr, gap_s, conf_max, rel, prior_s, per))
    rows.sort(key=lambda r: -r[0])
    print("score false | w_s thr gap conf rel prior_s | per track")
    for r in rows[:40]:
        print(f"{r[0]:5.1f} {r[1]:4.0f}% | {r[2]:3.1f} {r[3]:.2f} {r[4]:3.1f} {r[5]:.2f} {r[6]!s:5s} {r[7]:5.0f} | {r[8]}")


def fine() -> None:
    """Around the chosen rule: no kick for gap_s AND (judge unsure OR attack share under thr)."""
    data = load()
    for d in data:
        c = d["cap"]; n = len(c["conf"])
        d["conf_mid"] = c["conf"][np.clip(np.arange(n) + HALF, 0, n - 1)]
        d["gap"] = kick_gap(c["kick"])
        d["att"] = {w: attack_share(c, w, num="low") for w in (0.5, 1.0, 1.5)}
    print("score false | w_s thr gap conf window | per track")
    for w_s, thr, gap_s, conf_max, win in itertools.product((0.5, 1.0, 1.5), (0.07, 0.075, 0.08, 0.085, 0.09), (2.0, 2.5),
                                                            (0.40, 0.45, 0.50), (2.0, 2.5)):
        def est(d, w_s=w_s, thr=thr, gap_s=gap_s, conf_max=conf_max, win=win):
            return majority((d["gap"] > gap_s) & ((d["att"][w_s] < thr) | (d["conf_mid"] < conf_max)), win)
        m, f, per = grade_rule(data, est)
        print(f"{m:5.1f} {f:4.0f}% | {w_s:3.1f} {thr:.3f} {gap_s:3.1f} {conf_max:.2f} {win:3.1f} | {per}")


if __name__ == "__main__":
    {"capture": capture, "sweep": sweep, "sweep2": sweep2, "fine": fine}[sys.argv[1]]()
